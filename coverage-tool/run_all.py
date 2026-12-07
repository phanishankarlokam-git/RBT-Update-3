#!/usr/bin/env python3
"""
One command that produces every number in Update 2.

    python run_all.py                         # score everything, write results/
    python run_all.py --pptx Browser.pptx     # check the answer-set files against another copy of the slides

It can be started from any folder. If data/Browser.pptx exists, the check against the slides
runs automatically.

What it does, requirement by requirement (B2, B5, ... B23):
  1. reads the answer set (data/answer_set/Bx.dot + Bx.yaml)
  2. reads every run it can find (data/runs/<source>/Bx/runN.dot + runN-TCs.txt)
  3. matches labels (strict and lenient), then
  4. counts L1 nodes, L2 arrows, L3 tests, L4 sparkles for each run, and
  5. writes results/summary.csv, results/summary.xlsx and one audit file per run.

Update 3 adds semantic matchers. They are switched on with --configs:

    python run_all.py --configs strict,lenient          # Update 2 only (the default), no extra dependencies
    python run_all.py --configs all --out results/      # Update 2 + everything in Update 3 (needs requirements-semantic.txt)
    python run_all.py --configs strict,sbert-mpnet,sbert-mpnet+boxes

A config name is  <matcher>[+boxes][+aliases][+multi|+hungarian][+noguards][+events]  with matcher one of
strict (=lexical), lenient (=lexical+boxes+aliases), bert-mean, sbert-mini, sbert-mpnet, cross, hybrid, context.
Update 3 files go to <out>/update3/. The Update 2 files (summary.csv, audit/) are never changed by them.

It also scores the answer set against itself ("answer-set" rows): its own paths are
generated the way a path-coverage tool would do it. Those rows are a reference point: what
path listing achieves on the expert's own graph.
"""
import argparse
import os
import sys

import yaml

from coverage.corpus import req_order, requirement_ids, iter_runs
from coverage.answer_set import load as load_answer_set, check_against_pptx
from coverage.graph import enumerate_paths
from coverage.paths import paths_from_enumeration
from coverage.mapping import Meaning, load_aliases
from coverage.metrics import level1, level2, level3, level4
from coverage import report

MODES = ("strict", "lenient")
HERE = os.path.dirname(os.path.abspath(__file__))


def score(ref, spec, tg, paths, aliases, judgements, rid, run_key, modes=MODES):
    """Level 1-4 results of one run in each Update 2 mode."""
    out = {}
    for mode in modes:
        m = Meaning(ref, tg, mode, aliases, rid, run_key)
        out[mode] = (level1(ref, tg, m), level2(ref, tg, m), level3(spec, paths, m),
                     level4(ref, spec, tg, m, judgements, run_key))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default=os.path.join(HERE, "data"))
    ap.add_argument("--out", default=os.path.join(HERE, "results"))
    ap.add_argument("--pptx", default=None, help="Browser.pptx, to check the answer-set files against the slides "
                                                 "(default: data/Browser.pptx when it exists)")
    ap.add_argument("--configs", default="strict,lenient",
                    help="comma-separated configs, or 'all' (Update 2 modes + every Update 3 matcher); "
                         "default: strict,lenient")
    ap.add_argument("--threshold-file", default=None,
                    help="thresholds.json with frozen thresholds for the semantic matchers "
                         "(default: choose them on the pilot runs and write <out>/update3/thresholds.json)")
    args = ap.parse_args()
    requested = [c.strip() for c in args.configs.split(",") if c.strip()]
    extra = [c for c in requested if c not in MODES]          # Update 2 modes are always scored
    if args.pptx is None and os.path.exists(os.path.join(args.data, "Browser.pptx")):
        args.pptx = os.path.join(args.data, "Browser.pptx")

    ans_dir = os.path.join(args.data, "answer_set")
    os.makedirs(os.path.join(args.out, "audit"), exist_ok=True)
    aliases = load_aliases(os.path.join(args.data, "aliases.yaml"))
    jl = yaml.safe_load(open(os.path.join(args.data, "judgements.yaml"), encoding="utf-8")) or []
    judgements = {(j["requirement"], j["run"], j["sparkle"]): j for j in jl}

    rids = requirement_ids(args.data)
    rows, profile = [], []
    for rid in rids:
        ref, spec = load_answer_set(ans_dir, rid)

        # the answer set scored against itself (perfect graph, paths enumerated automatically)
        base_paths = paths_from_enumeration(enumerate_paths(ref), ref)
        res = score(ref, spec, ref, base_paths, aliases, judgements, rid, "answer-set", MODES)
        for mode in MODES:
            rows.append(report.row_for(rid, "answer-set", "enumerated", mode, *res[mode]))
        report.write_audit(os.path.join(args.out, "audit", f"{rid}-answer-set.md"),
                           f"{rid}: the answer set scored against itself", ref, spec, ref, base_paths, res)

        tcs = spec["test_cases"]
        profile.append({
            "requirement": rid,
            "answer_nodes": res["strict"][0]["n_ref"],
            "answer_arrow_pairs": res["strict"][1]["n_ref"],
            "test_cases": len(tcs),
            "routes": res["strict"][2]["n_routes"],
            "relational_test_cases": len(res["strict"][2]["relational"]),
            "sparkles": len(spec["sparkles"]),
            "manual_sparkles": sum(1 for s in spec["sparkles"] if s["check"]["type"] == "manual"),
            "enumerated_paths": len(base_paths),
            "baseline_L3_recall": res["strict"][2]["recall"],
            "baseline_L3_precision": res["strict"][2]["precision"],
            "baseline_test_cases_covered": len(res["strict"][2]["tc_covered"]),
        })

        # every generated run found on disk
        for r in iter_runs(args.data, rid):
            res = score(ref, spec, r.tg, r.paths, aliases, judgements, rid, r.key, MODES)
            for mode in MODES:
                rows.append(report.row_for(rid, r.source, r.run, mode, *res[mode]))
            report.write_audit(os.path.join(args.out, "audit", f"{rid}-{r.source}-{r.run}.md"),
                               f"{rid}, {r.source} {r.run}", ref, spec, r.tg, r.paths, res)

    report.write_csv(rows, os.path.join(args.out, "summary.csv"))
    report.write_xlsx(rows, os.path.join(args.out, "summary.xlsx"))
    with open(os.path.join(args.out, "answer_set_profile.csv"), "w", encoding="utf-8") as f:
        f.write(",".join(profile[0].keys()) + "\n")
        for p in profile:
            f.write(",".join(str(round(v, 4) if isinstance(v, float) else v) for v in p.values()) + "\n")

    if args.pptx:
        try:
            diffs = check_against_pptx(args.pptx, ans_dir, rids)
        except ImportError:
            diffs = None
            print("python-pptx is not installed, so the check against the slides was skipped "
                  "(pip install -r requirements.txt)")
        if diffs is not None:
            check_path = os.path.join(args.out, "answer_set_check.txt")
            with open(check_path, "w", encoding="utf-8") as f:
                f.write("Differences between the answer-set files and Browser.pptx\n")
                f.write("\n".join(diffs) if diffs else "None: every shape and arrow label on the slides is encoded.")
                f.write("\n")
            print(f"answer-set check: {len(diffs)} difference(s), see {check_path}")

    print(f"{len(rows)} result rows for {len(rids)} requirements written to {args.out}")
    if extra:
        from coverage import update3                 # lazy: needs requirements-semantic.txt
        update3.run(args, requested, aliases, judgements)
    for r in rows:
        if r["mode"] == "strict" and r["source"] != "pilot":
            print(f"  {r['requirement']:4} {r['source']:10} {r['run']:10} "
                  f"L1 F1 {report.pct(r['L1_f1']):>5}  L2 F1 {report.pct(r['L2_f1']):>5}  "
                  f"L3 R {report.pct(r['L3_recall']):>5} P {report.pct(r['L3_precision']):>5}  "
                  f"TC {r['test_cases_covered']}/{r['test_cases_total']}  L4 {r['L4_met']}/{r['L4_total']}")


if __name__ == "__main__":
    sys.exit(main())
