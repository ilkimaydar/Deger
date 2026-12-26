"""The picture of the front page, from study/results/results.json, for the recipes with made-up sets study/results/tables/reader_unrounded.csv, and for the third log study/results/sky.json. Started by plot_deger_figures.py, which names the folder in FIGURE_FOLDER."""
import csv
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                              # noqa: E402
import numpy as np                                                           # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INK, SOFT, LINE, LOG, MADE, NONE = "#1c2327", "#56616a", "#cfd6da", "#257de0", "#f47230", "#0b7348"
plt.rcParams.update({"font.size": 9.5, "axes.edgecolor": LINE, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42, "font.sans-serif": ["Liberation Sans", "Arial", "Helvetica", "DejaVu Sans"]})


def main(folder):
    with open(os.path.join(HERE, "..", "study", "results", "results.json"), encoding="utf-8") as f:
        P = json.load(f)["prices"]
    with open(os.path.join(HERE, "..", "study", "results", "tables", "reader_unrounded.csv"), encoding="utf-8", newline="") as f:
        sets = next(r for r in csv.DictReader(f) if (r["count"], r["log"], r["what"]) == ("C1", "gbif, last year", "best recipe, groups at random, three draws"))
    with open(os.path.join(HERE, "..", "study", "results", "sky.json"), encoding="utf-8") as f:
        sky = json.load(f)["worth"]
    B, U = P["gbif, asked"]["ways"]["B"], P["recipes as users"]
    k, c = np.array(B["k"]), np.array(B["curve"])
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.2, 3.9), gridspec_kw={"width_ratios": [1.3, 1], "wspace": .72})
    a.fill_between(k, c[:, 1], c[:, 2], color=LOG, alpha=.14, lw=0)
    a.plot(k, c[:, 0], color=LOG, lw=2)
    dots = [(*(B["sources"][s][q][0] for q in ("worth", "cost")), *rest) for s, *rest in (("best recipe", MADE, "best recipe, the same four\nattributes in every query: {:.0f}", (14, 20)), ("best without queries", NONE, "best order without\nany query: {:.1f}", (18, 7)))]
    for x, y, col, word, at in dots + [(float(sets["worth"]), float(sets["cost"]), MADE, "best recipe with\nmade-up sets: {:.0f}", (16, 14))]:
        a.plot([x, x], [90, y], color=col, lw=1, ls=(0, (3, 2)))
        a.plot([x], [y], "o", color=col, ms=9, mec="white", mew=1.2, zorder=4)
        a.annotate(word.format(x), (x, y), xytext=at, textcoords="offset points", fontsize=9.5, va="center", color=INK)
    a.annotate("logged requests", (2.4, c[list(k).index(2), 0]), xytext=(6, 8), textcoords="offset points", ha="left", color=LOG, fontsize=9.5)
    a.set(xscale="log", xlim=(1, 2000), ylim=(90, 225), yticks=(100, 150, 200), xticks=(1, 10, 100, 1000), xlabel="logged requests after which the blocks were cut")
    a.set_xticklabels(["1", "10", "100", "1,000"])
    a.minorticks_off()
    a.set_title("GBIF: blocks that a later request reads, of 2,441", loc="left", fontsize=10.5, fontweight="bold")
    real = [("GBIF, 2026", B["sources"]["best recipe"]["worth"]), ("GBIF, made-up sets", [float(sets[q]) for q in ("worth", "worth_low", "worth_high")]), ("Stack Exchange", P["stack, asked"]["ways"]["B"]["sources"]["best recipe"]["worth"]), ("SkyServer, 2026", sky)]
    who = [(n, *v, MADE) for n, v in real] + [(f"{u} *", *[min(1000, v["best of the others"]["worth"][0])] * 3, "#9aa5ad") for u, v in U.items()]
    for y, (n, w, low, high, col) in enumerate(who):
        b.barh(y, w - 1, .62, left=1, color=col)
        if high > low:
            b.plot([max(1, low), min(1000, high)], [y, y], color=INK, lw=1.3)
        b.text(max(w, high) * 1.12, y, f"{w:,.0f}" if w < 1000 else "1,000 or more", va="center", fontsize=9)
        b.text(.85, y, n, ha="right", va="center", fontsize=9)
    b.set(xscale="log", xlim=(1, 1000), ylim=(len(who) - .5, -.6), yticks=[], xticks=(1, 10, 100, 1000), xlabel="worth in queries of these users\n(line: 95 percent interval; * made-up users)")
    b.set_xticklabels(["1", "10", "100", "1,000"])
    b.minorticks_off()
    b.spines["left"].set_visible(False)
    b.set_title("Worth of the best recipe, by users", loc="right", fontsize=10.5, fontweight="bold")
    for e in ("pdf", "png"):
        fig.savefig(os.path.join(folder, "worth." + e), dpi=200, bbox_inches="tight", pad_inches=.06, metadata={"CreationDate": None, "ModDate": None} if e == "pdf" else {"Software": None})
    plt.close(fig)


if __name__ == "__main__":
    main(os.environ.get("FIGURE_FOLDER", "."))
