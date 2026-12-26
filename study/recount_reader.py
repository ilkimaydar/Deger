#!/usr/bin/env python3
"""Main worths of the added counts once more, by other code than evaluate_reader.py: plain loops, the falling curve from scipy, the worth from a fine grid, other random numbers.
usage: recount_reader.py reader.csv gbif=MAIN,BEFORE stack=MAIN [recipes=DIR] [coarse=DIR] [stackrecipes=DIR]"""
import csv, json, sys
import numpy as np
from scipy.optimize import isotonic_regression

T = {(r["count"], r["log"], r["what"]): r for r in csv.DictReader(open(sys.argv[1]))}
A, bad, N = dict(a.split("=") for a in sys.argv[2:]), 0, 600


def load(dirs, log, months=None):
    """{name: {draw: costs per period}}, queries per period"""
    out, n = {}, None
    for d in dirs.split(","):
        J, Z = json.load(open(d + "/rows.json")), np.load(d + "/sums.npz")
        n = np.array(J["periods"][log], float)
        S = Z[log + "|read"].astype(float)
        for i, r in enumerate(J["rows"]):
            if r["way"] in ("B", "none") and not np.isnan(S[i]).any():
                a, b, c, e = r["name"]
                out.setdefault((a, b, json.dumps(c)), {}).setdefault(int(e), S[i] if months is None else S[i][months])
    return {k: np.array([v[e] for e in sorted(v)]) for k, v in out.items()}, n if months is None else n[months]


def worth(ks, cost, c):
    grid = np.exp(np.linspace(0, np.log(ks[-1]), 100001))
    y = np.interp(np.log(grid), np.log(ks), isotonic_regression(cost, increasing=False).x)
    return 0.5 if c >= y[0] else float(grid[np.argmax(y <= c)]) if y[-1] <= c else 2.0 * ks[-1]


def again(key, curve, pool, sources, choose=None):
    """best source (smallest mean cost), or the one that is best for the queries of `choose`, priced on the curve"""
    global bad
    (X, n), (Y, _), g, values = curve, sources, np.random.default_rng(5), []
    fresh = {json.loads(k[2]): v for k, v in X.items() if k[0] == "fresh" and k[1] == pool}
    ks, names = sorted(fresh), list(Y)
    for t in range(N + 1):
        w = np.arange(len(n)) if t == 0 else g.integers(0, len(n), len(n))
        mean = lambda v, i: v[i][:, w].sum() / n[w].sum() / len(i)
        pick = lambda v: np.arange(len(v)) if t == 0 else g.integers(0, len(v), len(v))
        i = {k: pick(Y[k]) for k in names}
        if choose:
            Q, m = choose
            u = np.arange(len(m)) if t == 0 else g.integers(0, len(m), len(m))
            k = min(names, key=lambda k: Q[k][i[k]][:, u].sum() / len(i[k]))
        else:
            k = min(names, key=lambda k: mean(Y[k], i[k]))
        values.append(worth(ks, [mean(fresh[q], pick(fresh[q])) for q in ks], mean(Y[k], i[k])))
    s = [float(T[key][c]) for c in ("worth", "worth_low", "worth_high")]
    ok = abs(values[0] - s[0]) <= 3e-3 * max(1, s[0])
    bad += not ok
    lo, hi = np.percentile(values[1:], [2.5, 97.5])
    print(f"{'same ' if ok else 'OTHER'} {' | '.join(key):100s} here {values[0]:7.2f} [{lo:.1f}, {hi:.1f}]   stored {s[0]:7.2f} [{s[1]:.1f}, {s[2]:.1f}]", flush=True)


only = lambda XY, f: ({k: v for k, v in XY[0].items() if f(k)}, XY[1])
nine, one = (lambda k: k[0] == "recipe" and ";" not in k[1]), (lambda k: k[0] == "recipe" and k[1].endswith("; 1 to 4 attributes"))
order = lambda k: k[0] == "order"
year = {"asked": load(A["gbif"], "asked"), "asked before": load(A["gbif"], "asked before")}
for name, a, p, b in (("gbif, last year", "asked", "logged", "asked before"), ("gbif, a year earlier", "asked before", "logged before", "asked")):
    for f, what in ((nine, "recipe"), (order, "general order")):
        again(("C2", name, what + ", chosen on the other year"), year[a], p, only(year[a], f), only(year[b], f))
for y, o in (("2020", "2019"), ("2019", "2020")):
    H = {"2019": slice(0, 12), "2020": slice(12, 24)}
    X, Q = load(A["stack"], "asked", H[y]), load(A["stack"], "asked", H[o])
    again(("C2", f"stack, {y}", f"recipe, chosen on {o}"), X, "logged", only(X, nine), only(Q, nine))
if "recipes" in A:
    for name, a, p in (("gbif, last year", "asked", "logged"), ("gbif, a year earlier", "asked before", "logged before")):
        X = load(A["recipes"], a)
        again(("C3", name, "best of nine recipes, ten draws"), year[a], p, only(X, nine))
        again(("C1", name, "best recipe, sets of 1 to 4 attributes, ten draws"), year[a], p, only(X, one))
if "coarse" in A:
    X = load(A["coarse"], "asked")
    again(("C4", "gbif, 100 blocks", "best of nine recipes, three draws"), X, "logged", only(X, nine))
    again(("C4", "gbif, 100 blocks", "best of 60 general orders"), X, "logged", only(X, order))
if "stackrecipes" in A:
    again(("C1", "stack", "best recipe, sets of 1 to 4 attributes, ten draws"), load(A["stack"], "asked"), "logged", only(load(A["stackrecipes"], "asked"), one))
print("all observed values agree" if not bad else f"{bad} observed values differ")
sys.exit(bool(bad))
