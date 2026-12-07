"""
Update 3 pipeline: semantic node-name matching.

run() is called by run_all.py when --configs asks for anything beyond strict / lenient. In order:

  1. gold set       data/gold/gold_pairs.csv (lenient decisions as the reviewed truth, see gold.py)
  2. thresholds     chosen on the 30 PILOT runs only: a sweep, leave-one-requirement-out, then one
                    frozen threshold per matcher (results/update3/thresholds.json)
  3. pair-level     precision / recall / F1 of every matcher against the gold set (pair_eval.csv)
  4. level scores   every config x every run, L1 to L4 (summary_matchers.csv)
  5. gap closed     (config - strict) / (lenient - strict) per level (gap_closed.csv)
  6. errors         every gold pair the best matcher got wrong (error_analysis.csv, error_examples.md)
  7. ablation       guards, boxes, events, single / multi / hungarian (ablation.csv)
  8. audits and figures

Nothing here reads the official B2 runs when choosing a threshold, and aliases.yaml / the gold set are
never edited to improve a score.
"""
import csv
import json
import os
import statistics
import time

import yaml

from . import report, gold as G
from .configs import (SEMANTIC, MATCHER_ID, parse_config, main_configs, ablation_configs)
from .corpus import requirement_ids, iter_runs
from .answer_set import load as load_answer_set
from .labels import similarity, contains_all, THRESHOLD
from .mapping import Meaning
from .metrics import level1, level2, level3, level4

SWEEP = [round(0.30 + 0.05 * i, 2) for i in range(14)]          # 0.30 ... 0.95
ALPHAS = [0.5, 0.6, 0.7, 0.8, 0.9]
PURE = ["bert-mean", "sbert-mini", "sbert-mpnet", "cross"]
LEVELS = [("L1", "L1_f1"), ("L2", "L2_f1"), ("L3", "L3_f1"), ("TC", "test_cases_covered"), ("L4", "L4_met")]
log = print


# ----------------------------------------------------------------------------- matchers
class Factory:
    """Builds matcher objects from config names, using the frozen thresholds."""

    def __init__(self, thresholds=None):
        self.thresholds = thresholds or {}
        self._base = {}

    def base(self, name):
        """The un-guarded-switch matcher object of a matcher name (cached, so memo tables are shared)."""
        from . import semantic as S
        if name in self._base:
            return self._base[name]
        if name in ("bert-mean", "sbert-mini", "sbert-mpnet"):
            m = S.EmbeddingMatcher(name, name)
        elif name == "cross":
            m = S.CrossMatcher("cross")
        elif name == "hybrid":
            m = S.HybridMatcher(self.base(self.thresholds.get("hybrid", {}).get("base", "sbert-mpnet")), "hybrid")
        elif name == "context":
            m = S.ContextMatcher(self.base("sbert-mpnet"), self.thresholds.get("context", {}).get("alpha", 0.7), "context")
        else:
            raise ValueError(name)
        self._base[name] = m
        return m

    def for_config(self, cfg):
        """(matcher, threshold) for a Config."""
        if not cfg.is_semantic:
            return None, None
        m = self.base(cfg.base)
        if not cfg.guards:
            m = m.with_guards(False)
        return m, self.thresholds.get(cfg.base, {}).get("threshold", 0.5)


# ----------------------------------------------------------------------------- pair-level evaluation
def _lexical_event(w, label):
    return similarity(w, label) >= THRESHOLD or contains_all(w, label)


class PairEvaluator:
    """Predicts the gold pairs with a matcher and counts hits. All predictions go through Meaning,
    the same code path the level scores use."""

    def __init__(self, refs, runs, gold_rows):
        self.refs = refs
        self.runs = {r.key + "|" + r.requirement: r for r in runs}
        self.rows = gold_rows
        self.by_run = {}
        for i, r in enumerate(gold_rows):
            self.by_run.setdefault((r["requirement"], r["source"] + "/" + r["run"]), []).append(i)

    def predict(self, matcher, threshold, multi="single", events=True, indexes=None, alpha=None):
        """{row index: 0/1} for every gold row (or only `indexes` runs)."""
        pred = {}
        for (req, key), idxs in self.by_run.items():
            run = self.runs[key + "|" + req]
            ref, _spec = self.refs[req]
            if matcher is None:
                m = Meaning(ref, run.tg, "strict", (), req, key)
            else:
                m = Meaning(ref, run.tg, "pair-eval", (), req, key, matcher=matcher, use_boxes=True,
                            use_aliases=False, multi=multi, threshold=threshold, events=events)
            seen = {}
            for i in idxs:
                r = self.rows[i]
                if r["ref_kind"] == "node":
                    k = (r["element_kind"], r["gen_id"] or r["gen_label"])
                    if k not in seen:
                        if r["element_kind"] == "node":
                            seen[k] = m.of_node(r["gen_id"])[0]
                        elif r["element_kind"] == "box":
                            seen[k] = m.of_box(r["gen_id"])[0]
                        else:
                            seen[k] = m.of_label(r["gen_label"])[0]
                    pred[i] = int(r["ref_id"] in seen[k])
                else:
                    w, lab = r["ref_label"], r["gen_label"]
                    pred[i] = int(_lexical_event(w, lab) or m.event_match(w, lab))
        return pred

    @staticmethod
    def counts(rows, pred, idxs, kind="node"):
        tp = fp = fn = 0
        for i in idxs:
            r = rows[i]
            if r["ref_kind"] != kind:
                continue
            g, p = r["gold"], pred[i]
            tp += g and p
            fp += (not g) and p
            fn += g and (not p)
        return tp, fp, fn


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def _split_idx(rows, split):
    if split == "pilot":
        return [i for i, r in enumerate(rows) if r["source"] == "pilot"]
    if split == "official":
        return [i for i, r in enumerate(rows) if r["source"] == "official"]
    return list(range(len(rows)))


# ----------------------------------------------------------------------------- thresholds (pilot only)
def choose_thresholds(ev, factory, out_dir, log=log):
    """Sweep + leave-one-requirement-out on the pilot runs. Returns the thresholds dict."""
    rows = ev.rows
    pilot = _split_idx(rows, "pilot")
    pilot_reqs = sorted({rows[i]["requirement"] for i in pilot}, key=lambda x: int(x[1:]))
    sweep_rows, thresholds = [], {}

    def sweep(name, alphas=(None,)):
        best = None
        for a in alphas:
            if a is not None:
                factory.thresholds.setdefault("context", {})["alpha"] = a
                factory._base.pop("context", None)
            m = factory.base(name)
            per_req = {}                                   # (t) -> {req: (tp, fp, fn)}
            for t in SWEEP:
                pred = ev.predict(m, t, "single", True, None)
                per_req[t] = {}
                for req in pilot_reqs:
                    idx = [i for i in pilot if rows[i]["requirement"] == req]
                    per_req[t][req] = ev.counts(rows, pred, idx)
                tp, fp, fn = (sum(per_req[t][q][k] for q in pilot_reqs) for k in range(3))
                p, r, f = prf(tp, fp, fn)
                sweep_rows.append(dict(matcher=name, alpha="" if a is None else a, threshold=t, tp=tp, fp=fp, fn=fn,
                                       precision=round(p, 4), recall=round(r, 4), f1=round(f, 4)))
            totals = {t: tuple(sum(per_req[t][q][k] for q in pilot_reqs) for k in range(3)) for t in SWEEP}
            f1s = {t: prf(*totals[t])[2] for t in SWEEP}
            tbest = max(SWEEP, key=lambda t: (round(f1s[t], 12), -t))     # highest F1, lowest threshold on a tie
            cand = dict(alpha=a, per_req=per_req, f1s=f1s, t=tbest, f1=f1s[tbest])
            if best is None or cand["f1"] > best["f1"] + 1e-12:
                best = cand
        # leave-one-requirement-out with the winning alpha
        loro = []
        for held in pilot_reqs:
            tot = {t: tuple(sum(best["per_req"][t][q][k] for q in pilot_reqs if q != held) for k in range(3)) for t in SWEEP}
            tsel = max(SWEEP, key=lambda t: (round(prf(*tot[t])[2], 12), -t))
            hp, hr, hf = prf(*best["per_req"][tsel][held])
            loro.append(dict(matcher=name, heldout=held, threshold=tsel, precision=round(hp, 4),
                             recall=round(hr, 4), f1=round(hf, 4),
                             n_gold_positive=sum(best["per_req"][tsel][held][k] for k in (0, 2))))
        fl = [x["f1"] for x in loro]
        th = dict(threshold=best["t"], pilot_f1=round(best["f1"], 4), loro_mean_f1=round(statistics.mean(fl), 4),
                  loro_sd_f1=round(statistics.pstdev(fl), 4), loro_min_f1=min(fl), loro_max_f1=max(fl),
                  loro_thresholds=[x["threshold"] for x in loro])
        if best["alpha"] is not None:
            th["alpha"] = best["alpha"]
        thresholds[name] = th
        factory.thresholds[name] = th
        factory._base.pop(name, None) if name in ("hybrid", "context") else None
        return loro

    all_loro = []
    for name in PURE:
        log(f"  threshold sweep: {name}")
        all_loro += sweep(name)
    base = max(PURE, key=lambda n: (thresholds[n]["loro_mean_f1"], thresholds[n]["pilot_f1"]))
    factory.thresholds["hybrid"] = {"base": base}
    factory._base.pop("hybrid", None)
    log(f"  threshold sweep: hybrid (semantic part = {base})")
    all_loro += sweep("hybrid")
    thresholds["hybrid"]["base"] = base
    factory.thresholds["hybrid"] = thresholds["hybrid"]
    log("  threshold sweep: context (alpha and threshold)")
    all_loro += sweep("context", ALPHAS)
    factory.thresholds["context"] = thresholds["context"]
    factory._base.pop("context", None)
    _write_csv(os.path.join(out_dir, "threshold_sweep.csv"), sweep_rows)
    _write_csv(os.path.join(out_dir, "loro.csv"), all_loro)
    return thresholds


def _write_csv(path, rows, cols=None):
    cols = cols or (list(rows[0].keys()) if rows else [])
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow(r)


# ----------------------------------------------------------------------------- scoring a config on all runs
def score_config(cfg, factory, refs, runs, aliases, judgements):
    """Rows (report.row_for) of one config on every run, plus the raw level results per run."""
    matcher, thr = factory.for_config(cfg)
    rows, raw = [], {}
    for run in runs:
        ref, spec = refs[run.requirement]
        m = Meaning(ref, run.tg, cfg.name, aliases, run.requirement, run.key, matcher=matcher,
                    use_boxes=cfg.use_boxes, use_aliases=cfg.use_aliases, multi=cfg.multi,
                    threshold=thr, events=cfg.events)
        res = (level1(ref, run.tg, m), level2(ref, run.tg, m), level3(spec, run.paths, m),
               level4(ref, spec, run.tg, m, judgements, run.key))
        row = report.row_for(run.requirement, run.source, run.run, cfg.name, *res)
        row = {"config": cfg.name, "matcher": MATCHER_ID.get(cfg.matcher, cfg.matcher), **row}
        rows.append(row)
        raw[(run.requirement, run.key)] = res
    return rows, raw


U3_COLUMNS = ["config", "matcher"] + report.COLUMNS


def aggregate(rows, source):
    """Headline numbers of a config over the runs of one source (pilot or official)."""
    rs = [r for r in rows if r["source"] == source]
    if not rs:
        return {}
    def mean(k):
        v = [r[k] for r in rs if r[k] is not None]
        return sum(v) / len(v) if v else None
    return dict(n_runs=len(rs), L1_f1=mean("L1_f1"), L2_f1=mean("L2_f1"), L3_f1=mean("L3_f1"),
                test_cases_covered=sum(r["test_cases_covered"] for r in rs),
                test_cases_total=sum(r["test_cases_total"] for r in rs),
                L4_met=sum(r["L4_met"] for r in rs), L4_total=sum(r["L4_total"] for r in rs))


def gap_closed(all_rows, configs):
    """gap closed = (config - strict) / (lenient - strict) per level and requirement group."""
    def values(cfg, group):
        rs = [r for r in all_rows[cfg] if (r["source"] == "pilot" and (group == "pilot-all" or r["requirement"] == group))
              or (r["source"] == "official" and group == "official-B2")]
        if not rs:
            return None
        out = {}
        for lvl, key in LEVELS:
            vals = [r[key] for r in rs if r[key] is not None]
            out[lvl] = (sum(vals) if lvl in ("TC", "L4") else (sum(vals) / len(vals) if vals else None))
        return out
    groups = ["pilot-all"] + sorted({r["requirement"] for r in all_rows["strict"] if r["source"] == "pilot"},
                                    key=lambda x: int(x[1:])) + ["official-B2"]
    out = []
    for group in groups:
        s, l = values("strict", group), values("lenient", group)
        for cfg in configs:
            c = values(cfg, group)
            for lvl, _ in LEVELS:
                sv, lv, cv = s[lvl], l[lvl], c[lvl]
                gc = "n/a" if (lv is None or sv is None or abs(lv - sv) < 1e-12) else round((cv - sv) / (lv - sv), 4)
                out.append(dict(group=group, config=cfg, level=lvl, strict=_r(sv), lenient=_r(lv), value=_r(cv),
                                gap_closed=gc))
    return out


def _r(x):
    return "" if x is None else round(x, 4)


# ----------------------------------------------------------------------------- pair_eval.csv
def pair_eval_rows(ev, factory, thresholds):
    out = []
    rows = ev.rows
    types = ["synonym", "multi_node", "event_word", "context"]
    plans = [("strict", None, None, "single")]
    for name in SEMANTIC:
        for multi in ("single", "multi", "hungarian"):
            plans.append((name, factory.base(name), thresholds[name]["threshold"], multi))
    for name, matcher, thr, multi in plans:
        pred = ev.predict(matcher, thr, multi, True)
        for split in ("pilot", "official", "all"):
            idx = _split_idx(rows, split)
            tp, fp, fn = ev.counts(rows, pred, idx)
            p, r, f = prf(tp, fp, fn)
            etp, efp, efn = ev.counts(rows, pred, idx, "event")
            ep, er, ef = prf(etp, efp, efn)
            rec = dict(matcher=name, matcher_id=MATCHER_ID[name], multi=multi, split=split,
                       threshold="" if thr is None else thr,
                       alpha=thresholds.get(name, {}).get("alpha", ""),
                       tp=tp, fp=fp, fn=fn, precision=round(p, 4), recall=round(r, 4), f1=round(f, 4))
            lex = [i for i in idx if rows[i]["gold"] and rows[i]["gold_origin"] == "lexical" and rows[i]["ref_kind"] == "node"]
            rec["lexical_recall"] = _frac(sum(pred[i] for i in lex), len(lex))
            apos = [i for i in idx if rows[i]["gold"] and rows[i]["gold_origin"] == "alias"]
            rec["alias_n"] = len(apos)
            rec["alias_recall"] = _frac(sum(pred[i] for i in apos), len(apos))
            for t in types:
                ti = [i for i in apos if rows[i]["alias_type"] == t]
                rec[f"{t}_n"] = len(ti)
                rec[f"{t}_recall"] = _frac(sum(pred[i] for i in ti), len(ti))
            ov = [i for i in idx if rows[i]["gold_origin"] == "override" and rows[i]["ref_kind"] == "node"]
            rec["override_pairs"] = len(ov)
            rec["override_false_matches"] = sum(pred[i] for i in ov)
            rec.update(event_tp=etp, event_fp=efp, event_fn=efn, event_precision=round(ep, 4),
                       event_recall=round(er, 4), event_f1=round(ef, 4))
            out.append(rec)
    return out


def _frac(a, b):
    return "" if not b else round(a / b, 4)


# ----------------------------------------------------------------------------- error analysis
def error_rows(ev, matcher, thr, name):
    rows = ev.rows
    pred = ev.predict(matcher, thr, "single", True)
    out = []
    for i, r in enumerate(rows):
        g, p = r["gold"], pred[i]
        if g == p:
            continue
        if r["ref_kind"] == "node":
            sc = matcher.score(r["ref_label"], r["gen_label"]) if matcher is not None else ""
        else:
            sc = matcher.score(r["ref_label"], r["gen_label"]) if matcher is not None else ""
        if g and not p:
            kind = "FN"
            ftype = r["alias_type"] if r["gold_origin"] == "alias" else "lexical-miss"
        else:
            kind = "FP"
            if r["gold_origin"] == "override":
                ftype = "override-matched"
            elif r["gold_origin"] == "alias":
                ftype = "alias-contradicted"
            else:
                ftype = "spurious"
        out.append(dict(matcher=name, error=kind, failure_type=ftype, requirement=r["requirement"],
                        source=r["source"], run=r["run"], element_kind=r["element_kind"], gen_label=r["gen_label"],
                        ref_id=r["ref_id"], ref_label=r["ref_label"], ref_kind=r["ref_kind"], score=_r(sc),
                        gold_origin=r["gold_origin"], alias_type=r["alias_type"]))
    return out


def write_error_examples(errs, path, name, thr, per_type=3):
    by = {}
    for e in errs:
        by.setdefault((e["failure_type"], e["error"]), []).append(e)
    L = [f"# Error examples for {name} (threshold {thr})\n",
         "Picked automatically: for each failure type the pairs with the highest score, the median score and the "
         "lowest score (distinct label pairs only).\n"]
    for (ftype, kind), items in sorted(by.items()):
        seen, uniq = set(), []
        for e in sorted(items, key=lambda e: (-(e["score"] if e["score"] != "" else 0), e["gen_label"], e["ref_id"])):
            k = (e["gen_label"], e["ref_label"])
            if k not in seen:
                seen.add(k)
                uniq.append(e)
        pick = [uniq[0]] if len(uniq) == 1 else ([uniq[0], uniq[-1]] if len(uniq) == 2 or per_type == 2
                                                  else [uniq[0], uniq[len(uniq) // 2], uniq[-1]])
        L.append(f"## {ftype} ({kind}), {len(items)} pairs\n")
        for e in pick:
            L.append(f"* {e['requirement']} {e['source']}/{e['run']} ({e['element_kind']}): generated "
                     f"\"{e['gen_label']}\" vs answer-set {e['ref_id']} \"{e['ref_label']}\", score {e['score']}")
        L.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    return by


# ----------------------------------------------------------------------------- main entry
def run(args, requested, aliases, judgements):
    t0 = time.time()
    out_dir = os.path.join(args.out, "update3")
    os.makedirs(os.path.join(out_dir, "audit"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "figures"), exist_ok=True)
    try:
        from . import semantic as S
    except ImportError as e:                                    # pragma: no cover
        raise SystemExit(f"Update 3 needs requirements-semantic.txt ({e})")

    rids = requirement_ids(args.data)
    refs = {rid: load_answer_set(os.path.join(args.data, "answer_set"), rid) for rid in rids}
    runs = [r for rid in rids for r in iter_runs(args.data, rid)]
    log(f"Update 3: {len(runs)} runs, {len(rids)} requirements")

    # 1. gold set
    gold_rows = G.build_gold(args.data, aliases, refs, runs)
    G.write_gold(gold_rows, os.path.join(args.data, "gold", "gold_pairs.csv"))
    log(f"  gold set: {len(gold_rows)} pairs")
    ev = PairEvaluator(refs, runs, gold_rows)

    # warm the caches with every pair that can be asked for (batches, one model at a time)
    factory = Factory()
    from .semantic import flush_caches
    triples_by = _gold_triples(refs, runs, gold_rows)
    for name in PURE:
        factory.base(name).prepare(triples_by["plain"])
    factory.base("context").prepare(triples_by["ctx"])
    flush_caches()

    # 2. thresholds, chosen on the pilot runs only
    if args.threshold_file and os.path.exists(args.threshold_file):
        thresholds = json.load(open(args.threshold_file, encoding="utf-8"))
        factory.thresholds = thresholds
        log(f"  thresholds read from {args.threshold_file}")
    else:
        thresholds = choose_thresholds(ev, factory, out_dir)
    factory.thresholds = thresholds
    factory._base.clear()
    json.dump(thresholds, open(os.path.join(out_dir, "thresholds.json"), "w", encoding="utf-8"), indent=2, sort_keys=True)

    # 3. pair-level evaluation
    pe = pair_eval_rows(ev, factory, thresholds)
    _write_csv(os.path.join(out_dir, "pair_eval.csv"), pe)

    # 4. level scores of every config
    want = main_configs() if "all" in requested else [c for c in requested if c not in ("all",)]
    for c in ("strict", "lenient"):
        if c not in want:
            want = [c] + want
    all_rows, raws = {}, {}
    for name in want:
        all_rows[name], raws[name] = score_config(parse_config(name), factory, refs, runs, aliases, judgements)
    sem_names = [n for n in want if parse_config(n).is_semantic]

    # best matcher: highest leave-one-requirement-out mean pair F1 (held-out, pilot only)
    # hybrid is left out of this ranking: its best threshold sits at the edge of the grid (0.95), where the
    # semantic part never fires and it reduces to the word rule. It is still reported in every table.
    best = max(PURE + ["context"], key=lambda n: (thresholds[n]["loro_mean_f1"], thresholds[n]["pilot_f1"]))
    best_pure = max(PURE, key=lambda n: (thresholds[n]["loro_mean_f1"], thresholds[n]["pilot_f1"]))
    extra = [c for c in ablation_configs(best) if c not in all_rows]
    for name in extra:
        all_rows[name], raws[name] = score_config(parse_config(name), factory, refs, runs, aliases, judgements)
    for name in (best_pure, best_pure + "+boxes"):
        if name not in all_rows:
            all_rows[name], raws[name] = score_config(parse_config(name), factory, refs, runs, aliases, judgements)

    flat = [r for name in all_rows for r in all_rows[name]]
    _write_csv(os.path.join(out_dir, "summary_matchers.csv"), flat, U3_COLUMNS)

    # 5. gap closed
    gc_configs = [n for n in all_rows if n not in ("strict", "lenient")]
    gc = gap_closed(all_rows, gc_configs)
    _write_csv(os.path.join(out_dir, "gap_closed.csv"), gc)

    # 6. errors of the best matcher
    bmatcher, bthr = factory.for_config(parse_config(best))
    errs = error_rows(ev, bmatcher, bthr, best)
    _write_csv(os.path.join(out_dir, "error_analysis.csv"), errs,
               ["matcher", "error", "failure_type", "requirement", "source", "run", "element_kind", "gen_label", "ref_id",
                "ref_label", "ref_kind", "score", "gold_origin", "alias_type"])
    by = write_error_examples(errs, os.path.join(out_dir, "error_examples.md"), best, bthr)

    # 7. ablation
    abl = []
    for name in ablation_configs(best):
        cfg = parse_config(name)
        m, thr = factory.for_config(cfg)
        pred = ev.predict(m, thr, cfg.multi, cfg.events)
        for split in ("pilot", "official"):
            idx = _split_idx(ev.rows, split)
            tp, fp, fn = ev.counts(ev.rows, pred, idx)
            p, r, f = prf(tp, fp, fn)
            agg = aggregate(all_rows[name], split)
            abl.append(dict(config=name, split=split, boxes=int(cfg.use_boxes), guards=int(cfg.guards),
                            events=int(cfg.events), multi=cfg.multi, pair_precision=round(p, 4), pair_recall=round(r, 4),
                            pair_f1=round(f, 4), **{k: _r(v) if isinstance(v, float) else v for k, v in agg.items()}))
    _write_csv(os.path.join(out_dir, "ablation.csv"), abl)

    # 8. audits for the best semantic config (with and without boxes)
    from .answer_set import load
    primary = best + "+boxes"
    for run in runs:
        ref, spec = refs[run.requirement]
        res = {"strict": raws["strict"][(run.requirement, run.key)], "lenient": raws["lenient"][(run.requirement, run.key)],
               best: raws[best][(run.requirement, run.key)], primary: raws[primary][(run.requirement, run.key)]}
        report.write_audit(os.path.join(out_dir, "audit", f"{run.requirement}-{run.source}-{run.run}.md"),
                           f"{run.requirement}, {run.source} {run.run}: {primary} against strict and lenient",
                           ref, spec, run.tg, run.paths, res, primary=primary)

    meta = dict(best=best, best_pure=best_pure, primary=primary, models=S.MODELS, sweep=SWEEP, alphas=ALPHAS,
                n_gold_pairs=len(gold_rows), n_runs=len(runs), configs=list(all_rows),
                alias_types=G.alias_type_counts(aliases), context_aliases=G.CONTEXT_ALIASES,
                failure_counts={f"{k[0]}|{k[1]}": len(v) for k, v in by.items()},
                hybrid_base=thresholds["hybrid"]["base"])
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8"), indent=2, sort_keys=True, default=list)

    # figures
    from . import figures
    figures.make_all(out_dir, all_rows, gc, pe, thresholds, meta)
    flush_caches()
    log(f"Update 3 done in {time.time() - t0:.0f} s; best matcher {best}, best pure semantic matcher {best_pure}; "
        f"files in {out_dir}")


def _gold_triples(refs, runs, gold_rows):
    """(ref_label, gen_label, ctx) triples to precompute: plain ones, and the ones with context strings."""
    from .semantic import node_contexts
    ctx_ref = {rid: node_contexts(refs[rid][0]) for rid in refs}
    ctx_node, ctx_box = {}, {}
    for r in runs:
        ctx_node[r.key + "|" + r.requirement] = node_contexts(r.tg)
        ctx_box[r.key + "|" + r.requirement] = node_contexts(r.tg, boxes_only=True)
    plain, ctx = set(), set()
    for g in gold_rows:
        if g["ref_kind"] == "node":
            plain.add((g["ref_label"], g["gen_label"], None))
            ck = g["source"] + "/" + g["run"] + "|" + g["requirement"]
            gc = (ctx_node if g["element_kind"] == "node" else ctx_box).get(ck, {}).get(g["gen_id"]) \
                if g["element_kind"] in ("node", "box") else None
            rc = ctx_ref[g["requirement"]].get(g["ref_id"])
            ctx.add((g["ref_label"], g["gen_label"], (rc, gc) if gc and rc else None))
        else:
            plain.add((g["ref_label"], g["gen_label"], None))
            ctx.add((g["ref_label"], g["gen_label"], None))
    plain = sorted(plain, key=lambda t: (t[0], t[1]))
    ctx = [(a, b, ({"ref": c[0], "gen": c[1]} if c else None)) for a, b, c in sorted(ctx, key=lambda t: (t[0], t[1], str(t[2])))]
    return {"plain": plain, "ctx": ctx}
