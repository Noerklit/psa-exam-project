# psa-exam-project

## Environment setup

Mutmut 3 does not run natively on Windows, so **work inside WSL** and keep the project on the Linux filesystem (for example `~/psa-exam-project`). Running from `/mnt/c/...` is very slow and uv cannot hardlink across filesystems.

```bash
# one-time: install uv in WSL if needed
curl -LsSf https://astral.sh/uv/install.sh | sh

git clone <repo-url> ~/psa-exam-project
cd ~/psa-exam-project
uv sync
```
NOTICE! if you do not run on a Windows computer, please see guide on this [link](https://docs.astral.sh/uv/getting-started/installation/) to set up uv , and follow the rest of the guide after:

`uv sync` creates `.venv` and installs everything from `uv.lock`, including `pyan` (built from GitHub, so `git` must be installed).

Never activate a pytyhon .venv manually. Use `uv run <command>` for everything. If a conda `(base)` prompt appears, run `conda deactivate`.

(`paths_to_mutate` and `tests_dir` still work but are deprecated in mutmut 3.8.)

## Running things

All commands run from the project root.

### Before running any commands ensure you have run the following to syncronize your setup:
```bash
uv sync
``` 

### How to generate seeds
```bash
uv run gen-seeds
``` 

### How to delete seeds
```bash
uv run delete-seeds
``` 

### pyproject.toml
To add a dependency for the project, run
```bash
uv add <package name>
```
```toml
#Defines mutmut settings
[tool.mutmut] 

# source paths defines where the system mutmut should run on is located
source_paths = ["jsparser_sut"]

# mutmut runs on initial tests, this is where they are located
pytest_add_cli_args_test_selection = ["tests/"]

# Defines if there are any files in the source_paths folder that mutmut should not mutate.
do_not_mutate = ["jsparser_sut/pyjsparserdata.py", "jsparser_sut/std_nodes.py"]

[tool.uv.sources]
pyan = { git = "https://github.com/uds-se/pyan" }

# Is used to define scripts that can then be run with commands as shown in the running things section
[project.scripts]
gen-seeds = "src.util.generate_seeds:main"
delete-seeds = "src.util.delete_seeds:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src"]
```

### How to execute the main part of the project
**This will execute main.py, which runs a GreyBoxFuzzer and a MutationGuidedFuzzer, and prints out and compares the results of the two.**

To run the program, which executes main, running the set amount of trials with the seeds contained in the fuzzing_seeds folder, run the command:
```bash
uv run python -m src.main
```

After executing the command, the program should give you the following prompt:
```bash
Do you want to print details of the run, with samples of input/outputs, and remaining population? [y/N] n
```
After answering this, the rest of the program will run.

### Generation of mutations of SUT
This is for generating and exploring the mutants of the SUT that we later on use for mutation guided fuzzing. This also needs to be done before you can run main.

```bash
uv run mutmut run             # generate mutants and run tests on each
uv run mutmut results         # list survivors / no-test mutants by id
uv run mutmut show <id>       # show the diff for one mutant
uv run mutmut browse          # interactive terminal UI
uv run mutmut apply <id>      # apply a mutant to the source (undo with git checkout)
```

Mutmut writes its mutated copy to `mutants/`. 

Delete this folder if the state gets confused, by running: `rm -rf mutants/`.

### Baseline fuzzer

```bash
uv run python -m src.main
```

This starts the process of comparing the two fuzzers with each other, by using the generated seeds and the generated mutations for this process.

The first thing you will be prompted about is if you want details printed, which will print things like a sample of some of the seeds generated. If you deem to not print details, you will still get the prints of the analysis, like the mutants killed and coverage, max coverage, population size, and the number of unexpected crashes.

The process starts with running the Coverage Guided Fuzzer, followed by the Mutation Guided Fuzzer, and ends with printing a comparison the results of these runs.