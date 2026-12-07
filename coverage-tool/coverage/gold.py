"""
Update 3: the gold set of label pairs.

For every generated run (official and pilot), every node, box and arrow label is paired with every
answer-set node of its requirement (and with every route event word such as "yes" or "do nothing").
The gold decision of a pair is the Update 2 lenient decision: word rule + data/aliases.yaml, with
the alias scoping (`requirement`, `runs`) respected. That is the human-reviewed truth.

Output: data/gold/gold_pairs.csv with the columns
    requirement, source, run, element_kind, gen_label, ref_id, ref_label,
    gold (0/1), gold_origin (lexical|alias|override|none), alias_type
plus gen_id (node or box id) and ref_kind (node|event) as extra columns.

Each alias gets one alias_type:
    context     meaning depends on where the label sits in the graph (hand list, CONTEXT_ALIASES)
    override    `means: []`, the alias cancels a wrong automatic match
    event_word  a `means` entry is an event or guard word such as "(yes)" or "(do nothing)"
    multi_node  one label stands for several answer-set nodes
    synonym     everything else (one label, one node, different words)
"""
import csv
import os

from .labels import similarity, contains_all, THRESHOLD, clean_text
from .mapping import Meaning

# (requirement, alias label) pairs whose meaning depends on the graph around the node.
# Started from the list in the Update 3 brief, then extended after reading data/aliases.yaml:
# the three B23 entries say in their reason that the meaning holds "on the 'match' branch".
CONTEXT_ALIASES = [
    ("B16", "Click Back"),
    ("B12", "Main Window"),
    ("B15", "Main Window"),
    ("B19", "Current Page Displayed"),
    ("B19", "Page Displayed"),
    ("B20", "Document Is Current"),
    ("B11", "the current page is cleared"),
    ("B23", "New Document Becomes Current"),
    ("B23", "New Document Becomes Current Document"),
    ("B23", "Current Document Updated"),
]

GOLD_COLUMNS = ["requirement", "source", "run", "element_kind", "gen_label", "ref_id", "ref_label",
                "gold", "gold_origin", "alias_type", "gen_id", "ref_kind"]


def alias_type(alias):
    """The one type of an alias entry (see the module docstring)."""
    means = alias.get("means") or []
    if (alias.get("requirement"), alias["label"]) in CONTEXT_ALIASES:
        return "context"
    if not means:
        return "override"
    if any(str(m).startswith("(") for m in means):
        return "event_word"
    if len(means) > 1:
        return "multi_node"
    return "synonym"


def event_words(spec):
    """Every single event/guard wording used in the routes of a requirement, e.g. 'yes', 'do nothing'."""
    out = []
    for tc in spec["test_cases"]:
        for rt in tc.get("routes", []):
            for cp in rt:
                if cp.startswith("("):
                    for w in cp.strip("()").split("|"):
                        w = w.strip()
                        if w and w not in out:
                            out.append(w)
    return out


def elements(run):
    """The generated elements of a run that carry a label: (kind, id, label)."""
    tg = run.tg
    out = [("node", n.id, n.label) for n in tg.concept_nodes()]
    out += [("box", b.id, b.label) for b in tg.labelled_boxes()]
    seen = set()
    for e in tg.edges:
        key = clean_text(e.label)
        if e.label and key and key not in seen:
            seen.add(key)
            out.append(("arrow", "", e.label))
    return out


def _alias_info(meaning, label):
    """(alias entry or None) of a label under the lenient reading of this run."""
    return meaning._alias_for(label)


def build_gold(data_dir, aliases, refs, runs):
    """Gold rows (dicts) for all runs. refs: {rid: (ref, spec)}. runs: list of corpus.Run."""
    rows = []
    for run in runs:
        ref, spec = refs[run.requirement]
        m = Meaning(ref, run.tg, "lenient", aliases, run.requirement, run.key)
        evs = event_words(spec)
        for kind, gid, label in elements(run):
            a = _alias_info(m, label)
            if kind == "node":
                ids, how, _ = m.of_node(gid)
            elif kind == "box":
                ids, how, _ = m.of_box(gid)
            else:
                ids, how, _ = m.of_label(label)
            if a is not None:
                origin = "override" if not (a.get("means") or []) else "alias"
                atype = alias_type(a)
            else:
                origin = "lexical" if ids else "none"
                atype = ""
            for rn in ref.concept_nodes():
                rows.append(dict(requirement=run.requirement, source=run.source, run=run.run,
                                 element_kind=kind, gen_label=label, ref_id=rn.id, ref_label=rn.label,
                                 gold=int(rn.id in ids), gold_origin=origin, alias_type=atype,
                                 gen_id=gid, ref_kind="node"))
            # route event words: the lenient reading is word rule OR the alias's event words
            aw = m.alias_words(label)
            for w in evs:
                lex = similarity(w, label) >= THRESHOLD or contains_all(w, label)
                via_alias = ("(" + w + ")") in aw
                if via_alias:
                    ev_origin, g = "alias", 1
                elif lex:
                    ev_origin, g = "lexical", 1
                elif a is not None:
                    ev_origin, g = ("override" if not (a.get("means") or []) else "alias"), 0
                else:
                    ev_origin, g = "none", 0
                rows.append(dict(requirement=run.requirement, source=run.source, run=run.run,
                                 element_kind=kind, gen_label=label, ref_id="(" + w + ")", ref_label=w,
                                 gold=g, gold_origin=ev_origin, alias_type=atype if a is not None else "",
                                 gen_id=gid, ref_kind="event"))
    return rows


def write_gold(rows, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=GOLD_COLUMNS)
        w.writeheader()
        w.writerows(rows)


def alias_type_counts(aliases):
    """{type: number of alias entries}, for the README and the report."""
    out = {}
    for a in aliases:
        t = alias_type(a)
        out[t] = out.get(t, 0) + 1
    return out
