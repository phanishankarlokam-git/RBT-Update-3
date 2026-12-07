"""
Static checks of the Update 3 LaTeX projects (used when no TeX installation is available):

  * every \\input, \\includegraphics target exists
  * every \\cite key is in refs.bib, every \\ref has a \\label, no label is defined twice
  * every macro used from numbers.tex is defined there
  * no em dashes, none of the banned words
  * no digits in prose (outside tables, macros, math, labels and file names)
  * braces and begin/end environments are balanced

    python scripts/check_tex.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECTS = ["report", "slides", "slides_pitch"]
BANNED = ["delve", "leverage", "robust", "seamless"]
KNOWN = set(r"""
documentclass usepackage input title author date maketitle section subsection subsubsection paragraph begin end
item label ref cref cite citep citet bibliography bibliographystyle includegraphics caption centering small
toprule midrule bottomrule cmidrule addlinespace texttt textbf emph resizebox textwidth hline multicolumn
frame titlepage frametitle institute subtitle note pitchnote setlength newcommand expandafter csname endcsname
par slide subsection setbeamertemplate setbeameroption usetheme usecolortheme setlist captionsetup
rotatebox textbackslash alpha frac text mathrm quad ldots leftmargin hspace vspace endfirsthead endhead
textless textgreater hyperref url footnote href tableofcontents linewidth columnwidth newline textit parindent parskip
and lbrace rbrace left right cdot times pm leq geq approx rightarrow le ge in sim
""".split())


def read(p):
    return open(p, encoding="utf-8").read()


def strip_comments(t):
    return re.sub(r"(?<!\\)%.*", "", t)


def main():
    problems = []
    for proj in PROJECTS:
        base = os.path.join(ROOT, "overleaf", proj)
        nums = read(os.path.join(base, "generated", "numbers.tex"))
        defined = set(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}", nums))
        texfiles = [os.path.join(dp, f) for dp, _, fs in os.walk(base) for f in fs
                    if f.endswith(".tex") and "generated" not in os.path.relpath(dp, base).split(os.sep)[:1]]
        bib = os.path.join(base, "refs.bib")
        keys = set(re.findall(r"@\w+\{([^,]+),", read(bib))) if os.path.exists(bib) else set()
        labels, refs = [], []
        for tf in texfiles:
            raw = read(tf)
            t = strip_comments(raw)
            rel = os.path.relpath(tf, base)
            local_defs = set(re.findall(r"\\newcommand\{?\\([A-Za-z]+)\}?", t))
            for m in re.findall(r"\\input\{([^}]+)\}", t):
                if not os.path.exists(os.path.join(base, m if m.endswith(".tex") else m + ".tex")):
                    problems.append(f"{proj}/{rel}: \\input target missing: {m}")
            for m in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", t):
                if not os.path.exists(os.path.join(base, m)):
                    problems.append(f"{proj}/{rel}: \\includegraphics target missing: {m}")
            for grp in re.findall(r"\\cite[pt]?\{([^}]+)\}", t):
                for k in grp.split(","):
                    if k.strip() not in keys:
                        problems.append(f"{proj}/{rel}: citation key not in refs.bib: {k.strip()}")
            labels += re.findall(r"\\label\{([^}]+)\}", t)
            refs += [(rel, r) for r in re.findall(r"\\(?:ref|eqref)\{([^}]+)\}", t)]
            for name in set(re.findall(r"\\([A-Za-z]+)", t)):
                if name in defined or name in local_defs or name in KNOWN:
                    continue
                if name[0].isupper() or name in ("pitch", "texttt"):
                    pass
                if name not in KNOWN and name not in defined and name not in local_defs:
                    problems.append(f"{proj}/{rel}: possibly undefined macro \\{name}")
            if "\u2014" in raw or "---" in t:
                problems.append(f"{proj}/{rel}: em dash")
            for w in BANNED:
                if re.search(w, raw, re.I):
                    problems.append(f"{proj}/{rel}: banned word {w}")
            if t.count("{") != t.count("}") + t.count(r"\{") - t.count(r"\}") + 0 and False:
                pass
            opens = len(re.findall(r"(?<!\\)\{", t))
            closes = len(re.findall(r"(?<!\\)\}", t))
            if opens != closes:
                problems.append(f"{proj}/{rel}: unbalanced braces ({opens} open, {closes} close)")
            b, e = re.findall(r"\\begin\{(\w+\*?)\}", t), re.findall(r"\\end\{(\w+\*?)\}", t)
            if sorted(b) != sorted(e):
                problems.append(f"{proj}/{rel}: begin/end mismatch")
            # digits in prose
            body = re.sub(r"\\begin\{(?:tabular|longtable|verbatim)\}.*?\\end\{(?:tabular|longtable|verbatim)\}", " ", t, flags=re.S)
            body = re.sub(r"\$[^$]*\$", " ", body)
            body = re.sub(r"\\(?:newcommand|expandafter|usepackage|documentclass|usetheme|usecolortheme|setlength|"
                          r"setbeameroption|setbeamertemplate|setlist|captionsetup|geometry|includegraphics|input|"
                          r"label|ref|cite[pt]?|bibliography|bibliographystyle|hspace|vspace)\b(\[[^\]]*\])?(\{[^}]*\})*", " ", body)
            body = re.sub(r"\\texttt\{[^}]*\}|\\[A-Za-z]+", " ", body)
            body = re.sub(r"\b(?:RQ|L|M|B|F|Update|Table|Figure|Slide|Section)\s?~?\d+[a-z]?\b", " ", body)
            body = re.sub(r"\b0\.\d+\b", " ", body)                      # design constants (0.05, 0.5, ...)
            body = "\n".join(l for l in body.splitlines()
                             if "slide{" not in l and "pitch@" not in l and "frame}{" not in l
                             and not re.match(r"\s*\{\d+\}\{", l))      # \slide{N}{title}{key}: slide numbers
            body = re.sub(r"\\?\[[^\]]*\]", " ", body)
            for ln, line in enumerate(body.splitlines(), 1):
                m = re.search(r"\d", line)
                if m and not line.strip().startswith(("\\", "%")):
                    problems.append(f"{proj}/{rel}: digit in prose: '{line.strip()[:70]}'")
        for rel, r in refs:
            if r not in labels:
                problems.append(f"{proj}/{rel}: \\ref to undefined label {r}")
        for l in set(labels):
            if labels.count(l) > 1:
                problems.append(f"{proj}: label defined twice: {l}")
        # generated tables: only ASCII or characters LaTeX's utf8 handles
        for dp, _, fs in os.walk(os.path.join(base, "generated")):
            for f in fs:
                if f.endswith(".tex"):
                    s = read(os.path.join(dp, f))
                    odd = sorted({c for c in s if ord(c) > 127 and c not in "\u201c\u201d\u2018\u2019"})
                    if odd:
                        problems.append(f"{proj}/generated/{f}: unusual characters {odd}")
    for p in problems:
        print(p)
    print(f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
