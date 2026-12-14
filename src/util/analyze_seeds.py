from pathlib import Path
from statistics import mean

from fuzzingbook.Coverage import population_coverage
from matplotlib import pyplot as plt

from jsparser_sut.parser import parse
from src.util.generate_seeds import gen_seeds


def save_plot(filename: str):
    out = Path("plots")
    out.mkdir(exist_ok=True)
    plt.savefig(out / filename, dpi=150, bbox_inches="tight")
    plt.close()


def analyze_avg_seed_coverage(num_seeds: int, min_nonterminals: int, max_nonterminals: int, runs: int) -> list[float]:
    """Calculates the cumulative coverage after x amount of seeds.
        
        Also creates a graph representation of the amount of coverage based on the amount of seeds
    """
    curves = []
    for run in range(runs):
        seeds = gen_seeds(None, num_seeds, None, min_nonterminals, max_nonterminals, rng_seed=run + 1)
        _, curve = population_coverage(seeds, parse)
        curve += [curve[-1]] * (num_seeds - len(curve))  # If there were too few generated
        curves.append(curve)
        print(f"Run number : {run} completed")

    avg = [mean(c[i] for c in curves) for i in range(num_seeds)]

    plt.plot(range(1, num_seeds + 1), avg)
    plt.xlabel("Number of seeds")
    plt.ylabel("Covered lines (average)")
    plt.title(f"Average over {runs} runs (nonterminals {min_nonterminals}-{max_nonterminals})")
    save_plot(f"avg_seed_coverage_of_{len(seeds)}_with_{min_nonterminals}_{max_nonterminals}_over_{runs}_runs.png")
    return avg


def main():
    analyze_avg_seed_coverage(num_seeds=25, min_nonterminals=5, max_nonterminals=40, runs=20)


if __name__ == "__main__":
    main()