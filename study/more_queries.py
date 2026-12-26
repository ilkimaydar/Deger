#!/usr/bin/env python3
"""Do more made-up queries help? Worth of the recipes with 100, 1,000 and 10,000 queries (first seed), read off the curve of the main run.
usage: more_queries.py design.json OUT LOG MAIN_DIR[,DIR] 100=DIR 10000=DIR        writes OUT/more_queries_LOG.csv"""
import csv, json, os, sys
import numpy as np
import evaluate as V
from worth import measure as M

design, out, log, main = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3], V.Rows(sys.argv[4].split(","))
asked = design["main log"][log]
z = main.study(asked, design["logs"][log][asked])
curve, n, table = z.curve(), z.n, [["log", "made-up queries", "recipe", "cost", "low", "high", "worth", "worth_low", "worth_high"]]
runs = {1000: main, **{int(a.split("=")[0]): V.Rows([a.split("=")[1]]) for a in sys.argv[5:]}}
for made in sorted(runs):
    R = runs[made]
    C = (R.S[f"{asked}|read"] @ z.W.T / (z.W @ n)).T
    cost = {}
    for i, r in enumerate(R.rows):
        if r["name"][0] == "recipe" and r["name"][3] == 0 and r["way"] == "B":
            cost.setdefault(r["name"][1], []).append(C[:, i])
    best = {k: np.min(v, 0) for k, v in cost.items()}
    best["best recipe"] = np.min(list(best.values()), 0)
    for k, c in best.items():
        w = z.worths(c)
        table.append([log, made, k, *V.r3(M.interval(c)), *V.r3(M.interval(w))])
    x = table[-1]
    print(log, made, "best recipe: cost", x[3], "worth", x[6:9])
csv.writer(open(os.path.join(out, f"more_queries_{log}.csv"), "w", newline="")).writerows(table)
