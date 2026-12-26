#!/usr/bin/env python3
"""Main worths of the third log once more, by other code than evaluate_sky.py: plain loops, the falling curve from scipy, the worth from a fine grid, other random numbers.
usage: recount_sky.py design.json sky.csv RUN"""
import csv, json, sys
import numpy as np
from scipy.optimize import isotonic_regression

DESIGN, T, RUN, N, bad = json.load(open(sys.argv[1])), list(csv.DictReader(open(sys.argv[2]))), sys.argv[3], 400, 0
J, Z = json.load(open(RUN + "/rows.json")), np.load(RUN + "/sums.npz")
WANT = {"best recipe": lambda k: k[0] == "recipe" and ";" not in k[1], "best recipe, 1 to 4 attributes at random": lambda k: k[0] == "recipe" and k[1].endswith("; 1 to 4 attributes"),
        "best general order": lambda k: k[0] == "order", "attribute sets of the sample queries": lambda k: k[0] == "templates"}


def worth(ks, cost, c):
    grid = np.exp(np.linspace(0, np.log(ks[-1]), 100001))
    y = np.interp(np.log(grid), np.log(ks), isotonic_regression(cost, increasing=False).x)
    return 0.5 if c >= y[0] else float(grid[np.argmax(y <= c)]) if y[-1] <= c else 2.0 * ks[-1]


for asked, pool in DESIGN["lines"].items():
    n, S, L = np.array(J["periods"][asked], float), Z[asked + "|read"].astype(float), {}
    for i, r in enumerate(J["rows"]):
        if r["way"] in ("B", "none") and not np.isnan(S[i]).any():
            a, b, c, e = r["name"]
            L.setdefault((a, b, json.dumps(c)), {}).setdefault(int(e), S[i])
    L = {k: np.array([v[e] for e in sorted(v)]) for k, v in L.items()}
    fresh = {json.loads(k[2]): v for k, v in L.items() if k[0] == "fresh" and k[1] == pool}
    ks = sorted(fresh)
    for what, f in WANT.items():
        g, values, names = np.random.default_rng(5), [], [k for k in L if f(k)]
        for t in range(N + 1):
            w = np.arange(len(n)) if t == 0 else g.integers(0, len(n), len(n))
            pick = lambda v: v if t == 0 else v[g.integers(0, len(v), len(v))]
            mean = lambda v: pick(v)[:, w].sum() / n[w].sum() / len(v)
            values.append(worth(ks, [mean(fresh[k]) for k in ks], min(mean(L[k]) for k in names)))
        s = next([float(r[c]) for c in ("worth", "worth_low", "worth_high")] for r in T if (r["later queries"], r["unit"], r["source"]) == (asked, "read", what))
        ok = abs(values[0] - s[0]) <= 3e-3 * max(1, s[0])
        bad += not ok
        lo, hi = np.percentile(values[1:], [2.5, 97.5])
        print(f"{'same ' if ok else 'OTHER'} {asked:10s} {what:42s} here {values[0]:7.2f} [{lo:.1f}, {hi:.1f}]   stored {s[0]:7.2f} [{s[1]:.1f}, {s[2]:.1f}]", flush=True)
print("different:", bad)
sys.exit(bad > 0)
