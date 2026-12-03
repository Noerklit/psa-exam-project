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


def testMutation():
    """FOR TESTING OF MUTATIONS!"""
    print("Using        :", mutmut_jsparser_lib.__file__)
    test_input = "var a = [1, 2];"
    print("original      :", behaviour(None, test_input))
    print("mutant    :", behaviour("jsparser_sut.parser.x\u01c1PyJsParser\u01c1parseArrayInitialiser__mutmut_2", test_input))
    #print("runner result:", MutationGuidedRunner(behaviour, names).run(test_input))
    
    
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


if __name__ == "__main__":
    random.seed(1)
    SEEDS = SEEDS[:3]
    print("Number of SEEDS: ", len(SEEDS))
    
    fuzzer = GreyboxFuzzer(SEEDS, Mutator(), PowerSchedule())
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
    print(f"Mutated / fuzzed coverage    : {fuzz_abs}/{total_ref} ({fuzz_pct:.2f}%)")
    print("population size              :", len(fuzzer.population))
    print("unexpected crashes           :", len(crashes))
    for i, _ in crashes[:5]:
        print("  ", repr(i))

    print("-----------------------")
    print("Total generated inputs:", len(fuzzer.inputs))
    print("Population size:", len(fuzzer.population))
    print("Number of outcomes:", len(outcomes))
    count = 0
    for result, status in outcomes:
        if result is not None:
            count += 1
    print("Number of not None outcomes: ", count)

    print("---------------")
    print("This is just a random sample of some of the inputs and the outcomes of these")
    for i, (inp, outcome) in enumerate(zip(fuzzer.inputs, outcomes)):
        if i % 300 == 0:
            print(f"\n--- Test case {i} ---")
            print("Input:", repr(inp))
            print("Outcome:", outcome)
        if i == 1 or i == 2 or i == 3 or i == 4:
            print(f"\n--- Test case {i} ---")
            print("Input:", repr(inp))
            print("Outcome:", outcome)

    # ---------------------------------------------------------------------------------------------
    # Mutation guided fuzzer

    names = load_mutant_keys(Path(mutmut_jsparser_lib.__file__).resolve().parent)
    train, test = split_mutants(names, seed=42)
    # Manual names, used for testing
    #names = ["toml_sut._parser.x_loads__mutmut_90", "toml_sut._parser.x_loads__mutmut_106", "toml_sut._parser.x_loads__mutmut_40", "toml_sut._parser.x\u01c1NestedDict\u01c1append_nest_to_list__mutmut_8", "toml_sut._parser.x_skip_comments_and_array_ws__mutmut_10", "toml_sut._parser.x_key_value_rule__mutmut_6", "toml_sut._parser.x_parse_key_value_pair__mutmut_20", "toml_sut._parser.x_parse_key_value_pair__mutmut_30"]

    if len(names) == 0:
        raise SystemExit("No mutants found. Run 'uv run mutmut run' once for generating the mutant file")
    print("\n=======================")
    print("Number of mutants used for training:", len(train))

    random.seed(1)
    # testMutation()

    fuzzer_mutation = GreyboxFuzzer_MutationGuided(SEEDS, Mutator(), MutantSchedule())
    runner_mutation = MutationGuidedRunner(behaviour, train)
    outcomes_mutation = fuzzer_mutation.runs(runner_mutation, trials=TRIALS)

    print("Total generated inputs :", len(fuzzer_mutation.inputs))
    print("Population size  :", len(fuzzer_mutation.population))
    print("Mutants killed   :", len(fuzzer_mutation.killed_so_far), " out of ", len(train))
    print("Mutants NOT killed :", len(train) - len(fuzzer_mutation.killed_so_far))


    SURVIVORS_PRINTED = 10
    for name in sorted(set(train) - fuzzer_mutation.killed_so_far)[:SURVIVORS_PRINTED]:
        print("   survived:", name)
    if (len(train) - len(fuzzer_mutation.killed_so_far)) > SURVIVORS_PRINTED:
        print("   ...")


    # printing some examples of the seeds
    for i, (inp, outcome) in enumerate(zip(fuzzer_mutation.inputs, outcomes_mutation)):
            if i % 300 == 0:
                print(f"\n--- Test case {i} ---")
                print("Input:", repr(inp))
                print("Outcome:", outcome)
            if i  == 1 or i  == 2 or i  == 3 or i  == 4:
                print(f"\n--- Test case {i} ---")
                print("Input:", repr(inp))
                print("Outcome:", outcome)

    print("POPULATION REMAINING")
    print("----------------------------------------------------------")
    for i, ele in enumerate(fuzzer_mutation.population):
        print(f"population number {i}, is: {ele}")

    _, cov_mutation = population_coverage(fuzzer_mutation.inputs, sut)


    print("----| COMPARISON |----")
    print("max coverage for GreyBoxFuzzer    :", max(cov))
    print("max coverage for mutation guided fuzzing    :", max(cov_mutation))

    # mutations killed by population for GreyBoxFuzzer
    runner_test = MutationGuidedRunner(behaviour, test)

    killed_test = set()
    for s in fuzzer.population:
        _, _, killed = runner_test.run(s.data)
        killed_test |= killed # Puts all the mutants that are killed into the set of killed_test

    print("test mutants killed by the population of GreyBoxFuzzer:", len(killed_test), "of", len(test))


    # mutations killed by population for the mutation guided fuzzer
    runner_mutation_test = MutationGuidedRunner(behaviour, test) # I  know it is in principle the same as the runner above, just want to ensure i have not missed anything.
    
    killed_mutation_test = set()
    for s in fuzzer_mutation.population:
        _, _, killed = runner_mutation_test.run(s.data)
        killed_mutation_test |= killed # Puts all the mutants that are killed into the set of killed_test
    
    print("test mutants killed by mutation guided fuzzing:", len(killed_mutation_test), "of", len(test))


