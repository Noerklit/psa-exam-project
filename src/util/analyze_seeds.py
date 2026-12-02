import random
from pathlib import Path
from statistics import mean
from fuzzingbook.MutationFuzzer import FunctionCoverageRunner
from jsparser_sut.parser import parse, JsSyntaxError


def load_seeds_from_dir(directory: str = "fuzzing_seeds") -> list[str]:
    seeds: list[str] = []
    for path in sorted(Path(directory).iterdir()):
        if path.is_file():
            with open(path, "r", encoding="utf-8", newline="") as f:
                seeds.append(f.read())
    return seeds


def sut_parse(inp: str):
    try:
        return parse(inp)
    except JsSyntaxError:
        return None


def cumulative_curve(seeds: list[str], fn) -> list[int]:
    """Cumulative number of unique (function, line)-pairs after 1..len(seeds)"""
    runner = FunctionCoverageRunner(fn)
    covered: set[tuple[str, int]] = set()
    curve: list[int] = []
    for s in seeds:
        runner.run(s)
        covered |= runner.coverage()
        curve.append(len(covered))
    return curve


def analyze_existing_seeds(seed_dir: str = "fuzzing_seeds", shuffles: int = 10):
    seeds = load_seeds_from_dir(seed_dir)
    n = len(seeds)
    if n == 0:
        print(f"No seeds found in '{seed_dir}'.")
        return

    # 1. Kurve i den faktiske filrækkefølge
    ordered_curve = cumulative_curve(seeds, sut_parse)
    total_ordered = ordered_curve[-1]

    # 2. Gennemsnitlig kurve over tilfældige rækkefølger af de samme seeds
    shuffled_curves: list[list[int]] = []
    for r in range(shuffles):
        rng = random.Random(r + 1)
        perm = seeds[:]
        rng.shuffle(perm)
        shuffled_curves.append(cumulative_curve(perm, sut_parse))

    avg_curve = [mean(c[i] for c in shuffled_curves) for i in range(n)]
    final_avg = avg_curve[-1]

    checkpoints = [k for k in (1, 5, 10, 15, 20, 30, 40, 50) if k <= n]
    if n not in checkpoints:
        checkpoints.append(n)

    print(f"Analyzing {n} existing seeds from '{seed_dir}' (calculated over {shuffles} permutations):")
    prev_val = 0.0
    prev_k = 0
    for k in checkpoints:
        ord_val = ordered_curve[k - 1]
        avg_val = avg_curve[k - 1]
        pct_of_max = (avg_val / final_avg * 100.0) if final_avg > 0 else 0.0
        gain_per_seed = (avg_val - prev_val) / (k - prev_k) if (k - prev_k) > 0 else 0.0
        print(
            f"  k={k:2d} seeds | fil-orden: {ord_val:4d} linjer | "
            f"snit: {avg_val:7.2f} linjer ({pct_of_max:6.2f}% af {n}-seed snit) | "
            f"+{gain_per_seed:.2f} linjer/seed siden k={prev_k}"
        )
        prev_val = avg_val
        prev_k = k

    print(f"Samlet dækning for alle {n} seeds: {total_ordered} linjer")

def main():
    analyze_existing_seeds(seed_dir="fuzzing_seeds", shuffles=10)

if __name__ == "__main__":
    main()