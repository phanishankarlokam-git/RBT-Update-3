"""
Finding and loading the data: answer sets (data/answer_set/Bx.*) and generated runs
(data/runs/<source>/Bx/runN.dot + runN-TCs.txt).

Used by run_all.py (Update 2 and Update 3) and by the Update 3 modules, so every part of the
tool walks the data in the same order.
"""
import glob
import os
import re
from dataclasses import dataclass

from .graph import load_dot
from .paths import parse_paths


def req_order(rid):
    """Sort key for requirement ids: B2 < B5 < B11."""
    return int(re.sub(r"\D", "", rid) or 0)


def requirement_ids(data_dir):
    """Requirement ids that have an answer set, in numeric order."""
    ans_dir = os.path.join(data_dir, "answer_set")
    return sorted((os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ans_dir, "B*.yaml"))), key=req_order)


@dataclass
class Run:
    requirement: str
    source: str            # official | pilot
    run: str               # run1, run2, ...
    tg: object             # TestGraph
    paths: list            # TestPath list

    @property
    def key(self):
        return f"{self.source}/{self.run}"


def iter_runs(data_dir, rid):
    """Every generated run found on disk for requirement `rid`."""
    runs_dir = os.path.join(data_dir, "runs")
    for source in sorted(os.listdir(runs_dir)):
        rdir = os.path.join(runs_dir, source, rid)
        if not os.path.isdir(rdir):
            continue
        for dot in sorted(glob.glob(os.path.join(rdir, "run*.dot")),
                          key=lambda p: int(re.sub(r"\D", "", os.path.basename(p)) or 0)):
            run = os.path.basename(dot)[:-4]
            tcs_path = os.path.join(rdir, f"{run}-TCs.txt")
            tg = load_dot(dot)
            text = open(tcs_path, encoding="utf-8").read() if os.path.exists(tcs_path) else ""
            yield Run(rid, source, run, tg, parse_paths(text, tg))
