# Coverage tool: generated test graphs vs. the answer set (Browser dataset)

This folder computes every number in Research Update 2. One command reproduces all of it.

## Run it

```
pip install -r requirements.txt
python run_all.py                            # scores every run, writes results/
python scripts/make_tables.py                # rebuilds the LaTeX tables used in the report
python tests/test_b2_worked_example.py       # checks the B2 worked example, number by number
```

Runs in a few seconds. Python 3.11 or newer (tested with 3.11). On Windows, type `py` instead of
`python` (and `py -m pip install -r requirements.txt` for the first line).
`run_all.py` also checks the answer-set files against `data/Browser.pptx`; the result
is in `results/answer_set_check.txt`.

## The procedure in five steps

| Step | What happens | Where |
|---|---|---|
| 1. Answer set into files | Each diagram in Browser.pptx is typed into `Bx.dot` (nodes, arrows, labels). The notes (requirement, logical test cases, sparkles) are copied word for word into `Bx.yaml`. Each logical test case is broken into routes. The program then checks the files against the slides automatically. | `data/answer_set/`, `coverage/answer_set.py` |
| 2. Each generated run into files | The run's graph as DOT (`runN.dot`) and its path list unchanged (`runN-TCs.txt`). The program reads each numbered path and lays it on the run's own graph. | `data/runs/<source>/Bx/`, `coverage/graph.py`, `coverage/paths.py` |
| 3. Match labels | Clean both labels, compare word sets (shared / all), match at 0.5 or when every answer-set word is present; never across a negation or an opposite pair. Strict = this rule only. Lenient = also Graphviz boxes as nodes and the reviewed list `data/aliases.yaml`. | `coverage/labels.py`, `coverage/mapping.py` |
| 4. Count | L1 nodes, L2 arrows, L3 tests (routes and paths), L4 sparkles. Precision = matched generated items / all generated items; recall = matched answer-set items / all answer-set items; F1 = 2PR/(P+R). | `coverage/metrics.py`, `coverage/checks.py` |
| 5. Report | `results/summary.csv` and `.xlsx` (every number), `results/audit/*.md` (every decision behind every number), `results/answer_set_check.txt`. | `coverage/report.py`, `run_all.py` |

## Words used

* **Route**: the checkpoints one test path must pass, in order: the start node (unless it is the neutral "Browser"), the event or guard words that tell this test case apart from the others, and the outcome nodes. A logical test case has one or more routes.
* **Walked**: a path walks a route when it passes all the route's checkpoints in order, each at a later
  step than the one before. A path is read as written in `TCs.txt`; whether it is possible in the run's
  own graph is reported separately and does not change what it walks.
* **Needed path**: a path that belongs to the smallest set of paths that still walks every route the run walks. Duplicates and paths that walk no route are not needed.
* **Test case covered**: all of its routes are walked.
* **Strict / lenient**: see Step 3.

## Folder layout

```
run_all.py                     one command for everything
coverage/                      the program (one file per step)
data/Browser.pptx              the answer set as given
data/answer_set/Bx.dot|yaml    Step 1 output, one pair per requirement (+ Bx.png renders)
data/runs/official/B2/         the three B2 OneShot runs: original PNG, re-typed DOT, TCs.txt
data/runs/pilot/Bx/            30 pilot runs: raw reply, DOT, paths, PNG; pilot_manifest.csv
data/pilot_prompt.txt          the prompt used for the pilot runs
data/aliases.yaml              reviewed matches (lenient mode only), each with a reason
data/judgements.yaml           the one sparkle judged by hand (B16 swimlane)
results/                       created by run_all.py
scripts/make_tables.py         LaTeX tables for the report
scripts/make_answer_set_yaml.py  how the YAML files were created from the slides
tests/                         the B2 worked example as automatic checks
```

## Update 3: semantic node-name matching

Question: how much of the gap between strict and lenient can BERT-family similarity close
automatically, without hand-written aliases, and where does it fail?

### One command

```
pip install -r requirements-semantic.txt && python run_all.py --configs all --out results/ && python scripts/make_update3_tex.py
```

Update 2 still installs and runs without torch: `python run_all.py` (default `--configs strict,lenient`)
gives the Update 2 files exactly as before (`results/summary.csv` is byte-identical; the other files
differ only in the line endings Windows writes). The semantic code is imported only when a semantic
config is requested. CPU is enough. The first run downloads four models (about 2.4 GB) and embeds every
label once; later runs read `cache/embeddings/` and do not touch the models. Use a CPU build of torch
(`pip install torch --index-url https://download.pytorch.org/whl/cpu`) to keep the install small.

Options of `run_all.py`: `--configs` (comma-separated, or `all`), `--out`, and `--threshold-file` (read
frozen thresholds from a `thresholds.json` instead of choosing them on the pilot runs).
A config is written `<matcher>[+boxes][+aliases][+multi|+hungarian][+noguards][+noevents]`, for example
`sbert-mpnet+boxes`; see `coverage/configs.py`.

### The matcher ladder

| Id | Config | Method |
|---|---|---|
| M0 | `strict` | the Update 2 word rule (Jaccard 0.5 or containment, with the negation and opposite-word guards) |
| M1 | `lenient` | word rule + labelled boxes + `data/aliases.yaml` (the human ceiling) |
| M2 | `bert-mean` | `bert-base-uncased`, mean-pooled last layer, cosine |
| M3a | `sbert-mini` | `sentence-transformers/all-MiniLM-L6-v2`, cosine |
| M3b | `sbert-mpnet` | `sentence-transformers/all-mpnet-base-v2`, cosine |
| M4 | `cross` | `cross-encoder/stsb-roberta-base`, score 0 to 1 |
| M5 | `hybrid` | word rule OR the best pure semantic matcher (chosen on pilot data) |
| M6 | `context` | MPNet score of the label mixed with the MPNet score of "label, predecessors, successors" (alpha chosen on pilot data) |

Lenient is two switches now: `+boxes` and `+aliases`. Every semantic config is reported with boxes off
(the clean comparison to strict) and with boxes on (the comparison to lenient). Semantic configs never use
aliases. Models are pinned by name and revision in `coverage/semantic.py`.

### Folder layout (new in Update 3)

```
coverage/labels.py        Matcher interface + LexicalMatcher (the old rule, unchanged behaviour)
coverage/semantic.py      embedding / cross-encoder / hybrid / context matchers, caches, pinned models
coverage/configs.py       config names
coverage/gold.py          gold pairs and alias types
coverage/update3.py       thresholds, pair-level evaluation, level scores, gap closed, errors, ablation
coverage/figures.py       the four PDF figures
data/gold/gold_pairs.csv  every generated label x every answer-set node, with the reviewed decision
cache/embeddings/         cached embeddings (model + revision + text)
results/update3/          summary_matchers.csv, pair_eval.csv, threshold_sweep.csv, loro.csv, thresholds.json,
                          gap_closed.csv, error_analysis.csv, error_examples.md, ablation.csv, meta.json,
                          audit/ (one file per run), figures/
scripts/make_update3_tex.py   numbers.tex, tables and figures for the LaTeX files
overleaf/report|slides|slides_pitch/   three independent Overleaf projects (each has main.tex at its root)
results_update2_baseline/ a copy of results/ made before any change, used to prove Update 2 is unchanged
tests/test_update3.py     tests that need no model
requirements-semantic.txt extra dependencies
```

### How thresholds are chosen (no leakage)

1. Gold set: for every generated node, box and arrow label of every run, and every answer-set node of its
   requirement, the gold decision is the Update 2 lenient decision (word rule + aliases + overrides,
   respecting the `requirement` and `runs` scope of each alias). Route event words such as "yes" and
   "do nothing" are paired with every label in the same way.
2. Sweep thresholds 0.30 to 0.95 in steps of 0.05 for each matcher, on the 30 pilot runs only
   (`threshold_sweep.csv`). The context matcher also sweeps alpha in {0.5, 0.6, 0.7, 0.8, 0.9}.
3. Leave-one-requirement-out over the ten pilot requirements: pick the threshold on nine, test on the tenth
   (`loro.csv`, summarised in `thresholds.json`).
4. The final threshold is the one with the best pair-level F1 on all pilot runs. It is frozen and then used
   unchanged for the three official B2 runs. `aliases.yaml` and the gold set are never edited to improve a score.

### Alias types

Each alias in `data/aliases.yaml` gets one type: `context`, `override` (`means: []`), `event_word` (a means
entry starts with `(`), `multi_node` (several real ids) or `synonym` (everything else).
Context aliases (hand list in `coverage/gold.py`, `CONTEXT_ALIASES`): the first seven come from the Update 3
brief; the three B23 entries were added after reading `aliases.yaml`, because their reason says the meaning
holds only "on the 'match' branch".

| Requirement | Alias label |
|---|---|
| B16 | Click Back |
| B12 | Main Window |
| B15 | Main Window |
| B19 | Current Page Displayed |
| B19 | Page Displayed |
| B20 | Document Is Current |
| B11 | the current page is cleared |
| B23 | New Document Becomes Current |
| B23 | New Document Becomes Current Document |
| B23 | Current Document Updated |

Types are exclusive and `context` wins over the others, so two context entries that are also `means: []`
overrides (B11, B20) count as context. The override measure in `pair_eval.csv` (`override_false_matches`) uses
`gold_origin == override` and therefore still includes them.

### Event and guard words (Phase 2.5 decision)

Route checkpoints such as `(yes)`, `(do nothing)`, `(OK | Cancel)` are matched in `metrics._label_ok`: the word
rule, or an alias that lists the word. For semantic configs we added one more way, `Meaning.event_match`: the
wording (each alternative of `(a | b)` on its own) is scored against the label of every step with the same matcher
and the same threshold, after the same guards. It is on by default for semantic configs and can be switched off with
`+noevents` (the ablation table shows the effect). The word rule and aliases are unchanged, so strict and
lenient are unaffected. The gold set contains these event pairs too (`ref_kind = event`), and `pair_eval.csv`
reports them separately (`event_*` columns).

### Known limitations

* Three runs per requirement, thirty pilot runs, and only three official runs (all B2): thresholds rest on a small sample.
* One annotator wrote the gold set and the aliases; there is no second annotator, so no agreement figure.
* Gold = the lenient decisions, so the human ceiling is perfect by construction, and where `aliases.yaml` is silent
  the gold falls back on the word rule, which is itself under test.
* Gold labels are single pairs. Graph-level alignment (for example similarity flooding) is not attempted;
  only the context matcher uses the neighbours of a node, and only through text.
* Arrow labels are matched by label alone (they have no node context).
* Short event words ("yes", "OK") give embeddings little to work with.
* The LaTeX files could not be compiled in the environment where they were produced (no TeX installation);
  they were checked statically. Compile them on Overleaf with pdfLaTeX.
* Hungarian matching is applied to nodes and labelled boxes of a run; arrow labels keep the single-best rule.

## Adding new runs

Put `runN.dot` and `runN-TCs.txt` in `data/runs/<source>/<requirement>/` (for example
`data/runs/official/B20/run1.dot`) and run `python run_all.py` again. Nothing else changes.
If a run only exists as a picture, type its graph into DOT first and render it with
`dot -Tpng runN.dot -o check.png` to compare with the picture.
