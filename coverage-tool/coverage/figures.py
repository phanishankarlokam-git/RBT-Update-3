"""
Update 3 figures (matplotlib, PDF). Plain style, readable in greyscale (different markers, line
styles and hatches), no titles inside the figures: the captions are written in the LaTeX files.

  sweep_f1.pdf              pair-level F1 against threshold, one line per matcher (pilot runs)
  gap_closed_levels.pdf     grouped bars: gap closed per level for the main configs (pilot totals)
  per_requirement_heatmap.pdf  test cases covered per requirement x config (pilot runs)
  alias_type_recall.pdf     recall on alias pairs by alias type for the main matchers
"""
import csv
import os

LABELS = {"strict": "strict", "strict+boxes": "strict + boxes", "strict+aliases": "strict + aliases",
          "lenient": "lenient", "bert-mean": "BERT mean", "sbert-mini": "SBERT MiniLM",
          "sbert-mpnet": "SBERT MPNet", "cross": "cross-encoder", "hybrid": "hybrid", "context": "context"}
MARKERS = ["o", "s", "^", "D", "v", "P"]
STYLES = ["-", "--", "-.", ":", "-", "--"]
GREYS = ["0.05", "0.25", "0.45", "0.6", "0.75", "0.88"]
HATCHES = ["", "//", "\\\\", "xx", "..", "++"]


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42, "figure.dpi": 150})
    return plt


def label(name):
    base, _, rest = name.partition("+")
    return LABELS.get(base, base) + (" + " + rest if rest and name not in LABELS else "") if name not in LABELS else LABELS[name]


def sweep_figure(out_dir):
    path = os.path.join(out_dir, "threshold_sweep.csv")
    if not os.path.exists(path):
        return
    plt = _plt()
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    fig, ax = plt.subplots(figsize=(5.2, 3.2))
    names = []
    for r in rows:
        if r["matcher"] not in names:
            names.append(r["matcher"])
    for k, name in enumerate(names):
        pts = [(float(r["threshold"]), float(r["f1"]), r["alpha"]) for r in rows if r["matcher"] == name]
        if name == "context":                       # one line: the alpha that wins at the best threshold
            best_alpha = max({p[2] for p in pts}, key=lambda a: max(p[1] for p in pts if p[2] == a))
            pts = [p for p in pts if p[2] == best_alpha]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], linestyle=STYLES[k % 6], marker=MARKERS[k % 6],
                color="black", markerfacecolor="white" if k % 2 else "black", markersize=4, linewidth=1.1,
                label=LABELS.get(name, name))
    ax.set_xlabel("threshold")
    ax.set_ylabel("pair-level F1 (30 pilot runs)")
    ax.set_ylim(0, 1)
    ax.legend(frameon=False, fontsize=8, ncol=2)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "figures", "sweep_f1.pdf"))
    plt.close(fig)


def gap_figure(out_dir, gc, configs):
    plt = _plt()
    levels = ["L1", "L2", "L3", "TC", "L4"]
    lvl_names = {"L1": "L1 nodes", "L2": "L2 arrows", "L3": "L3 tests", "TC": "test cases", "L4": "L4 sparkles"}
    fig, ax = plt.subplots(figsize=(6.4, 3.3))
    w = 0.8 / len(configs)
    for k, cfg in enumerate(configs):
        vals = []
        for lvl in levels:
            v = [r["gap_closed"] for r in gc if r["group"] == "pilot-all" and r["config"] == cfg and r["level"] == lvl]
            vals.append(v[0] if v and v[0] != "n/a" else 0.0)
        xs = [i + (k - (len(configs) - 1) / 2) * w for i in range(len(levels))]
        ax.bar(xs, vals, width=w, color=GREYS[k % 6], edgecolor="black", linewidth=0.6, hatch=HATCHES[k % 6],
               label=label(cfg))
    ax.axhline(0, color="black", linewidth=0.6)
    ax.axhline(1, color="black", linewidth=0.6, linestyle=":")
    ax.set_xticks(range(len(levels)))
    ax.set_xticklabels([lvl_names[l] for l in levels])
    ax.set_ylabel("share of the strict-to-lenient gap closed")
    ax.legend(frameon=False, fontsize=7.5, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.22))
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "figures", "gap_closed_levels.pdf"))
    plt.close(fig)


def heatmap_figure(out_dir, all_rows, configs):
    plt = _plt()
    import numpy as np
    reqs = sorted({r["requirement"] for r in all_rows["strict"] if r["source"] == "pilot"}, key=lambda x: int(x[1:]))
    M, T = np.zeros((len(reqs), len(configs))), []
    for j, cfg in enumerate(configs):
        for i, rq in enumerate(reqs):
            rs = [r for r in all_rows[cfg] if r["source"] == "pilot" and r["requirement"] == rq]
            cov, tot = sum(r["test_cases_covered"] for r in rs), sum(r["test_cases_total"] for r in rs)
            M[i, j] = cov / tot if tot else 0
            T.append((i, j, cov, tot))
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    im = ax.imshow(M, cmap="Greys", vmin=0, vmax=1, aspect="auto")
    for i, j, cov, tot in T:
        ax.text(j, i, f"{cov}/{tot}", ha="center", va="center", fontsize=7, color="white" if M[i, j] > 0.6 else "black")
    ax.set_xticks(range(len(configs)))
    ax.set_xticklabels([label(c).replace(" + ", "\n+ ") for c in configs], fontsize=7)
    ax.set_yticks(range(len(reqs)))
    ax.set_yticklabels(reqs)
    ax.set_ylabel("requirement (3 runs each)")
    for s in ax.spines.values():
        s.set_visible(False)
    fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02, label="share of test cases covered")
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "figures", "per_requirement_heatmap.pdf"))
    plt.close(fig)


def alias_recall_figure(out_dir, pe, matchers):
    plt = _plt()
    types = ["synonym", "multi_node", "event_word", "context"]
    names = {"synonym": "synonym", "multi_node": "multi-node", "event_word": "event word", "context": "context"}
    fig, ax = plt.subplots(figsize=(6.0, 3.2))
    w = 0.8 / len(matchers)
    for k, m in enumerate(matchers):
        row = [r for r in pe if r["matcher"] == m and r["multi"] == "single" and r["split"] == "all"][0]
        vals = [float(row[f"{t}_recall"]) if row[f"{t}_recall"] != "" else 0.0 for t in types]
        xs = [i + (k - (len(matchers) - 1) / 2) * w for i in range(len(types))]
        ax.bar(xs, vals, width=w, color=GREYS[k % 6], edgecolor="black", linewidth=0.6, hatch=HATCHES[k % 6],
               label=LABELS.get(m, m))
    ax.set_xticks(range(len(types)))
    ax.set_xticklabels([f"{names[t]}" for t in types])
    ax.set_ylabel("recall on alias pairs")
    ax.set_ylim(0, 1.05)
    ax.legend(frameon=False, fontsize=7.5, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.2))
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "figures", "alias_type_recall.pdf"))
    plt.close(fig)


def make_all(out_dir, all_rows, gc, pe, thresholds, meta):
    """Write the four figures. Configs shown are the ones that exist in all_rows."""
    os.makedirs(os.path.join(out_dir, "figures"), exist_ok=True)
    sweep_figure(out_dir)
    pick = [c for c in ["strict+boxes", "strict+aliases", "bert-mean+boxes", "sbert-mpnet+boxes", "cross+boxes",
                        "hybrid+boxes", "context+boxes"] if c in all_rows]
    gap_figure(out_dir, gc, pick)
    heat = [c for c in ["strict", "strict+boxes", "lenient", "bert-mean+boxes", "sbert-mini+boxes", "sbert-mpnet+boxes",
                        "cross+boxes", "hybrid+boxes", "context+boxes"] if c in all_rows]
    heatmap_figure(out_dir, all_rows, heat)
    alias_recall_figure(out_dir, pe, ["bert-mean", "sbert-mini", "sbert-mpnet", "cross", "hybrid", "context"])
