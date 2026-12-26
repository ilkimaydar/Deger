#!/usr/bin/env python3
"""The third log, counts made AFTER its result was known (26 December 2026). No test, no verdict; the sealed programs and their outputs stay as they are.
  1. costs beyond the size of the answers, with intervals, for the figure of the curves (evaluate_sky.py printed costs only; the other panels of the figure show what lies beyond the answers)
  2. the later queries whose box stands in the log: the weekly sums of all later queries minus those of the queries whose box is not in the log (both stored by the sealed study)
  3. the cost and the worth of every setting of the nine recipes and of every general order, as observed (rows "every recipe", "every order")
  4. what the later queries with a box of the log limit, counted from the frozen list (OUT with _counts)
Resamples are those of evaluate_sky.py (same class, same seed, same order of draws); the program stops if its costs differ from the stored ones.
usage: PYTHONPATH=. python sky_after.py RUN(rows.json, sums.npz) results/tables/sky.csv OUT.csv"""
import csv, json, os, sys
import numpy as np
from worth import measure as M

RUN, T, OUT, N = sys.argv[1], list(csv.DictReader(open(sys.argv[2]))), sys.argv[3], 2000
J, Z = json.load(open(RUN + "/rows.json")), np.load(RUN + "/sums.npz"); rows = [(r["name"], r["way"]) for r in J["rows"]]


def group(kind, way="B", ok=lambda n: True):
    out = {}
    for i, (n, w) in enumerate(rows):
        if n[0] == kind and w == way and ok(n): out.setdefault((str(n[1]), str(n[2])), {}).setdefault(int(n[3]), i)
    return {k: [v[e] for e in sorted(v)] for k, v in out.items()}


SOURCES = {"best recipe": group("recipe", ok=lambda n: ";" not in n[1]), "best recipe, 1 to 4 attributes at random": group("recipe", ok=lambda n: n[1].endswith("; 1 to 4 attributes")), "best general order": group("order", "none"),
           "attribute sets of the sample queries": group("templates"), "Hilbert curve": group("default order", "none"), "k-d tree": group("median tree", "none")}
fresh = {int(k[1]): v for k, v in group("fresh").items() if k[0] == "logged"}; five = lambda v: [float(f"{x:.5g}") for x in v]; table = [["later queries", "source", "setting", "queries", "answers", "cost", "cost_low", "cost_high", "beyond", "beyond_low", "beyond_high", "worth", "worth_low", "worth_high", "largest_k"]]
n_all, n_new = (np.array(x, float) for x in (J["periods"]["asked"], J["classes"]["asked"]["box not logged"])); a_all, a_new = (np.array(J["answers"]["asked"][c], float) for c in ("all", "box not logged")); S_all, S_new = (Z["asked|" + u].astype(float) for u in ("read", "read, box not logged"))
for what, S, n, a in (("all", S_all, n_all, a_all), ("box in the log", S_all - S_new, n_all - n_new, a_all - a_new)):
    z = M.Study(S, n, fresh, {k: {" ".join(s): v for s, v in x.items()} for k, x in SOURCES.items()}, N, 1, answers=a); z.curve(); floor = a.sum() / n.sum()
    for k in z.ks:
        v = z.mean(z.fresh[k], ("k", len(z.fresh[k]), k)); table.append([what, "logged queries", k, int(n.sum()), round(floor, 4), *five(M.interval(v)), *five(M.interval(v - z.floor)), "", "", "", z.ks[-1]])
    for name in SOURCES:
        c, s = z.cost(name); w = z.worths(c); table.append([what, name, s, int(n.sum()), round(floor, 4), *five(M.interval(c)), *five(M.interval(c - z.floor)), *(float(f"{x:.4g}") for x in M.interval(w)), z.ks[-1]])
z = M.Study(S_all, n_all, fresh, {}, 1, 1); ks, curve = z.ks, z.curve()[0]
for what, x in (("every recipe", SOURCES["best recipe"]), ("every order", {**SOURCES["best general order"], **SOURCES["Hilbert curve"]})):
    for s, v in x.items(): c = float(z.C[0][v].mean()); table.append([what, " ".join(s).strip() or "Hilbert curve", s[1], int(n_all.sum()), round(a_all.sum() / n_all.sum(), 4), float(f"{c:.6g}"), "", "", "", "", "", float(f"{M.worth(ks, curve, c):.4g}"), "", "", ks[-1]])
old = {(r["source"], r["setting"]): r for r in T if r["later queries"] == "asked" and r["unit"] == "read"}; same = 0
for r in table[1:]:
    if r[0] != "all": continue
    o = old[(r[1], str(r[2]))]; assert [float(o[c]) for c in ("cost", "cost_low", "cost_high")] == r[5:8], (r[:3], o); same += 1
    if r[1] != "logged queries": assert [float(o[c]) for c in ("worth", "worth_low", "worth_high")] == r[11:14], (r[:3], o)
csv.writer(open(OUT, "w", newline="")).writerows(table); print(same, "rows of sky.csv reproduced with all their digits;", len(table) - 1, "rows written to", OUT)
import collections, lzma      # noqa: E401,E402
from worth import sky_data as D      # noqa: E402
Q = D.load_queries(os.path.join(os.path.dirname(os.path.abspath(D.__file__)), "../facts/sky_queries.json.xz")); out = D.machines(Q, [], .05); cut = lambda q: {c: v for c, v in q[3].items() if c in D.NAMES}
A, L = ([cut(q) for q in Q if q[0] == w and D.key(q[3]) not in out and cut(q)] for w in ("asked", "logged")); have = {D.key(b) for b in L}; back = [b for b in A if D.key(b) in have]; P = {"ra", "dec", "run", "field", "camcol"}; assert len(back) == int((n_all - n_new).sum()) and len(A) == int(n_all.sum())
count = [("later queries", len(A)), ("later queries whose box stands in the log", len(back)), ("different boxes of these", len({D.key(b) for b in back})), ("of these queries, without a limit on the place, the run, the camera column or the field", sum(not set(b) & P for b in back)), ("of them, type or quality only", sum(set(b) <= {"type", "clean"} for b in back)), ("of them, a magnitude or a color", sum(not set(b) & P and not set(b) <= {"type", "clean"} for b in back)),
         ("later queries whose box is not in the log, without a limit on the place, the run, the camera column or the field", sum(not set(b) & P for b in A if D.key(b) not in have)), ("logged queries", len(L)), ("logged queries without a limit on the place, the run, the camera column or the field", sum(not set(b) & P for b in L))]
csv.writer(open(OUT.replace(".csv", "_counts.csv"), "w", newline="")).writerows([["measure", "value"], *count]); print(count)
for r in [r for r in table[1:] if not r[0].startswith("every")]: print(r[0], "|", r[1], "|", r[2], "| queries", r[3], "| cost", r[5:8], "| beyond", r[8:11], "| worth", r[11:14])
