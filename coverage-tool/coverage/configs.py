"""
Update 3: configuration names.

A config is written  <matcher>[+boxes][+aliases][+multi|+hungarian][+noguards][+noevents]

  matcher   strict (the Update 2 word rule), bert-mean, sbert-mini, sbert-mpnet, cross, hybrid, context
            ("lenient" is the shortcut for strict+boxes+aliases)
  +boxes    labelled Graphviz boxes count as nodes
  +aliases  data/aliases.yaml is applied (the human ceiling; never used by the semantic matchers in the main table)
  +multi    a label may stand for several answer-set nodes (all within 0.05 of the best score)
  +hungarian  one-to-one assignment of a run's nodes to answer-set nodes
  +noguards   the negation / opposite-word guards are switched off (ablation only)
  +noevents   route event words ("yes", "do nothing") are matched by the word rule only

Matcher ids used in the report: M0 strict, M1 lenient, M2 bert-mean, M3a sbert-mini, M3b sbert-mpnet,
M4 cross, M5 hybrid, M6 context.
"""
from dataclasses import dataclass

SEMANTIC = ["bert-mean", "sbert-mini", "sbert-mpnet", "cross", "hybrid", "context"]
MATCHER_ID = {"strict": "M0", "lenient": "M1", "bert-mean": "M2", "sbert-mini": "M3a", "sbert-mpnet": "M3b",
              "cross": "M4", "hybrid": "M5", "context": "M6"}
FLAGS = {"boxes", "aliases", "multi", "hungarian", "noguards", "noevents"}


@dataclass(frozen=True)
class Config:
    name: str
    base: str                 # strict | bert-mean | ...
    use_boxes: bool
    use_aliases: bool
    multi: str                # single | multi | hungarian
    guards: bool
    events: bool

    @property
    def matcher(self):
        return "lenient" if self.name == "lenient" else self.base

    @property
    def is_semantic(self):
        return self.base in SEMANTIC


def parse_config(name):
    """Config object for a config name; raises ValueError for an unknown name."""
    if name == "lenient":
        return Config("lenient", "strict", True, True, "single", True, False)
    parts = name.split("+")
    base, flags = parts[0], set(parts[1:])
    if base not in ["strict"] + SEMANTIC:
        raise ValueError(f"unknown matcher '{base}' in config '{name}'")
    bad = flags - FLAGS
    if bad:
        raise ValueError(f"unknown flag(s) {sorted(bad)} in config '{name}'")
    if {"multi", "hungarian"} <= flags:
        raise ValueError(f"config '{name}' asks for both multi and hungarian")
    multi = "multi" if "multi" in flags else ("hungarian" if "hungarian" in flags else "single")
    semantic = base in SEMANTIC
    return Config(name, base, "boxes" in flags, "aliases" in flags, multi, "noguards" not in flags,
                  semantic and "noevents" not in flags)


def main_configs():
    """The configs of the main results table: the Update 2 modes, the two switches of lenient
    taken alone, and every semantic matcher with boxes off and on."""
    out = ["strict", "strict+boxes", "strict+aliases", "lenient"]
    for m in SEMANTIC:
        out += [m, m + "+boxes"]
    return out


def ablation_configs(best):
    """Variants of the best matcher for the ablation table."""
    out = []
    for boxes in ("", "+boxes"):
        out += [best + boxes, best + boxes + "+noguards", best + boxes + "+noevents",
                best + boxes + "+multi", best + boxes + "+hungarian"]
    return out
