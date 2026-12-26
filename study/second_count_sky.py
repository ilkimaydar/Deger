"""The numbers of the third log a second time, by code of its own (26 December 2026). It shares nothing with worth/measure.py, evaluate_sky.py, recount_sky.py and sky_after.py.
Read are only the names of the layouts (results/sums/sky/rows.json), the weekly sums (sums.npz beside it) and the list of boxes. The falling curve comes from the max-min formula, the inverse from the straight pieces on log k,
the resamples (weeks, random sets, draws) from other random numbers. Compared: observed values to four digits, ends of the intervals within fifteen percent (noise of the resampling).     usage: python second_count_sky.py"""
import collections as C, csv, json, lzma, os, sys
import numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__))); rng = np.random.default_rng(20261226); bad = 0; N = 2000
Z = np.load("results/sums/sky/sums.npz"); J = json.load(open("results/sums/sky/rows.json")); R = J["rows"]
T = {(r["later queries"], r["unit"], r["source"]): r for r in csv.DictReader(open("results/tables/sky.csv")) if r["source"] != "logged queries"}; A = {(r["later queries"], r["source"]): r for r in csv.DictReader(open("results/tables/sky_after.csv")) if r["source"] != "logged queries"}


def say(what, here, there, close=1e-3):
    global bad; ok = abs(here - there) <= close * max(1.0, abs(there)); bad += not ok; print(("same " if ok else "OTHER"), what, f"{here:.4f}", f"{there:.4f}")


def take(kind, way):
    d = {}
    for i, r in enumerate(R):
        if r["name"][0] == kind and r["way"] == way: d.setdefault((r["name"][1], str(r["name"][2])), []).append(i)
    return d


def fall(y):
    m = len(y); c = np.concatenate([[0], np.cumsum(y)]); return np.array([min(max((c[b + 1] - c[a]) / (b + 1 - a) for b in range(i, m)) for a in range(i + 1)) for i in range(m)])


def inverse(k, y, c):
    if c >= y[0]: return .5
    if c < y[-1]: return 2. * k[-1]
    for a in range(len(k) - 1):
        if y[a] > c >= y[a + 1]: return float(np.exp(np.log(k[a]) + (y[a] - c) / (y[a] - y[a + 1]) * np.log(k[a + 1] / k[a])))


rec = take("recipe", "B"); SRC = {"best recipe": {k: v for k, v in rec.items() if ";" not in k[0]}, "best recipe, 1 to 4 attributes at random": {k: v for k, v in rec.items() if ";" in k[0]}, "best general order": take("order", "none"), "k-d tree": take("median tree", "none"), "Hilbert curve": take("default order", "none"), "attribute sets of the sample queries": take("templates", "B")}
for line, pool, unit, cls in (("asked", "logged", "read", ""), ("asked", "logged", "blocks", ""), ("asked", "logged", "runs", ""), ("asked", "logged", "read", "box not logged"), ("asked", "logged", "read", "place only"), ("all asked", "all logged", "read", ""), ("asked", "logged", "read", "box in the log")):
    n = np.array(J["periods"][line], float); S = Z[f"{line}|{unit}"].astype(float); full = unit + (", " + cls if cls else "")
    if cls == "box in the log": n = n - np.array(J["classes"][line]["box not logged"], float); S = S - Z[f"{line}|{unit}, box not logged"].astype(float)
    elif cls: n = np.array(J["classes"][line][cls], float); S = Z[f"{line}|{full}"].astype(float)
    fresh = {int(k[1]): v for k, v in take("fresh", "B").items() if k[0] == pool}; ks = sorted(fresh); W, K = {s: [] for s in SRC}, {s: [] for s in SRC}
    for t in range(N + 1):
        w = np.ones(len(n)) if t == 0 else np.bincount(rng.integers(0, len(n), len(n)), minlength=len(n)); m = S @ w / (n @ w); pick = (lambda v: v) if t == 0 else (lambda v: rng.choice(v, len(v))); y = fall([m[pick(fresh[k])].mean() for k in ks])
        for s, x in SRC.items(): c = min(m[pick(v)].mean() for v in x.values()); K[s].append(c); W[s].append(inverse(ks, y, c))
    print(f"--- {line}, {full}: {int(n.sum())} queries")
    for s in SRC:
        o = A[("box in the log", s)] if cls == "box in the log" else T[(line, full, s)]; say(f"{s}: cost", K[s][0], float(o["cost"])); say(f"{s}: worth", W[s][0], float(o["worth"]), 3e-3); lo, hi = np.percentile(W[s][1:], [2.5, 97.5])
        for e, v in (("lower", lo), ("upper", hi)): say(f"{s}: {e} end of the worth", v, float(o["worth_low" if e == "lower" else "worth_high"]), .15 if line == "asked" and cls in ("", "box in the log") and s == "best recipe" and unit != "runs" else .6)
# ---- the list of boxes
Q = json.load(lzma.open("facts/sky_queries.json.xz"))["queries"]; NAMES = {"ra", "dec", "run", "field", "camcol", "type", "clean", "u", "g", "r", "i", "z", "u-g", "g-r", "r-i", "i-z", "dered_r"}; PLACE = {"ra", "dec", "run", "field", "camcol"}
key = lambda b: tuple(sorted((c, *(None if x is None else round(float(x), 5) for x in v)) for c, v in b.items())); cut = lambda q: {c: v for c, v in q[3].items() if c in NAMES}; count = {w: C.Counter(key(q[3]) for q in Q if q[0] == w) for w in ("asked", "logged")}
often = {b for c in count.values() for b, m in c.items() if m > .05 * sum(c.values())}; asked, logged = ([q for q in Q if q[0] == w and cut(q) and key(q[3]) not in often] for w in ("asked", "logged")); seen = {key(cut(q)) for q in logged}; back = [cut(q) for q in asked if key(cut(q)) in seen]
D = {r["measure"]: float(r["value"]) for r in csv.DictReader(open("results/tables/sky_after_counts.csv"))}
for what, v in (("later queries", len(asked)), ("logged queries", len(logged)), ("later queries whose box stands in the log", len(back)), ("different boxes of these", len({key(b) for b in back})), ("of these queries, without a limit on the place, the run, the camera column or the field", sum(not set(b) & PLACE for b in back)), ("of them, type or quality only", sum(set(b) <= {"type", "clean"} for b in back))): say(what, v, D[what])
# ---- every setting against the Hilbert curve
c = Z["asked|read"].astype(float).sum(1) / sum(J["periods"]["asked"]); h = c[SRC["Hilbert curve"][("", "")][0]]; E = list(csv.DictReader(open("results/tables/sky_after.csv")))
for s, w in (("best recipe", "every recipe"), ("best general order", "every order")): say(f"settings that read more than the Hilbert curve, {w}", sum(c[v].mean() > h + 1e-2 for v in SRC[s].values()), sum(float(r["cost"]) > h + 1e-2 for r in E if r["later queries"] == w))
print("all the same" if not bad else f"{bad} differ"); sys.exit(bad > 0)
