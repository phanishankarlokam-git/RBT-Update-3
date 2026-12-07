"""
Checks for the Update 3 machinery that do not need any model: the matcher interface, the two
switches of lenient mode, multi / hungarian matching, the config names, and the alias types.
Run with:  python tests/test_update3.py      (or python -m pytest tests/)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from coverage.answer_set import load
from coverage.configs import parse_config, main_configs
from coverage.gold import alias_type, event_words
from coverage.graph import load_dot
from coverage.labels import LexicalMatcher, Matcher, best_match
from coverage.mapping import Meaning, load_aliases

DATA = os.path.join(ROOT, "data")
ALIASES = load_aliases(os.path.join(DATA, "aliases.yaml"))


class WordOverlap(Matcher):
    """A tiny stand-in for a semantic matcher: overlap of lower-case words, no model needed."""
    name = "fake"
    is_semantic = True

    def score(self, ref_label, gen_label, ctx=None):
        a, b = set(ref_label.lower().split()), set(gen_label.lower().split())
        return len(a & b) / len(a | b) if a | b else 0.0


def _b2(i=1):
    ref, _ = load(os.path.join(DATA, "answer_set"), "B2")
    tg = load_dot(os.path.join(DATA, "runs", "official", "B2", f"run{i}.dot"))
    return ref, tg


def test_lexical_matcher_is_the_old_rule():
    cands = {"a": "Launching Browser", "b": "Browser", "c": "No Current Page"}
    for label in ["Launch Browser", "Browser", "Current Page", "No Current Page", "Open"]:
        rid, score, how = best_match(label, cands)
        ids, how2, score2 = LexicalMatcher().resolve(label, cands, 0.5)
        assert ids == ({rid} if rid is not None else set()) and how == how2 and score == score2


def test_switches_split_lenient():
    ref, tg = _b2(2)
    strict = Meaning(ref, tg, "strict", ALIASES, "B2", "official/run2")
    lenient = Meaning(ref, tg, "lenient", ALIASES, "B2", "official/run2")
    boxes_only = Meaning(ref, tg, "strict+boxes", ALIASES, "B2", "official/run2", use_boxes=True, use_aliases=False)
    assert (strict.use_boxes, strict.use_aliases) == (False, False)
    assert (lenient.use_boxes, lenient.use_aliases) == (True, True)
    assert boxes_only.use_boxes and not boxes_only.aliases
    box = next(iter(tg.labelled_boxes()))
    assert strict.of_box(box.id)[0] == set()                 # strict ignores boxes
    assert boxes_only.of_box(box.id)[1] != "boxes ignored in strict mode"   # the box switch alone reads them


def test_multi_returns_every_close_id():
    ref, tg = _b2(1)
    ref_labels = {"x": "alpha beta", "y": "alpha beta gamma", "z": "delta"}
    m = WordOverlap()
    ids, how, _ = m.resolve("alpha beta", ref_labels, 0.5, "single")
    assert ids == {"x"}
    ids, _, _ = m.resolve("alpha beta", ref_labels, 0.5, "multi", 0.4)
    assert ids == {"x", "y"}


def test_hungarian_is_one_to_one():
    ref, tg = _b2(1)
    m = Meaning(ref, tg, "fake+hungarian", (), "B2", "official/run1", matcher=WordOverlap(), use_boxes=False,
                use_aliases=False, multi="hungarian", threshold=0.01)
    used = [i for n in tg.concept_nodes() for i in m.of_node(n.id)[0]]
    assert len(used) == len(set(used))


def test_config_names():
    c = parse_config("sbert-mpnet+boxes+noguards")
    assert c.base == "sbert-mpnet" and c.use_boxes and not c.guards and c.events and not c.use_aliases
    assert parse_config("lenient").use_aliases and parse_config("lenient").use_boxes
    assert parse_config("strict").events is False
    assert parse_config("hybrid+multi").multi == "multi"
    assert len(main_configs()) == len(set(main_configs()))
    for bad in ("nonsense", "strict+oops", "cross+multi+hungarian"):
        try:
            parse_config(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_alias_types():
    by = {(a["requirement"], a["label"]): alias_type(a) for a in ALIASES}
    assert by[("B7", "Back, Forward, Home, Reload Present?")] == "multi_node"
    assert by[("B16", "Click Back (no previous page: disabled or no-op)")] == "event_word"
    assert by[("B15", "About Pop-up Window Closed")] == "override"
    assert by[("B16", "Click Back")] == "context"
    assert by[("B5", "Extra Option Found")] == "synonym"


def test_event_words_of_b16():
    _, spec = load(os.path.join(DATA, "answer_set"), "B16")
    assert "do nothing" in event_words(spec) and "yes" in event_words(spec)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
    print("all checks passed")
