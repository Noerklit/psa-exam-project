import os
import random
from typing import Any
from pathlib import Path # For reading seeds.
from fuzzingbook.Grammars import is_valid_grammar, trim_grammar
from fuzzingbook.GrammarFuzzer import GrammarFuzzer
from grammars.es5_grammar import es5_grammar
from jsparser_sut.parser import parse, JsSyntaxError

def gen_seeds(out_dir: str, num_seeds: int, grammar: dict[str, Any] | None, min_nonterminals: int, max_nonterminals: int, rng_seed: int) -> list[str]:
  """Generates seeds based on a grammar
    
    Function takes an output directory, the desired number of seeds, a grammar, min and max nonterminals which
    sets boundaries for the minimum and maximum amount of characters the fuzzer produces before generating a terminal character
    
    Returns a set containing the seeds, if an output directory is given, it will also write the seeds to files in the directory
  """
  # Fallback grammar for now
  if grammar is None:
    grammar = es5_grammar
  
  trimmed_grammar = trim_grammar(grammar)
  
  assert is_valid_grammar(grammar=trimmed_grammar, start_symbol="<start>")
  
  if rng_seed is not None:
    random.seed(rng_seed)
    
  fuzzer = GrammarFuzzer(grammar=trimmed_grammar, min_nonterminals=min_nonterminals, max_nonterminals=max_nonterminals)
  
  seeds: list[str] = []
  seen: set[str] = set()
  tried = 0
  while len(seeds) < num_seeds and tried < 5000:
    tried += 1
    string = fuzzer.fuzz()
    if string in seen:
      continue
    # Is this try block actually what we should do to ensure that a seed is valid? Or is this cherry picking?
    try:
      parse(string)
    except JsSyntaxError:
      continue
    
    seen.add(string)
    seeds.append(string)
    print("Length of seeds: ", len(seeds))
  
  if out_dir:
    write_seeds_to_dir(out_dir, num_seeds, seeds)
  
  return seeds
    

def write_seeds_to_dir(out_dir: str, num_seeds: int, seeds: list[str]):
  output_dir = Path(out_dir)
  output_dir.mkdir(parents=True, exist_ok=True)
  print(out_dir)
  
  if len(os.listdir(output_dir)) >= num_seeds:
    print(
        "There already exists the desired amount of seeds or more, program will now terminate. If you wish to generate new "
        f"seeds, please remove current seeds from the {out_dir}"
        )
    return

  for i, s in enumerate(seeds):
    with open(output_dir / f"seed_{i:03d}.js", "w", encoding="utf-8", newline="") as f:
      f.write(s)
  print(f"Seeds written to files in: {out_dir}")
  
def main():
  gen_seeds(out_dir="fuzzing_seeds", num_seeds=50, grammar=es5_grammar, min_nonterminals=5, max_nonterminals=40, rng_seed=1)

if __name__ == "__main__":
  main()