# Coverage tool: simple overview

## In plain words

We wanted to know: **can an AI design software tests as well as a human expert?**

For 10 requirements of a web browser (for example, "when the browser starts, show the main
screen"), an expert has already drawn the ideal test diagram. We gave the same requirements
to an AI and asked it to draw its own test diagram and list its test paths.

This tool lines up the AI's work against the expert's and marks it like a teacher grading
homework. It checks whether the AI found the same steps, connected them the same way,
covered the same test cases and made the same smart design choices. Each score is a
percentage, and every decision is written down so anyone can check why a score is what it is.

**Short answer so far:** the AI usually finds the main steps and many of the test paths. It
often connects them differently and mostly misses the expert's cleverer modelling choices.

## What this project does (in one paragraph)

It compares test graphs written by an AI (from the requirement text alone) with the expert's
"answer set" diagrams in `data/Browser.pptx`, for 10 Browser requirements (B2, B5, B7, B11,
B12, B15, B16, B19, B20, B23). It gives each AI run a score on 4 levels: L1 nodes, L2 arrows,
L3 test paths, L4 "sparkles" (the expert's modelling decisions). These scores are the
numbers in Research Update 2.

## Models used

| Runs | Model | Details |
|---|---|---|
| Pilot runs (30: 3 per requirement) | **Claude Sonnet 5** (`claude-sonnet-5`) | Made in September 2026. Each run was a new session that got only the requirement text and the prompt in `data/pilot_prompt.txt`, with no tools and no access to the answer set. Every run is logged in `data/runs/pilot/pilot_manifest.csv`. They are used only to test the tool on every requirement. |
| Official runs (3, B2 only) | **"OneShot" generator, model unknown** | They came only as pictures and were re-typed into DOT by hand. The report lists the model and prompt behind them as an open question. |

The scoring tool itself uses **no machine learning**. It matches labels with fixed word-overlap
rules (`coverage/labels.py`), so every score can be repeated exactly.

Limitation: so far only one model and one prompt have been tested, with 3 runs per requirement.

## Is it running?

**Yes.** Checked on 2026-10-25 with Python 3.14 after `py -m pip install -r requirements.txt`:

- `py run_all.py` finished with no errors. It wrote 66 result rows for 10 requirements.
- `py tests/test_b2_worked_example.py`: all 5 checks passed.
- The new output is the same as the saved `results/` folder. The only difference is line
  endings, so the saved numbers can be reproduced.
- The slide check still reports 2 known differences, both in B23. See
  `results/answer_set_check.txt`.

Note: the packages in `requirements.txt` are not installed for your system Python yet. You
must install them first, or `run_all.py` stops with `No module named 'networkx'`.

---

## Folders and files

### Top level

| File | Purpose |
|---|---|
| `run_all.py` | The main command. It reads all the data, scores every run and writes everything into `results/`. |
| `README.md` | The original instructions: how to run it, the 5-step procedure and the words used. |
| `requirements.txt` | The Python packages needed: networkx, pydot, pyyaml, openpyxl, python-pptx. |
| `.gitignore` | Files git should ignore, such as caches and Office temp files. |
| `PROJECT_OVERVIEW.md` | This file. |

### `coverage/`: the program itself (one file per step)

| File | Purpose |
|---|---|
| `__init__.py` | Empty. It makes the folder a Python package. |
| `answer_set.py` | Step 1. Loads the expert answer set (`Bx.dot` + `Bx.yaml`) and checks it against the slides in `Browser.pptx` to catch typing mistakes. |
| `graph.py` | Steps 1–2. Reads any DOT graph (expert or AI) into the same kind of object and lists all paths through a graph. |
| `paths.py` | Step 2. Reads the AI's numbered path list (`runN-TCs.txt`) and places each path on the run's own graph. |
| `labels.py` | Step 3. Decides whether two labels mean the same thing, using word overlap and a negation check. |
| `mapping.py` | Step 3. Works out which expert node each AI node stands for, in strict and lenient mode. Lenient mode also uses `aliases.yaml`. |
| `metrics.py` | Step 4. Counts precision, recall and F1 for L1 nodes, L2 arrows, L3 paths/test cases and L4 sparkles. |
| `checks.py` | Step 4 (L4). The small automatic checks behind each sparkle, such as "has a fan-out" or "uses the term X". |
| `report.py` | Step 5. Writes `summary.csv`, `summary.xlsx` and the audit files. |

### `data/`: the inputs

| File / folder | Purpose |
|---|---|
| `Browser.pptx` | The original expert answer set (the slides). |
| `answer_set/Bx.dot` | The expert diagram for requirement Bx, typed into DOT. |
| `answer_set/Bx.yaml` | The slide notes for Bx: requirement text, test cases split into routes, and sparkles. |
| `answer_set/Bx.png` | A picture of `Bx.dot`, to compare with the slide by eye. |
| `runs/official/B2/` | The 3 official B2 runs: the original picture (`.original.png`), the graph re-typed as DOT, and the path list (`-TCs.txt`). |
| `runs/pilot/Bx/` | 30 pilot runs (3 per requirement). Each run has the AI's raw reply (`.raw.md`), its graph (`.dot`), its paths (`-TCs.txt`) and a picture (`.png`). |
| `runs/pilot/pilot_manifest.csv` | A log of each pilot run: model, time, and whether the prompt matched. |
| `pilot_prompt.txt` | The exact prompt given to the AI for the pilot runs. |
| `aliases.yaml` | Matches a person reviewed, such as "Dynamic Content Area" = HTML display zone. Used only in lenient mode. |
| `judgements.yaml` | The one sparkle judged by hand: the B16 swimlane. |

### `results/`: the outputs (recreated by `run_all.py`)

| File / folder | Purpose |
|---|---|
| `summary.csv` | Every score: one row per requirement × run × mode. |
| `summary.xlsx` | The same scores in a formatted Excel file. |
| `answer_set_profile.csv` | The size of each expert answer set (nodes, arrows, test cases, routes, sparkles). |
| `answer_set_check.txt` | Differences between the typed answer set and the slides (currently 2, both B23). |
| `audit/*.md` | One file per run, explaining every match decision behind every number. |
| `tables/*.tex` | LaTeX tables used in the Update 2 report, built by `scripts/make_tables.py`. |

### `scripts/`: helpers

| File | Purpose |
|---|---|
| `make_tables.py` | Builds the LaTeX tables in `results/tables/` from `summary.csv`, so no report number is typed by hand. |
| `make_answer_set_yaml.py` | A one-time helper that created the `data/answer_set/Bx.yaml` files from the slide notes. Not needed for normal runs. |

### `tests/`: checks

| File | Purpose |
|---|---|
| `test_b2_worked_example.py` | Checks that the tool reproduces the B2 worked example in the report, number by number. |

---

## How to run (Windows)

```
py -m pip install -r requirements.txt
py run_all.py
py scripts/make_tables.py
py tests/test_b2_worked_example.py
```
