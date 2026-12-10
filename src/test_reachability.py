from pathlib import Path
import random
import time

from fuzzingbook.GreyboxFuzzer import GreyboxFuzzer_MutationGuided, MutantSchedule, Mutator
from fuzzingbook.MutationFuzzer import MutationGuidedRunner
import mutants.jsparser_sut as mutmut_jsparser_lib

from src.main import SEEDS, behaviour, killed_by_population
from src.mutant_key_loader import load_mutant_keys, split_mutants
from src.mutant_reachability import FunctionFilteredMutationRunner


def run_fuzzer_benchmark(
    runner_cls,
    label: str,
    train: list[str],
    test: list[str],
    trials: int = 200,
    seed: int = 1,
) -> dict:
    random.seed(seed)
    fuzzer = GreyboxFuzzer_MutationGuided(SEEDS, Mutator(), MutantSchedule())
    runner = runner_cls(behaviour, train)

    t0 = time.perf_counter()
    fuzzer.runs(runner, trials=trials)
    elapsed = time.perf_counter() - t0

    test_killed = killed_by_population(fuzzer.population, test)

    print(f"\n=== {label} ({trials} trials) ===")
    print(f"Elapsed time     : {elapsed:.2f}s")
    print(f"Population size  : {len(fuzzer.population)}")
    print(f"Train killed     : {len(fuzzer.all_killed)} / {len(train)}")
    print(f"Test killed      : {len(test_killed)} / {len(test)}")

    return {
        "elapsed": elapsed,
        "population_size": len(fuzzer.population),
        "train_killed": set(fuzzer.all_killed),
        "test_killed": test_killed,
    }


def main() -> None:
    trials = 200
    root = Path(mutmut_jsparser_lib.__file__).resolve().parent
    names = load_mutant_keys(root)
    train, test = split_mutants(names, seed=42)

    baseline = run_fuzzer_benchmark(
        MutationGuidedRunner,
        label="Baseline (MutationGuidedRunner)",
        train=train,
        test=test,
        trials=trials,
    )

    filtered = run_fuzzer_benchmark(
        FunctionFilteredMutationRunner,
        label="Filtered (FunctionFilteredMutationRunner)",
        train=train,
        test=test,
        trials=trials,
    )

    speedup = baseline["elapsed"] / filtered["elapsed"] if filtered["elapsed"] > 0 else float("inf")
    time_saved = baseline["elapsed"] - filtered["elapsed"]
    only_baseline = baseline["train_killed"] - filtered["train_killed"]
    only_filtered = filtered["train_killed"] - baseline["train_killed"]

    print("\n=== Comparison Summary ===")
    print(f"Time saved       : {time_saved:.2f}s ({speedup:.2f}x speedup)")
    print(f"Exact train match: {baseline['train_killed'] == filtered['train_killed']}")
    if only_baseline or only_filtered:
        print(f"Only in baseline : {len(only_baseline)}")
        print(f"Only in filtered : {len(only_filtered)}")


if __name__ == "__main__":
    main()