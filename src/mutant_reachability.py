from collections import defaultdict
from fuzzingbook.Coverage import Coverage
from fuzzingbook.MutationFuzzer import MutationGuidedRunner


def get_func_name(name: str) -> str:
    """Extract a clean function name from a mutant key or traced frame name."""
    before_mutmut = name.split("__mutmut_")[0]
    return before_mutmut.split("ǁ")[-1].split(".")[-1]


class FunctionFilteredMutationRunner(MutationGuidedRunner):
    """Run only mutants whose target function is covered during original execution."""

    def __init__(self, behaviour, mutant_names, max_cache_size: int = 10_000):
        super().__init__(behaviour, mutant_names)
        self.mutants_by_func = defaultdict(list)
        for mutant_name in self.mutant_names:
            self.mutants_by_func[get_func_name(mutant_name)].append(mutant_name)
        self._covered_funcs_cache: dict[str, tuple[str, ...]] = {}
        self._max_cache_size = max_cache_size

    def _get_covered_funcs(self, inp: str) -> tuple[str, ...]:
        """Return normalized function names covered while running the original SUT on inp."""
        cached = self._covered_funcs_cache.get(inp)
        if cached is not None:
            return cached

        with Coverage() as cov:
            self.behaviour(None, inp)

        # Coverage.traceit records (function_name, lineno) tuples; deduplicate raw names first
        raw_names = {
            func_name
            for func_name, _lineno in cov.coverage()
            if isinstance(func_name, str) and func_name != "__exit__"
        }
        funcs = tuple({get_func_name(name) for name in raw_names})

        if len(self._covered_funcs_cache) >= self._max_cache_size:
            self._covered_funcs_cache.clear()
        self._covered_funcs_cache[inp] = funcs
        return funcs

    def run(self, inp):
        original = self.behaviour(None, inp)
        covered_funcs = self._get_covered_funcs(inp)

        candidates = []
        for func in covered_funcs:
            candidates.extend(self.mutants_by_func.get(func, ()))

        # Fall back to all mutants if no covered function names match
        if not candidates:
            candidates = self.mutant_names

        killed = set()
        for mutant_name in candidates:
            if self.behaviour(mutant_name, inp) != original:
                killed.add(mutant_name)

        outcome = self.FAIL if original[0] == "CRASH" else self.PASS
        result = original[1] if original[0] == "OK" else None
        return (result, outcome, killed)