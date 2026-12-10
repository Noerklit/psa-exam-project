import random
import sys
from pathlib import Path # For reading seeds and getting the mutated file


import mutants.jsparser_sut as mutmut_jsparser_lib
import jsparser_sut as original_jsparser_lib

# Check if the correct Mutmut directory is located!
if "mutants" not in str(mutmut_jsparser_lib.__file__):
    raise SystemExit("The imported parser is not the mutmut copy: " + str(mutmut_jsparser_lib.__file__))

# Fuzzingbook imports
from fuzzingbook.GreyboxFuzzer import Mutator, PowerSchedule, GreyboxFuzzer, GreyboxFuzzer_MutationGuided, MutantSchedule
from fuzzingbook.MutationFuzzer import FunctionCoverageRunner, MutationGuidedRunner
from fuzzingbook.Coverage import population_coverage


import signal ## For Timeouts during Mutant running

import os

#Import the file for loading the mutant names:
from src.mutant_key_loader import load_mutant_keys, split_mutants
# Import Mutation runner that filters on functions to not run all mutants
from src.mutant_reachability import FunctionFilteredMutationRunner


def sut(inp: str):
    try:
        return original_jsparser_lib.parse(inp)
    except original_jsparser_lib.JsSyntaxError:
        return None



TIME_LIMIT = 0.5            # seconds per parser call. Any longer, and the mutant counts as TIMEOUT

class _Timeout(Exception):
    """Raised when a parser call exceeds TIME_LIMIT."""

def _timeout_handler(signum, frame):
    raise _Timeout()

signal.signal(signal.SIGALRM, _timeout_handler)


def behaviour(mutant_name, inp: str):
    """Runs the .parse(inp) on the SUT, with the given mutant switched on (None = original program).
    Returns a tuple that has the status and output"""
    if mutant_name is None:
        os.environ.pop("MUTANT_UNDER_TEST", None)
    else:
        # Since we now import the module, instead of doing a hacky fix and putting it in the system path
        # the module name is now mutants.jsparser_sut, so we add the mutants. prefix to make them match now
        os.environ["MUTANT_UNDER_TEST"] = "mutants." + mutant_name

    # print("MUTANT_UNDER_TEST =", os.environ.get("MUTANT_UNDER_TEST"))
    signal.setitimer(signal.ITIMER_REAL, TIME_LIMIT)
    try:
        return ("OK", repr(mutmut_jsparser_lib.parse(inp))) 
    except mutmut_jsparser_lib.JsSyntaxError as e:
        return ("INVALID", str(e))  # Error message includes line and column, to detect mutants in error messages
    except _Timeout:
        return ("TIMEOUT",)
    except Exception as e:
        return ("CRASH", type(e).__name__, str(e))
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        os.environ.pop("MUTANT_UNDER_TEST", None)


def load_seeds(directory: str) -> list[str]:
    seeds = []
    for path in sorted(Path(directory).iterdir()):
        if path.is_file():
            # newline="" keeps \r\n exactly as written in the file
            with open(path, "r", encoding="utf-8", newline="") as f:
                seeds.append(f.read())
    return seeds

SEEDS = load_seeds("fuzzing_seeds/")
TRIALS = 5000
PRINT_DETAILS = False


def testMutation():
    """
    FOR TESTING OF MUTATIONS, by giving a sample input, 
    and determining if the orginial system's behaviour differs from the mutants behaviour
    """
    print("Using        :", mutmut_jsparser_lib.__file__)
    test_input = "var a = [1, 2];"
    print("original      :", behaviour(None, test_input))
    print("mutant    :", behaviour("jsparser_sut.parser.x\u01c1PyJsParser\u01c1parseArrayInitialiser__mutmut_2", test_input))

def printSampleInputOutput(input, output, items):
    """
    Prints the input given to the mutant or SUT, and the corresponding output returned by the mutant or SUT.
    You can also choose what indexes of the input-output should be returned by giving either an int for a specific index, or a range() of numbers for multible indexes.

    input:
        input - the list of inputs given to the fuzzer
        output - the list of outputs returned by the mutant or SUT.
        items - either an int or a range(), which specifies the indexes printed.
    
    output:
    """
    # if it is single number, wrap it in a list
    if isinstance(items, int):
        items = [items]

    for i in items:
        print("index ", i)
        print(repr(input[i]))
        print(repr(output[i]))
        
def killed_by_population(population, mutants) -> set:
    runner = MutationGuidedRunner(behaviour, mutants)
    killed = set()
    for s in population:
        _, _, k = runner.run(s.data)
        killed |= k
    return killed

# Source - https://stackoverflow.com/a/3041990
# Posted by fmark, modified by community. See post 'Timeline' for change history
# Retrieved 2026-12-03, License - CC BY-SA 4.0
def query_yes_no(question, default="yes"):
    """Ask a yes/no question via raw_input() and return their answer.

    "question" is a string that is presented to the user.
    "default" is the presumed answer if the user just hits <Enter>.
            It must be "yes" (the default), "no" or None (meaning
            an answer is required of the user).

    The "answer" return value is True for "yes" or False for "no".
    """
    valid = {"yes": True, "y": True, "ye": True, "no": False, "n": False}
    if default is None:
        prompt = " [y/n] "
    elif default == "yes":
        prompt = " [Y/n] "
    elif default == "no":
        prompt = " [y/N] "
    else:
        raise ValueError("invalid default answer: '%s'" % default)

    while True:
        sys.stdout.write(question + prompt)
        choice = input().lower()
        if default is not None and choice == "":
            return valid[default]
        elif choice in valid:
            return valid[choice]
        else:
            sys.stdout.write("Please respond with 'yes' or 'no' " "(or 'y' or 'n').\n")

def write_seedPop_to_dir(out_dir: str, seeds: list[str]):
    output_dir = Path(out_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    print(out_dir)
    
    for i in range(len(seeds)):
        with open(output_dir / f"seed_{i:03d}.js", "w", encoding="utf-8", newline="") as f:
            f.write(seeds[i].data)
    print(f"Seeds written to files in: {out_dir}")


if __name__ == "__main__":

    print_details = query_yes_no("Do you want to print details of the run, with samples of input/outputs, and remaining population?", "no")

    random.seed(1)
    # SMALL_SEEDS = SEEDS[:20] #      <------------------------- ONLY FOR TESTING PURPOSES!!!!!!
    print("Number of SEEDS: ", len(SEEDS))

    # ---------- Greybox fuzzer ----------
    fuzzer = GreyboxFuzzer(SEEDS, Mutator(), PowerSchedule())
    runner = FunctionCoverageRunner(sut)
    outcomes = fuzzer.runs(runner, trials = TRIALS)
    crashes = [(i, o) for i, (_, o) in zip(fuzzer.inputs, outcomes) if o == "FAIL"]

    # ---------- Mutation guided fuzzer ----------
    names = load_mutant_keys(Path(mutmut_jsparser_lib.__file__).resolve().parent)
    if not names:
        raise SystemExit("No mutants found. Run 'uv run mutmut run' once for generating the mutant file")
    train, test = split_mutants(names, seed=42)

    random.seed(1)
    fuzzer_mutation = GreyboxFuzzer_MutationGuided(SEEDS, Mutator(), MutantSchedule())
    # runner_mutation = MutationGuidedRunner(behaviour, train)
    runner_mutation = FunctionFilteredMutationRunner(behaviour, train)
    outcomes_mutation = fuzzer_mutation.runs(runner_mutation, trials=TRIALS)

    # --------- Coverage ------------
    seed_cov, _ = population_coverage(SEEDS, sut)
    grey_cov, grey_curve = population_coverage(fuzzer.inputs, sut)
    mut_cov, mut_curve = population_coverage(fuzzer_mutation.inputs, sut) 
    # Max coverage is a union of all we have seen
    # total_coverage = len(seed_cov | grey_cov | mut_cov)
    total_coverage = 1500
    
    def pct(cov) -> str:
        return f"{len(cov)}/{total_coverage} ({len(cov) / total_coverage * 100:.2f}%)" if total_coverage else "n/a"
    
    # --------- Prints for GreyBoxFuzzer ---------
    print(" ")
    print("------------ GreyBoxFuzzer --------------")
    print(f"GreyBox fuzzer coverage: {pct(grey_cov)}")
    print("Population size: ", len(fuzzer.population))
    print("Amount of unexpected crashes: ", len(crashes))
    
    if print_details:
        CRASHES_PRINTED = min(5, len(crashes) )  # To ensure a maximum of 5 crashes are printed
        print(f"the first {CRASHES_PRINTED} crashes are listed under here(if any are present)")
        for crashed in crashes[:CRASHES_PRINTED]:
            print("     crash: ", repr(crashed))
        if len(crashes) > CRASHES_PRINTED:
            print("   ...")

    # --------- Prints for Mutation Guided Fuzzer ---------
    print(" ")
    print("------------ MutationGuidedFuzzer --------------")
    print("Number of mutants used for training:", len(train))
    print("Total generated inputs :", len(fuzzer_mutation.inputs))
    print("Population size  :", len(fuzzer_mutation.population))
    print(f"MutationGuided fuzzer coverage: {pct(mut_cov)}")
    
    survivors = sorted(set(train) - fuzzer_mutation.all_killed)
    print("Mutants killed   :", len(fuzzer_mutation.all_killed), " out of ", len(train))
    print("Mutants NOT killed :", len(survivors))

    #print survivors if PRINT_DETAILS is set to true
    if print_details:
        SURVIVORS_PRINTED = min(10, (len(train) - len(survivors)) )  # To ensure a maximum of 10 survivors are printed
        print(f"Under here the first {SURVIVORS_PRINTED} survivors(i.e. mutations that were not killed) are printed")
        for name in survivors[:SURVIVORS_PRINTED]:
            print("   survived:", name)
        if len(survivors) > SURVIVORS_PRINTED:
            print("   ...")

    if print_details:
        POPULATION_PRINTED = 5
        mod = int(len(fuzzer_mutation.population) / POPULATION_PRINTED)
        print(f"Here we print {POPULATION_PRINTED} of the population of the Mutation Guided fuzzer")
        for i, ele in enumerate(fuzzer_mutation.population):
            if i % mod == 0:
                print(f"population number {i}, is: {repr(ele)}")

    # --------- Comparison between the two ---------
    print("")
    print("--------- Comparison ---------")
    print("Coverage for GreyBoxFuzzer: ", max(grey_curve))
    print("Coverage for Mutation Guided Fuzzer: ", max(mut_curve))
    
    grey_test_killed = len(killed_by_population(fuzzer.population, test))
    mut_test_killed = len(killed_by_population(fuzzer_mutation.population, test))

    print(f"Test mutants killed by GreyBoxFuzzer population: {grey_test_killed} / {len(test)}")
    print(f"Test mutants killed by MutationGuidedFuzzer population: {mut_test_killed} / {len(test)}")

    if print_details:
        print(" ")
        print("sample of the input/outputs for greybox fuzzer")
        printSampleInputOutput(fuzzer.inputs, outcomes, 1)
        printSampleInputOutput(fuzzer.inputs, outcomes, range(4,6))
        print(" ")
        print("sample of the input/outputs for mutation guided fuzzer")
        printSampleInputOutput(fuzzer_mutation.inputs, outcomes_mutation, 1)
        printSampleInputOutput(fuzzer_mutation.inputs, outcomes_mutation, range(4,6))
        
    # write_seedPop_to_dir(out_dir="coverage_guided_fuzzed_seeds", seeds = fuzzer.population)
    # write_seedPop_to_dir(out_dir="mutation_guided_fuzzed_seeds", seeds = fuzzer_mutation.population)

