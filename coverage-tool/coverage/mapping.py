"""
STEP 3 (second half): what does each element of a generated graph stand for?

For every node, box (cluster) and arrow label of a generated run we decide which
answer-set node it stands for, using the label rule in labels.py.

Two modes are always reported side by side:

  strict   only the automatic word rule; boxes (clusters) are ignored.
  lenient  the same, plus
             - labelled boxes count as nodes (a box is read as a composite node), and
             - the alias list data/aliases.yaml: equivalences a person has checked and
               written down with a reason (e.g. "Dynamic Content Area" = "To Be Implemented").

The difference between the two modes shows how much of a score depends on human judgement.

Update 3 splits "lenient" into two independent switches, `use_boxes` and `use_aliases`, and lets
the word rule be replaced by any other matcher (see labels.Matcher and semantic.py):

  strict   = lexical matcher, no boxes, no aliases
  lenient  = lexical matcher, boxes, aliases
  other configurations choose the matcher and the two switches freely.
"""
import fnmatch

import yaml

from .labels import LexicalMatcher, clean_text, blocked, words


def load_aliases(path):
    try:
        data = yaml.safe_load(open(path, encoding="utf-8")) or []
    except FileNotFoundError:
        data = []
    return data


LEGACY_SWITCHES = {"strict": (False, False), "lenient": (True, True)}


class Meaning:
    """What each label of one generated run stands for.

    mode        "strict" or "lenient" (the Update 2 settings) or any other config name;
                for other names pass use_boxes and use_aliases explicitly.
    matcher     a labels.Matcher; the default is the Update 2 word rule.
    multi       "single" (best one id), "multi" (all ids within delta of the best) or
                "hungarian" (one-to-one assignment over the whole run).
    threshold   score a pair needs to match; the default is the matcher's own.
    events      let a semantic matcher also read labels as route event words ("yes", "do nothing").
    """

    def __init__(self, ref_graph, run_graph, mode, aliases=(), requirement="", run_key="",
                 matcher=None, use_boxes=None, use_aliases=None, multi="single", threshold=None,
                 delta=0.05, events=False):
        self.mode = mode
        dflt = LEGACY_SWITCHES.get(mode, (False, False))
        self.use_boxes = dflt[0] if use_boxes is None else use_boxes
        self.use_aliases = dflt[1] if use_aliases is None else use_aliases
        self.matcher = matcher if matcher is not None else LexicalMatcher()
        self.multi = multi
        self.delta = delta
        self.events = events
        self.threshold = self.matcher.default_threshold() if threshold is None else threshold
        self.ref = ref_graph
        self.ref_labels = {n.id: n.label for n in ref_graph.concept_nodes()}
        self.run = run_graph
        self.aliases = []
        if self.use_aliases:
            for a in aliases:
                if a.get("requirement") not in (requirement, "*"):
                    continue
                runs = a.get("runs", ["*"])
                if not any(fnmatch.fnmatch(run_key, r) for r in runs):
                    continue
                self.aliases.append(a)
        self._cache = {}
        self._ref_ctx = None
        self._gen_ctxs = None
        self._assign = None                    # (kind, id) -> (ids, how, score) when multi == "hungarian"

    # -------------------------------------------------------------- context (context matcher only)
    def ref_ctx(self):
        """id -> context string of every answer-set node."""
        if self._ref_ctx is None:
            from .semantic import node_contexts
            self._ref_ctx = node_contexts(self.ref, use_boxes=False)
        return self._ref_ctx

    def _gen_ctx(self, kind, gid):
        """Context string of a generated node or box, or None when the matcher ignores context."""
        if not self.matcher.uses_context:
            return None
        if self._gen_ctxs is None:
            from .semantic import node_contexts
            self._gen_ctxs = {"node": node_contexts(self.run, use_boxes=False),
                              "box": node_contexts(self.run, use_boxes=True, boxes_only=True)}
        return self._gen_ctxs[kind].get(gid)

    # -------------------------------------------------------------- labels
    def _alias_for(self, text):
        key = clean_text(text)
        for a in self.aliases:
            if clean_text(a["label"]) == key:
                return a
        return None

    def of_label(self, text, ctx=None):
        """(set of answer-set ids, how, score) for a piece of text. ctx is the context string of
        the generated element (context matcher only)."""
        key = (clean_text(text), ctx)
        if key in self._cache:
            return self._cache[key]
        a = self._alias_for(text)
        if a is not None:
            ids = {m for m in a["means"] if not str(m).startswith("(")}
            res = (ids, "alias: " + a.get("reason", ""), 1.0)
        else:
            multi = "multi" if self.multi == "multi" else "single"
            ref_ctx = self.ref_ctx() if self.matcher.uses_context else None
            ids, how, score = self.matcher.resolve(text, self.ref_labels, self.threshold, multi,
                                                   self.delta, ctx, ref_ctx)
            res = (set(ids), how, score)
        self._cache[key] = res
        return res

    def alias_words(self, text):
        """Event/guard words an alias says this text stands for, e.g. '(do nothing)'."""
        key = clean_text(text)
        out = set()
        for a in self.aliases:
            if clean_text(a["label"]) == key:
                out |= {m for m in a["means"] if str(m).startswith("(")}
        return out

    def event_match(self, word, text):
        """Does a semantic matcher read `text` as the route event word (e.g. 'yes', 'do nothing')?
        Always False for the word rule, which has its own test in metrics._label_ok."""
        if not (self.events and self.matcher.is_semantic):
            return False
        if blocked(words(word), words(text)):
            return False
        return self.matcher.match(word, text, self.threshold, None)[0]

    # -------------------------------------------------------------- graph elements
    def _assignment(self):
        """multi == "hungarian": one-to-one assignment of the run's nodes (and boxes) to answer-set
        nodes that maximises the total score. Pairs under the threshold are dropped."""
        if self._assign is not None:
            return self._assign
        import numpy as np
        from scipy.optimize import linear_sum_assignment
        items = [("node", n.id, n.label) for n in self.run.nodes.values() if n.role == "concept"]
        if self.use_boxes:
            items += [("box", b.id, b.label) for b in self.run.labelled_boxes()]
        items = [it for it in items if self._alias_for(it[2]) is None]
        rids = list(self.ref_labels)
        self._assign = {}
        if items and rids:
            S = np.zeros((len(items), len(rids)))
            for i, (kind, gid, label) in enumerate(items):
                ctx = self._gen_ctx(kind, gid)
                for j, rid in enumerate(rids):
                    c = {"ref": self.ref_ctx().get(rid), "gen": ctx} if ctx is not None else None
                    ok, sc = self.matcher.match(self.ref_labels[rid], label, self.threshold, c)
                    S[i, j] = sc if ok else 0.0
            rows, cols = linear_sum_assignment(1.0 - S)
            for i, j in zip(rows, cols):
                if S[i, j] > 0.0:
                    kind, gid, _ = items[i]
                    self._assign[(kind, gid)] = ({rids[j]}, "semantic", float(S[i, j]))
        return self._assign

    def _of_element(self, kind, gid, label):
        if self.multi == "hungarian" and self._alias_for(label) is None:
            hit = self._assignment().get((kind, gid))
            return hit if hit is not None else (set(), "none", 0.0)
        return self.of_label(label, self._gen_ctx(kind, gid))

    def of_node(self, node_id):
        n = self.run.nodes.get(node_id)
        if n is None or n.role != "concept":
            return set(), "not a concept node", 0.0
        return self._of_element("node", node_id, n.label)

    def of_box(self, box_id):
        if not self.use_boxes:
            return set(), "boxes ignored in strict mode", 0.0
        b = self.run.boxes.get(box_id)
        if b is None or not b.label.strip():
            return set(), "unlabelled box", 0.0
        return self._of_element("box", box_id, b.label)

    def of_network_node(self, g_node):
        if str(g_node).startswith("box:"):
            return self.of_box(g_node[4:])[0]
        return self.of_node(g_node)[0]

    def of_step(self, step):
        if step.kind == "node":
            return self.of_node(step.ref)[0]
        if step.kind == "box":
            return self.of_box(step.ref)[0]
        out = set()                                  # arrow labels and unknown steps
        for lab in (step.labels or [step.text]):
            out |= self.of_label(lab)[0]
        return out
