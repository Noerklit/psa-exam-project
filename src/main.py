import random
import sys
from pathlib import Path # For reading seeds and getting the mutated file
from typing import Any

import mutants.jsparser_sut as mutmut_jsparser_lib
import jsparser_sut as original_jsparser_lib

# Check if the correct Mutmut directory is located!
if "mutants" not in str(mutmut_jsparser_lib.__file__):
    raise SystemExit("The imported parser is not the mutmut copy: " + str(mutmut_jsparser_lib.__file__))

# Fuzzingbook imports
from fuzzingbook.GreyboxFuzzer import Mutator, PowerSchedule, GreyboxFuzzer, GreyboxFuzzer_MutationGuided, MutantSchedule, Seed
from fuzzingbook.MutationFuzzer import FunctionCoverageRunner, MutationGuidedRunner
from fuzzingbook.Coverage import population_coverage

from datetime import datetime

import signal ## For Timeouts during Mutant running

import os, time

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
    # runner = MutationGuidedRunner(behaviour, mutants)
    runner = FunctionFilteredMutationRunner(behaviour, mutants)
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

def write_seedPop_to_dir(out_dir: str, seeds: list[Any], limit: int) -> None:
    output_dir = Path(out_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    print(out_dir)
    
    selected_seeds = seeds[-limit:] if limit > 0 else []
    for i, seed in enumerate(selected_seeds):
        content = seed.data if hasattr(seed, "data") else str(seed)
        with open(output_dir / f"seed_{i:03d}.js", "w", encoding="utf-8", newline="") as f:
            f.write(content)
    print(f"Seeds written to files in: {out_dir}")

def write_survivors_to_file(out_path: Path, survivors: list[str]) -> None:
    """Write surviving mutant keys, one per line, to a text file."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        for name in survivors:
            f.write(name + "\n")


if __name__ == "__main__":
    run_start = time.perf_counter()
    
    print_details = query_yes_no("Do you want to print details of the run, with samples of input/outputs, and remaining population?", "no")
    # SMALL_SEEDS = SEEDS[:20] #      <------------------------- ONLY FOR TESTING PURPOSES!!!!!!

    # Load mutant keys
    names = load_mutant_keys(Path(mutmut_jsparser_lib.__file__).resolve().parent)
    if not names:
        raise SystemExit("No mutants found. Run 'uv run mutmut run' once for generating the mutant file")
    # Split mutants into a 80/20 train test split
    train, test = split_mutants(names, seed=42)
    
    # ---------- Initial seeds baseline ----------
    seed_cov, _ = population_coverage(SEEDS, sut)
    seed_obs = [Seed(s) for s in SEEDS]
    seed_train_killed = killed_by_population(seed_obs, train)
    seed_test_killed = killed_by_population(seed_obs, test)
    
    total_coverage = 1500
    def pct(cov) -> str:
        return f"{len(cov)}/{total_coverage} ({len(cov) / total_coverage * 100:.2f}%)" if total_coverage else "n/a"
    
    print("\n------------ Initial Seeds --------------")
    print("Number of SEEDS: ", len(SEEDS))
    print(f"Initial seeds coverage : {len(seed_cov)}")
    print(f"Training mutants killed by initial seeds: {len(seed_train_killed)} / {len(train)}")
    print(f"Testing mutants killed by initial seeds: {len(seed_test_killed)} / {len(test)}")

    # ---------- Greybox fuzzer ----------
    random.seed(1)
    t0 = time.perf_counter()
    fuzzer = GreyboxFuzzer(SEEDS, Mutator(), PowerSchedule())
    runner = FunctionCoverageRunner(sut)
    outcomes = fuzzer.runs(runner, trials = TRIALS)
    greybox_fuzzer_elapsed = time.perf_counter() - t0
    crashes = [(i, o) for i, (_, o) in zip(fuzzer.inputs, outcomes) if o == "FAIL"]

    # ---------- Mutation guided fuzzer ----------
    random.seed(1)
    t0 = time.perf_counter()
    fuzzer_mutation = GreyboxFuzzer_MutationGuided(SEEDS, Mutator(), MutantSchedule())
    # runner_mutation = MutationGuidedRunner(behaviour, train)
    runner_mutation = FunctionFilteredMutationRunner(behaviour, train)
    outcomes_mutation = fuzzer_mutation.runs(runner_mutation, trials=TRIALS)
    mutation_fuzzer_elapsed = time.perf_counter() - t0

    # --------- Coverage ------------
    grey_cov, grey_curve = population_coverage(fuzzer.inputs, sut)
    mut_cov, mut_curve = population_coverage(fuzzer_mutation.inputs, sut) 
    # Collected coverage is a union of all we have seen throughout our trials
    collected_coverage = len(seed_cov | grey_cov | mut_cov)
    
    print(f"Collected coverage: {collected_coverage}")
    if collected_coverage > total_coverage:
        total_coverage = collected_coverage
    
    # --------- Prints for GreyBoxFuzzer ---------
    print("\n------------ GreyBoxFuzzer --------------")
    print(f"GreyBox fuzzer coverage: {pct(grey_cov)}")
    print("Population size: ", len(fuzzer.population))
    print("Total generated inputs :", len(fuzzer.inputs))
    print("Amount of unexpected crashes: ", len(crashes))
    print(f"Time it took to run: {greybox_fuzzer_elapsed:.2f}s")
    
    if print_details:
        CRASHES_PRINTED = min(5, len(crashes) )  # To ensure a maximum of 5 crashes are printed
        print(f"the first {CRASHES_PRINTED} crashes are listed under here(if any are present)")
        for crashed in crashes[:CRASHES_PRINTED]:
            print("     crash: ", repr(crashed))
        if len(crashes) > CRASHES_PRINTED:
            print("   ...")

    # --------- Prints for Mutation Guided Fuzzer ---------
    train_survivors = sorted(set(train) - fuzzer_mutation.all_killed)
    print("\n------------ MutationGuidedFuzzer --------------")
    print(f"MutationGuided fuzzer coverage: {pct(mut_cov)}")
    print("Population size  :", len(fuzzer_mutation.population))
    print("Total generated inputs :", len(fuzzer_mutation.inputs))
    print("Number of mutants used for training:", len(train))
    print("Mutants killed   :", len(fuzzer_mutation.all_killed), " out of ", len(train))
    print("Mutants NOT killed :", len(train_survivors))
    print(f"Time it took to run: {mutation_fuzzer_elapsed:.2f}s")

    #print survivors if PRINT_DETAILS is set to true
    if print_details:
        SURVIVORS_PRINTED = min(10, (len(train) - len(train_survivors)) )  # To ensure a maximum of 10 survivors are printed
        print(f"Under here the first {SURVIVORS_PRINTED} survivors(i.e. mutations that were not killed) are printed")
        for name in train_survivors[:SURVIVORS_PRINTED]:
            print("   survived:", name)
        if len(train_survivors) > SURVIVORS_PRINTED:
            print("   ...")

    if print_details:
        POPULATION_PRINTED = 5
        mod = int(len(fuzzer_mutation.population) / POPULATION_PRINTED)
        print(f"Here we print {POPULATION_PRINTED} of the population of the Mutation Guided fuzzer")
        for i, ele in enumerate(fuzzer_mutation.population):
            if i % mod == 0:
                print(f"population number {i}, is: {repr(ele)}")

    # --------- Comparison between the two ---------
    t0 = time.perf_counter()
    # grey_train_killed_set = killed_by_population(fuzzer.population, train) # Very expensive to do and is just extra information
    # mut_train_killed_set = killed_by_population(fuzzer_mutation.population, train) # Info from this already exists in fuzzer_mutation.all_killed
    grey_test_killed_set = killed_by_population(fuzzer.population, test)
    mut_test_killed_set = killed_by_population(fuzzer_mutation.population, test)
    test_survivors = sorted(set(test) - mut_test_killed_set)
    evaluation_elapsed = time.perf_counter() - t0
    total_elapsed = time.perf_counter() - run_start
    run_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_dir = Path("results")
    
    train_survivors_path = results_dir / f"train_survivors_{TRIALS}trials_{run_timestamp}.txt"
    test_survivors_path = results_dir / f"test_survivors_{TRIALS}trials_{run_timestamp}.txt"
    
    print("\n--------- Comparison ---------")
    print(f"Coverage for Initial Seeds: {len(seed_cov)}")
    print("Coverage for GreyBoxFuzzer: ", max(grey_curve) if grey_curve else len(grey_cov))
    print("Coverage for Mutation Guided Fuzzer: ", max(mut_curve) if mut_curve else len(mut_cov))
    # print(f"Training mutants killed by GreyBoxFuzzer population: {len(grey_train_killed_set)} / {len(train)}")
    # print(f"Training mutants killed by MutationGuidedFuzzer population: {len(mut_train_killed_set)} / {len(train)}")
    print(f"Test mutants killed by GreyBoxFuzzer population: {len(grey_test_killed_set)} / {len(test)}")
    print(f"Test mutants killed by MutationGuidedFuzzer population: {len(mut_test_killed_set)} / {len(test)}")
    print(f"Test evaluation time: {evaluation_elapsed:.2f}s")
    print(f"Total run time: {total_elapsed:.2f}s")
    print(f"Collected coverage: {collected_coverage} vs total coverage: {total_coverage}")
    
    write_survivors_to_file(train_survivors_path, train_survivors)
    write_survivors_to_file(test_survivors_path, test_survivors)
    
    print("Saved train survivors to: ", train_survivors_path, f"({len(train_survivors)})")
    print("Saved test survivors to: ", test_survivors_path, f"({len(test_survivors)})")
    

    if print_details:
        print("\nsample of the input/outputs for greybox fuzzer")
        printSampleInputOutput(fuzzer.inputs, outcomes, 1)
        printSampleInputOutput(fuzzer.inputs, outcomes, range(4,6))
        print("\nsample of the input/outputs for mutation guided fuzzer")
        printSampleInputOutput(fuzzer_mutation.inputs, outcomes_mutation, 1)
        printSampleInputOutput(fuzzer_mutation.inputs, outcomes_mutation, range(4,6))
        
    write_seedPop_to_dir(out_dir="coverage_guided_fuzzed_seeds", seeds = fuzzer.population, limit=10)
    write_seedPop_to_dir(out_dir="mutation_guided_fuzzed_seeds", seeds = fuzzer_mutation.population, limit=10)

