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
TRIALS = 7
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
    
def collect_coverage(inputs: list[str], fn) -> set[tuple[str, int]]:
    """Collects the set of completed (function, line) locations for given inputs"""
    runner = FunctionCoverageRunner(fn)
    covered: set[tuple[str, int]] = set()
    for inp in inputs:
        runner.run(inp)
        covered |= runner.coverage()
    return covered

def cov_stats(covered: set[tuple[str, int]], total_ref: int) -> tuple[int, float]:
    """Calculate coverage stats in percentage"""
    abs_val = len(covered)
    pct_val = (abs_val / total_ref * 100.0) if total_ref > 0 else 0.0
    return abs_val, pct_val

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



if __name__ == "__main__":

    PRINT_DETAILS = query_yes_no("Do you want to print details of the run, with samples of input/outputs, and remaining population?", "no")

    random.seed(1)
    SMALL_SEEDS = SEEDS[:3] #      <------------------------- ONLY FOR TESTING PURPOSES!!!!!!
    print("Number of SEEDS: ", len(SEEDS))

    
    fuzzer = GreyboxFuzzer(SMALL_SEEDS, Mutator(), PowerSchedule())
    runner = FunctionCoverageRunner(sut)
    outcomes = fuzzer.runs(runner, trials = TRIALS)
    
    seed_cov = collect_coverage(SEEDS, sut)
    fuzz_cov = collect_coverage(fuzzer.inputs, sut)
    reference_cov = seed_cov | fuzz_cov
    total_ref = len(reference_cov)
    
    seed_abs, seed_pct = cov_stats(seed_cov, total_ref)
    fuzz_abs, fuzz_pct = cov_stats(fuzz_cov, total_ref)
    

    _, cov = population_coverage(fuzzer.inputs, sut)
    crashes = [(i, o) for i, (_, o) in zip(fuzzer.inputs, outcomes) if o == "FAIL"]
    
    print(f"Reference coverage (max obs.): {total_ref} lines (100.00%)")
    print(f"Initial seeds coverage       : {seed_abs}/{total_ref} ({seed_pct:.2f}%)")

    print (" ")
    print("------------ GreyBoxFuzzer --------------")
    print(f"GreyBox fuzzer coverage    : {fuzz_abs}/{total_ref} ({fuzz_pct:.2f}%)")
    print("population size              :", len(fuzzer.population))
    print("unexpected crashes         :", len(crashes))

    if PRINT_DETAILS:
        CRASHES_PRINTED = min(5, len(crashes) )  # To ensure a maximum of 5 crashes are printed
        print(f"the first {CRASHES_PRINTED} crashes are listed under here(if any are present)")
        for crashed in crashes[:CRASHES_PRINTED]:
            print("     crash: ", repr(crashed))
        if len(crashes) > CRASHES_PRINTED:
            print("   ...")



    # ---------------------------------------------------------------------------------------------
    # Mutation guided fuzzer
    print("------------ Mutation Guided Fuzzer --------------")

    names = load_mutant_keys(Path(mutmut_jsparser_lib.__file__).resolve().parent)
    train, test = split_mutants(names, seed=42)

    if len(names) == 0:
        raise SystemExit("No mutants found. Run 'uv run mutmut run' once for generating the mutant file")
    print("Number of mutants used for training:", len(train))

    random.seed(1)

    fuzzer_mutation = GreyboxFuzzer_MutationGuided(SMALL_SEEDS, Mutator(), MutantSchedule())
    runner_mutation = MutationGuidedRunner(behaviour, train)
    outcomes_mutation = fuzzer_mutation.runs(runner_mutation, trials=TRIALS)

    print("Total generated inputs :", len(fuzzer_mutation.inputs))
    print("Population size  :", len(fuzzer_mutation.population))
    print("Mutants killed   :", len(fuzzer_mutation.killed_so_far), " out of ", len(train))
    print("Mutants NOT killed :", len(train) - len(fuzzer_mutation.killed_so_far))

    #print survivors if PRINT_DETAILS is set to true
    if PRINT_DETAILS:
        SURVIVORS_PRINTED = min(10, (len(train) - len(fuzzer_mutation.killed_so_far)) )  # To ensure a maximum of 10 survivors are printed
        print(f"Under here the first {SURVIVORS_PRINTED} survivors(i.e. mutations that were not killed) are printed")
        for name in sorted(set(train) - fuzzer_mutation.killed_so_far)[:SURVIVORS_PRINTED]:
            print("   survived:", name)
        if (len(train) - len(fuzzer_mutation.killed_so_far)) > SURVIVORS_PRINTED:
            print("   ...")

    if PRINT_DETAILS:
        POPULATION_PRINTED = 5
        mod = int(len(fuzzer_mutation.population) / POPULATION_PRINTED)
        print(f"Here we print {POPULATION_PRINTED} of the population of the Mutation Guided fuzzer")
        for i, ele in enumerate(fuzzer_mutation.population):
            if i % mod == 0:
                print(f"population number {i}, is: {repr(ele)}")

    _, cov_mutation = population_coverage(fuzzer_mutation.inputs, sut)

    print(" ")
    print("----| COMPARISON |----")
    print("coverage for GreyBoxFuzzer    :", max(cov))
    print("coverage for mutation guided fuzzing    :", max(cov_mutation))

    # Here we create the runner on the test mutations, to log how many is killed (specifically for the GreyBoxFuzzer)
    runner_test = MutationGuidedRunner(behaviour, test)

    killed_test = set()
    for s in fuzzer.population:
        _, _, killed = runner_test.run(s.data)
        killed_test |= killed # Puts all the mutants that are killed into the set of killed_test

    print("test mutants killed by the population of GreyBoxFuzzer:", len(killed_test), "of", len(test))


    # Here we create the runner on the test mutations, to log how many is killed (specifically for the Mutation Guided Fuzzer)
    runner_mutation_test = MutationGuidedRunner(behaviour, test) # I  know it is in principle the same as the runner above, just want to ensure i have not missed anything.
    
    killed_mutation_test = set()
    for s in fuzzer_mutation.population:
        _, _, killed = runner_mutation_test.run(s.data)
        killed_mutation_test |= killed # Puts all the mutants that are killed into the set of killed_test
    
    print("test mutants killed by mutation guided fuzzing:", len(killed_mutation_test), "of", len(test))

    if PRINT_DETAILS:
        print(" ")
        print("sample of the input/outputs for greybox fuzzer")
        printSampleInputOutput(fuzzer.inputs, outcomes, 1)
        printSampleInputOutput(fuzzer.inputs, outcomes, range(4,6))
        print(" ")
        print("sample of the input/outputs for mutation guided fuzzer")
        printSampleInputOutput(fuzzer_mutation.inputs, outcomes_mutation, 1)
        printSampleInputOutput(fuzzer_mutation.inputs, outcomes_mutation, range(4,6))


