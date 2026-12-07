"""
Update 3: semantic label matchers (BERT-family similarity).

Every matcher answers the same question as the Update 2 word rule: "do these two labels mean
the same thing?". They return a score between 0 and 1, and a pair matches when the score reaches
a threshold that was chosen on the pilot runs (see update3.py).

  bert-mean    bert-base-uncased, last layer mean-pooled, cosine similarity
  sbert-mini   sentence-transformers/all-MiniLM-L6-v2, cosine similarity
  sbert-mpnet  sentence-transformers/all-mpnet-base-v2, cosine similarity
  cross        cross-encoder/stsb-roberta-base, score read as 0..1
  hybrid       the word rule OR a semantic matcher
  context      label similarity mixed with the similarity of the nodes' neighbours

Rules shared by all of them
---------------------------
* Text is prepared with labels.clean_text (lower case, no quotes, arrows or punctuation). Stop words
  are kept: embedding models read them.
* The negation / opposite-word guards of labels.py still veto a pair (score 0). Passing
  guards=False switches this off; that is used only in the ablation table.
* Scores are clipped to [0, 1]. The raw cosine is kept for the pair-level CSV (raw_score()).
* Models are pinned by Hugging Face name and revision (MODELS below), run on CPU, with fixed seeds.
* Embeddings are cached in cache/embeddings/<model>.npz, keyed by sha256(model | revision | text),
  so a second run does not touch the model at all.

This module imports torch and transformers only when a matcher is first used, so Update 2 still
runs without them.
"""
import hashlib
import os
import re

from .labels import Matcher, LexicalMatcher, blocked, clean_text, words, THRESHOLD

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_DIR = os.path.join(HERE, "cache", "embeddings")
SEED = 0

# name + revision (commit hash on the Hugging Face hub) of every model used.
MODELS = {
    "bert-mean": dict(kind="bert", name="bert-base-uncased",
                      revision="86b5e0934494bd15c9632b12f734a8a67f723594"),
    "sbert-mini": dict(kind="st", name="sentence-transformers/all-MiniLM-L6-v2",
                       revision="1110a243fdf4706b3f48f1d95db1a4f5529b4d41"),
    "sbert-mpnet": dict(kind="st", name="sentence-transformers/all-mpnet-base-v2",
                        revision="e8c3b32edf5434bc2275fc9bab85f82640a19130"),
    "cross": dict(kind="cross", name="cross-encoder/stsb-roberta-base",
                  revision="d576534b67143e2c70ee9966d7fdbf5835728d13"),
}

_np = None


def _numpy():
    global _np
    if _np is None:
        import numpy
        _np = numpy
    return _np


def _setup_torch():
    """CPU only, fixed seeds, a fixed number of threads (so results do not depend on the machine's load)."""
    import torch
    torch.manual_seed(SEED)
    torch.set_num_threads(int(os.environ.get("COVERAGE_THREADS", "1")))
    torch.use_deterministic_algorithms(True, warn_only=True)
    return torch


def prep(text):
    """Text as the models see it: cleaned, stop words kept."""
    return clean_text(text)


def _key(model_id, *texts):
    m = MODELS[model_id]
    h = hashlib.sha256()
    h.update(f"{m['name']}@{m['revision']}".encode("utf-8"))
    for t in texts:
        h.update(b"\x00")
        h.update(t.encode("utf-8"))
    return h.hexdigest()


class _Cache:
    """A small on-disk dictionary: key -> float32 vector or float, stored in one .npz per model."""

    def __init__(self, model_id, suffix):
        self.path = os.path.join(CACHE_DIR, f"{model_id}.{suffix}.npz")
        self.data, self.dirty = {}, False
        if os.path.exists(self.path):
            np = _numpy()
            z = np.load(self.path, allow_pickle=False)
            keys, vals = z["keys"], z["vals"]
            self.data = {str(k): vals[i] for i, k in enumerate(keys)}

    def save(self):
        if not self.dirty:
            return
        np = _numpy()
        os.makedirs(CACHE_DIR, exist_ok=True)
        keys = sorted(self.data)
        vals = np.stack([np.asarray(self.data[k]) for k in keys]) if keys else np.zeros((0,))
        np.savez(self.path, keys=np.array(keys), vals=vals)
        self.dirty = False


_REGISTRY = {}


def flush_caches():
    """Write every cache that changed to disk."""
    for obj in _REGISTRY.values():
        obj.cache.save()


class Embedder:
    """Turns prepared text into unit vectors for one model (bert-mean, sbert-mini or sbert-mpnet)."""

    def __init__(self, model_id):
        self.model_id = model_id
        self.spec = MODELS[model_id]
        self.cache = _Cache(model_id, "emb")
        self._model = None

    def _load(self):
        if self._model is not None:
            return
        torch = _setup_torch()
        spec = self.spec
        if spec["kind"] == "st":
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(spec["name"], revision=spec["revision"], device="cpu")
        else:
            from transformers import AutoModel, AutoTokenizer
            tok = AutoTokenizer.from_pretrained(spec["name"], revision=spec["revision"])
            mod = AutoModel.from_pretrained(spec["name"], revision=spec["revision"]).eval()
            self._model = (tok, mod, torch)

    def _encode(self, texts):
        np = _numpy()
        self._load()
        if self.spec["kind"] == "st":
            out = self._model.encode(texts, batch_size=32, convert_to_numpy=True,
                                     normalize_embeddings=True, show_progress_bar=False)
            return out.astype(np.float32)
        tok, mod, torch = self._model
        with torch.no_grad():
            enc = tok(texts, padding=True, truncation=True, max_length=128, return_tensors="pt")
            hid = mod(**enc).last_hidden_state
            mask = enc["attention_mask"].unsqueeze(-1).to(hid.dtype)
            mean = (hid * mask).sum(1) / mask.sum(1).clamp(min=1)
            mean = torch.nn.functional.normalize(mean, dim=1)
        return mean.numpy().astype(np.float32)

    def embed_many(self, texts):
        """Make sure every text has a cached vector (computed in sorted batches, so the order is fixed)."""
        todo = sorted({t for t in texts if _key(self.model_id, t) not in self.cache.data})
        for i in range(0, len(todo), 64):
            batch = todo[i:i + 64]
            for t, v in zip(batch, self._encode(batch)):
                self.cache.data[_key(self.model_id, t)] = v
            self.cache.dirty = True

    def vec(self, text):
        k = _key(self.model_id, text)
        if k not in self.cache.data:
            self.embed_many([text])
        return self.cache.data[k]


class CrossScorer:
    """Scores (answer-set label, generated label) pairs with a cross-encoder."""

    def __init__(self, model_id="cross"):
        self.model_id = model_id
        self.spec = MODELS[model_id]
        self.cache = _Cache(model_id, "pair")
        self._model = None

    def _load(self):
        if self._model is None:
            _setup_torch()
            from sentence_transformers import CrossEncoder
            self._model = CrossEncoder(self.spec["name"], revision=self.spec["revision"], device="cpu")

    def predict_many(self, pairs):
        np = _numpy()
        todo = sorted({p for p in pairs if _key(self.model_id, *p) not in self.cache.data})
        for i in range(0, len(todo), 64):
            batch = todo[i:i + 64]
            self._load()
            scores = self._model.predict([list(p) for p in batch], batch_size=32, show_progress_bar=False)
            for p, s in zip(batch, np.asarray(scores, dtype=np.float64).reshape(-1)):
                self.cache.data[_key(self.model_id, *p)] = np.float64(s)
            self.cache.dirty = True

    def score(self, a, b):
        k = _key(self.model_id, a, b)
        if k not in self.cache.data:
            self.predict_many([(a, b)])
        return float(self.cache.data[k])


def get_embedder(model_id):
    if model_id not in _REGISTRY:
        _REGISTRY[model_id] = Embedder(model_id)
    return _REGISTRY[model_id]


def get_cross(model_id="cross"):
    if model_id not in _REGISTRY:
        _REGISTRY[model_id] = CrossScorer(model_id)
    return _REGISTRY[model_id]


def _clip01(x):
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))


# --------------------------------------------------------------------------- matchers
class EmbeddingMatcher(Matcher):
    """Cosine similarity of two labels' embeddings (bert-mean, sbert-mini, sbert-mpnet)."""
    is_semantic = True

    def __init__(self, name, model_id, guards=True):
        self.name, self.model_id, self.guards = name, model_id, guards
        self.emb = get_embedder(model_id)
        self._memo = {}

    def raw_score(self, ref_label, gen_label, ctx=None):
        """Cosine similarity, not clipped and not vetoed by the guards (None for empty text)."""
        a, b = prep(ref_label), prep(gen_label)
        if not a or not b:
            return None
        return float(self.emb.vec(a) @ self.emb.vec(b))

    def score(self, ref_label, gen_label, ctx=None):
        k = (ref_label, gen_label)
        if k in self._memo:
            return self._memo[k]
        raw = self.raw_score(ref_label, gen_label)
        if raw is None or (self.guards and blocked(words(ref_label), words(gen_label))):
            s = 0.0
        else:
            s = _clip01(raw)
        self._memo[k] = s
        return s

    def prepare(self, pairs):
        texts = []
        for ref_label, gen_label, _ctx in pairs:
            texts += [prep(ref_label), prep(gen_label)]
        self.emb.embed_many([t for t in texts if t])

    def with_guards(self, guards):
        return EmbeddingMatcher(self.name, self.model_id, guards)


class CrossMatcher(Matcher):
    """Cross-encoder similarity (stsb-roberta-base): both labels are read together."""
    is_semantic = True

    def __init__(self, name="cross", guards=True):
        self.name, self.guards = name, guards
        self.scorer = get_cross()
        self._memo = {}

    def raw_score(self, ref_label, gen_label, ctx=None):
        a, b = prep(ref_label), prep(gen_label)
        if not a or not b:
            return None
        return self.scorer.score(a, b)

    def score(self, ref_label, gen_label, ctx=None):
        k = (ref_label, gen_label)
        if k in self._memo:
            return self._memo[k]
        raw = self.raw_score(ref_label, gen_label)
        if raw is None or (self.guards and blocked(words(ref_label), words(gen_label))):
            s = 0.0
        else:
            s = _clip01(raw)
        self._memo[k] = s
        return s

    def prepare(self, pairs):
        self.scorer.predict_many([(prep(a), prep(b)) for a, b, _ in pairs if prep(a) and prep(b)])

    def with_guards(self, guards):
        return CrossMatcher(self.name, guards)


class HybridMatcher(Matcher):
    """Matches when the word rule matches OR the semantic matcher passes the threshold."""
    is_semantic = True

    def __init__(self, semantic, name="hybrid"):
        self.name, self.semantic, self.lexical = name, semantic, LexicalMatcher()

    def score(self, ref_label, gen_label, ctx=None):
        ok, j = self.lexical.match(ref_label, gen_label, THRESHOLD)
        return max(j if ok else 0.0, self.semantic.score(ref_label, gen_label, ctx))

    def match(self, ref_label, gen_label, threshold, ctx=None):
        ok, j = self.lexical.match(ref_label, gen_label, THRESHOLD)
        sem = self.semantic.score(ref_label, gen_label, ctx)
        return (ok or sem >= threshold), max(j if ok else 0.0, sem)

    def prepare(self, pairs):
        self.semantic.prepare(pairs)

    @property
    def uses_context(self):
        return self.semantic.uses_context

    def with_guards(self, guards):
        return HybridMatcher(self.semantic.with_guards(guards), self.name)


class ContextMatcher(Matcher):
    """Label similarity mixed with the similarity of the two nodes' neighbours.

    The context text of a node is "<label> | from: <predecessor labels> | to: <successor labels>".
    score = alpha * label_score + (1 - alpha) * context_score. Arrow labels have no context,
    so they are scored by the label alone.
    """
    is_semantic = True
    uses_context = True

    def __init__(self, base, alpha=0.7, name="context"):
        self.name, self.base, self.alpha = name, base, alpha
        self._memo = {}

    def score(self, ref_label, gen_label, ctx=None):
        lab = self.base.score(ref_label, gen_label)
        if not ctx or not ctx.get("ref") or not ctx.get("gen") or lab == 0.0:
            return lab
        k = (ref_label, gen_label, ctx["ref"], ctx["gen"])
        if k not in self._memo:
            a, b = prep(ctx["ref"]), prep(ctx["gen"])
            cs = _clip01(float(self.base.emb.vec(a) @ self.base.emb.vec(b)))
            self._memo[k] = self.alpha * lab + (1.0 - self.alpha) * cs
        return self._memo[k]

    def prepare(self, pairs):
        self.base.prepare(pairs)
        texts = []
        for _a, _b, ctx in pairs:
            if ctx and ctx.get("ref") and ctx.get("gen"):
                texts += [prep(ctx["ref"]), prep(ctx["gen"])]
        self.base.emb.embed_many(texts)

    def with_alpha(self, alpha):
        return ContextMatcher(self.base, alpha, self.name)

    def with_guards(self, guards):
        return ContextMatcher(self.base.with_guards(guards), self.alpha, self.name)


# --------------------------------------------------------------------------- graph context
def _near_concepts(G, nid, forward):
    """Labels of the nearest concept nodes on one side of `nid`, looking through bars and markers."""
    out, seen = [], {nid}
    stack = list(G.successors(nid) if forward else G.predecessors(nid))
    while stack:
        w = stack.pop()
        if w in seen:
            continue
        seen.add(w)
        if G.nodes[w].get("role") == "concept" and G.nodes[w].get("label", "").strip():
            out.append(clean_text(G.nodes[w]["label"]))
        else:
            stack.extend(G.successors(w) if forward else G.predecessors(w))
    return sorted(set(out))[:4]


def _ctx_text(label, before, after):
    return f"{clean_text(label)} | from: {'; '.join(before) or 'none'} | to: {'; '.join(after) or 'none'}"


def node_contexts(tg, use_boxes=False, boxes_only=False):
    """id -> context text. For boxes (boxes_only=True) the neighbours are the nodes just outside the box."""
    G = tg.network(use_boxes=False)
    if not boxes_only:
        return {n.id: _ctx_text(n.label, _near_concepts(G, n.id, False), _near_concepts(G, n.id, True))
                for n in tg.concept_nodes()}
    out = {}
    for b in tg.labelled_boxes():
        before, after = set(), set()
        for e in tg.edges:
            if e.u not in G or e.v not in G:
                continue
            if e.v in b.members and e.u not in b.members:
                before |= _concepts_at(G, e.u, False)
            if e.u in b.members and e.v not in b.members:
                after |= _concepts_at(G, e.v, True)
        out[b.id] = _ctx_text(b.label, sorted(before)[:4], sorted(after)[:4])
    return out


def _concepts_at(G, nid, forward):
    """The label of `nid` if it is a concept node, else the nearest concept labels beyond it."""
    node = G.nodes[nid]
    if node.get("role") == "concept" and node.get("label", "").strip():
        return {clean_text(node["label"])}
    return set(_near_concepts(G, nid, forward))
