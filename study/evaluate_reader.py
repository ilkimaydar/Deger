#!/usr/bin/env python3
"""The counts that were added after the sealed tests: worths with intervals, read off the curves as in evaluate.py. No verdicts.
usage: evaluate_reader.py design.json OUT gbif=MAIN,BEFORE stack=MAIN [recipes=DIR] [coarse=DIR] [stackrecipes=DIR]        writes OUT/reader.csv"""
import csv, json, os, sys
import numpy as np
from worth import measure as M

DESIGN, OUT = json.load(open(sys.argv[1])), sys.argv[2]
N, KEEP = DESIGN["samples"], [["count", "log", "what", "setting", "cost", "cost_low", "cost_high", "worth", "worth_low", "worth_high", "largest_k"]]
ONE, TWO = "; 1 to 4 attributes", "; groups at random"


class Run:
    """rows of one or more runs: names, and sums per period of every later log"""

    def __init__(self, dirs):
        self.names, S = [], []
        for d in dirs.split(","):
            R, Z = json.load(open(os.path.join(d, "rows.json"))), np.load(os.path.join(d, "sums.npz"))
            assert R["complete"], d
            S.append({k: Z[k].astype(float) for k in Z.files})
            self.names += [(r["name"], r["way"]) for r in R["rows"]]
            self.meta = getattr(self, "meta", R)
        self.S = {k: np.concatenate([s[k] for s in S]) for k in S[0]}

    def rows(self, kind, way="B", ok=lambda n: True):
        """{(second, third part of the name): rows of the draws in order}"""
        out = {}
        for i, (n, w) in enumerate(self.names):
            if n[0] == kind and w == way and ok(n):
                out.setdefault((str(n[1]), str(n[2])), {}).setdefault(int(n[3]), i)
        return {k: [v[e] for e in sorted(v)] for k, v in out.items()}

    def curve(self, asked, pool, cls=None, part=slice(None), seed=1):
        n = np.array(self.meta["periods"][asked] if cls is None else self.meta["classes"][asked][cls], float)[part]
        fresh = {int(k[1]): v for k, v in self.rows("fresh").items() if k[0] == pool}
        return M.Study(self.S[f"{asked}|read" + (f", {cls}" if cls else "")][:, part], n, fresh, {}, N, seed)


def draws(rows, seed):
    """which draws count in every resample; the first line: each once"""
    g = np.random.default_rng([77, seed, *(ord(c) for c in repr(sorted(rows))[:200])])
    return {k: np.vstack([np.arange(len(v)), g.integers(0, len(v), (N, len(v)))]) for k, v in rows.items()}


def costs(run, z, asked, rows, D, cls=None, part=slice(None)):
    """resample x setting: mean cost of every setting over its draws"""
    C = (run.S[f"{asked}|read" + (f", {cls}" if cls else "")][:, part] @ z.W.T / (z.W @ z.n)).T
    return np.stack([np.take_along_axis(C[:, v], D[k], 1).mean(1) for k, v in rows.items()], 1)


def put(count, log, what, setting, z, c):
    w = z.worths(c)
    KEEP.append([count, log, what, setting, *(float(f"{x:.5g}") for x in M.interval(c)), *(float(f"{x:.4g}") for x in M.interval(w)), z.ks[-1]])
    print(f"{count} | {log:28s} | {what:62s} | {setting:44s} | cost {KEEP[-1][4]:7.1f} | worth {KEEP[-1][7]:7.1f} [{KEEP[-1][8]:.1f}, {KEEP[-1][9]:.1f}]", flush=True)


def best(count, log, what, run, z, asked, rows, **kw):
    V, k = costs(run, z, asked, rows, draws(rows, 1), **kw), list(rows)
    put(count, log, what, " ".join(k[int(V[0].argmin())]), z, V.min(1))
    return V


def blind(log, run, z, asked, rows, zq, askedq, name, run_q=None, partq=slice(None), part=slice(None), who="the other year"):
    """the setting that was cheapest for other later queries, and the middle and the mean of all settings"""
    D, k = draws(rows, 2), list(rows)
    P, Q = costs(run, z, asked, rows, D, part=part), costs(run, zq, askedq, rows, D, part=partq)
    i = Q.argmin(1)
    put("C2", log, f"{name}, chosen on {who}", " ".join(k[int(i[0])]), z, P[np.arange(len(P)), i])
    put("C2", log, f"{name}, with hindsight", " ".join(k[int(P[0].argmin())]), z, P.min(1))
    put("C2", log, f"{name}, the middle one", f"of {len(k)}", z, np.median(P, 1))
    put("C2", log, f"{name}, one at random (mean cost)", f"of {len(k)}", z, P.mean(1))


A = dict(a.split("=") for a in sys.argv[3:])
G, S = Run(A["gbif"]), Run(A["stack"])
nine = lambda n: ";" not in n[1]
YEARS = [("gbif, last year", "asked", "logged", "asked before", "logged before"), ("gbif, a year earlier", "asked before", "logged before", "asked", "logged")]
curves = {name: G.curve(a, p) for name, a, p, _, _ in YEARS}
for name, a, p, b, q in YEARS:                                       # C2 on the first log: two years
    zq = G.curve(b, q, seed=2)
    blind(name, G, curves[name], a, G.rows("recipe", ok=nine), zq, b, "recipe")
    blind(name, G, curves[name], a, {(str(k[0]), k[1]): v for k, v in G.rows("order", "none").items()}, zq, b, "general order")
half = {"2019": slice(0, 12), "2020": slice(12, 24)}
for y, other in (("2020", "2019"), ("2019", "2020")):                # C2 on the second log: the two years of its later queries
    z, zq = S.curve("asked", "logged", part=half[y]), S.curve("asked", "logged", part=half[other], seed=2)
    for kind, way, name in (("recipe", "B", "recipe"), ("order", "none", "general order")):
        blind(f"stack, {y}", S, z, "asked", S.rows(kind, way, nine), zq, "asked", name, part=half[y], partq=half[other], who=other)
if "recipes" in A:                                                   # C1 and C3 on the first log
    X = Run(A["recipes"])
    old, new = G.rows("recipe", ok=nine), X.rows("recipe", ok=nine)
    same = max(np.abs(G.S[f"{a}|read"][old[k]] - X.S[f"{a}|read"][new[k][:3]]).max() for k in old for a in ("asked", "asked before"))
    print("the first three draws are the stored ones; largest difference of a weekly sum:", same)
    for name, a, p, b, q in YEARS:
        z = curves[name]
        best("C3", name, "best of nine recipes, three draws", X, z, a, {k: v[:3] for k, v in new.items()})
        best("C3", name, "best of nine recipes, ten draws", X, z, a, new)
        fixed = (DESIGN["mix recipe"], str(DESIGN["mix setting"]))
        best("C3", name, "fixed recipe, ten draws", X, z, a, {fixed: new[fixed]})
        one = {k: [i] for k, v in new.items() for i in v}
        for text, rule in (("sets of 1 to 4 attributes, ten draws", ONE), ("groups at random, three draws", TWO)):
            R = X.rows("recipe", ok=lambda n: n[1].endswith(rule))
            best("C1", name, "best recipe, " + text, X, z, a, R)
            for r in sorted({k[0] for k in R}):
                best("C1", name, r, X, z, a, {k: v for k, v in R.items() if k[0] == r})
            blind(name, X, z, a, R, G.curve(b, q, seed=2), b, "recipe, " + text)
if "coarse" in A:                                                    # C4
    X = Run(A["coarse"])
    z = X.curve("asked", "logged")
    best("C4", "gbif, 100 blocks", "best of nine recipes, three draws", X, z, "asked", X.rows("recipe", ok=nine))
    fixed = (DESIGN["mix recipe"], str(DESIGN["mix setting"]))
    best("C4", "gbif, 100 blocks", "fixed recipe, three draws", X, z, "asked", {fixed: X.rows("recipe")[fixed]})
    best("C4", "gbif, 100 blocks", "best of 60 general orders", X, z, "asked", X.rows("order", "none"))
    best("C4", "gbif, 100 blocks", "attribute sets of the manual", X, z, "asked", X.rows("templates"))
    best("C4", "gbif, 100 blocks", "language model", X, z, "asked", X.rows("language model"))
    best("C4", "gbif, 100 blocks", "Hilbert curve", X, z, "asked", X.rows("default order", "none"))
    print("     curve:", {k: round(float(c), 2) for k, c in zip(z.ks, z.curve()[0])}, "| answers", round(sum(X.meta["answers"]["asked"]["all"]) / z.n.sum(), 2))
if "stackrecipes" in A:                                              # C1 on the second log, C5
    X = Run(A["stackrecipes"])
    for count, name, z, cls in (("C1", "stack", S.curve("asked", "logged"), None), ("C5", "stack, small answers", X.curve("asked", "logged", "small answer"), "small answer")):
        best(count, name, "best of nine recipes, three draws", X, z, "asked", X.rows("recipe", ok=nine), cls=cls)
        for text, rule in (("sets of 1 to 4 attributes, ten draws", ONE), ("groups at random, three draws", TWO)):
            R = X.rows("recipe", ok=lambda n: n[1].endswith(rule))
            best(count, name, "best recipe, " + text, X, z, "asked", R, cls=cls)
            for r in sorted({k[0] for k in R}):
                best(count, name, r, X, z, "asked", {k: v for k, v in R.items() if k[0] == r}, cls=cls)
        best(count, name, "best of 60 general orders", X, z, "asked", X.rows("order", "none"), cls=cls)
        best(count, name, "attribute sets of the manual", X, z, "asked", X.rows("templates"), cls=cls)
        best(count, name, "Hilbert curve", X, z, "asked", X.rows("default order", "none"), cls=cls)
        print("     queries:", int(z.n.sum()), "| curve:", {k: round(float(c), 2) for k, c in zip(z.ks, z.curve()[0])}, "| answers", round(sum(X.meta["answers"]["asked"]["all" if cls is None else cls]) / z.n.sum(), 2))
    for y, other in (("2020", "2019"), ("2019", "2020")):
        z, zq = S.curve("asked", "logged", part=half[y]), S.curve("asked", "logged", part=half[other], seed=2)
        blind(f"stack, {y}", X, z, "asked", X.rows("recipe", ok=lambda n: n[1].endswith(ONE)), zq, "asked", "recipe, sets of 1 to 4 attributes, ten draws", part=half[y], partq=half[other], who=other)
os.makedirs(OUT, exist_ok=True)
csv.writer(open(os.path.join(OUT, "reader.csv"), "w", newline="")).writerows(KEEP)
print(len(KEEP) - 1, "lines in reader.csv")
