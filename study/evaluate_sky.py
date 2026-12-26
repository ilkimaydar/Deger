#!/usr/bin/env python3
"""The third log: worth of the best recipe (the one planned test), and of the other sources, as in evaluate.py.
usage: evaluate_sky.py design_sky.json OUT RUN[,RUN]        writes OUT/sky.csv and OUT/sky.json"""
import csv, json, os, sys
import numpy as np
from worth import measure as M

DESIGN, OUT, N = json.load(open(sys.argv[1])), sys.argv[2], 2000
rows, S, meta = [], [], None
for d in sys.argv[3].split(","):
    R, Z = json.load(open(os.path.join(d, "rows.json"))), np.load(os.path.join(d, "sums.npz"))
    assert R["complete"], d
    meta = meta or R
    rows += [(r["name"], r["way"]) for r in R["rows"]]
    S.append({k: Z[k].astype(float) for k in Z.files})
S = {k: np.concatenate([s[k] for s in S]) for k in S[0]}


def group(kind, way="B", ok=lambda n: True):
    out = {}
    for i, (n, w) in enumerate(rows):
        if n[0] == kind and w == way and ok(n):
            out.setdefault((str(n[1]), str(n[2])), {}).setdefault(int(n[3]), i)
    return {k: [v[e] for e in sorted(v)] for k, v in out.items()}


SOURCES = {"best recipe": group("recipe", ok=lambda n: ";" not in n[1]), "best recipe, 1 to 4 attributes at random": group("recipe", ok=lambda n: n[1].endswith("; 1 to 4 attributes")), "best general order": {(k[0], k[1]): v for k, v in group("order", "none").items()},
           "attribute sets of the sample queries": group("templates"), "Hilbert curve": group("default order", "none"), "k-d tree": group("median tree", "none")}
for r in sorted({k[0] for k in SOURCES["best recipe"]}):
    SOURCES["recipe: " + r] = {k: v for k, v in SOURCES["best recipe"].items() if k[0] == r}
table, out = [["later queries", "unit", "source", "setting", "cost", "cost_low", "cost_high", "worth", "worth_low", "worth_high", "largest_k"]], {}
for asked, pool in DESIGN["lines"].items():
    for unit in ("read", "blocks", "runs", "read, box not logged", "read, place only"):
        cls = unit.split(", ", 1)[1] if ", " in unit else None
        n = np.array(meta["periods"][asked] if cls is None else meta["classes"][asked][cls], float)
        if n.sum() < 100:
            continue
        fresh = {int(k[1]): v for k, v in group("fresh").items() if k[0] == pool}
        z = M.Study(S[f"{asked}|{unit}"], n, fresh, {k: {" ".join(s): v for s, v in x.items()} for k, x in SOURCES.items() if x}, N, 1)
        floor = sum(meta["answers"][asked][cls or "all"]) / n.sum() if unit.startswith("read") else 0
        print(f"\n== {asked}, {unit}: {int(n.sum())} queries, answers {floor:.3f}\n   curve " + ", ".join(f"{k}: {c:.3f}" for k, c in zip(z.ks, z.curve()[0])))
        for k in z.ks:                                              # as measured, before the curve is made falling
            v = M.interval(z.mean(z.fresh[k], ("k", len(z.fresh[k]), k)))
            table.append([asked, unit, "logged queries", k, *(float(f"{x:.5g}") for x in v), "", "", "", z.ks[-1]])
            print(f"   {k:5d} logged queries, as measured: {v[0]:.3f} [{v[1]:.3f}, {v[2]:.3f}]")
        for name in z.sources:
            c, s = z.cost(name)
            w = z.worths(c)
            table.append([asked, unit, name, s, *(float(f"{x:.5g}") for x in M.interval(c)), *(float(f"{x:.4g}") for x in M.interval(w)), z.ks[-1]])
            print(f"   {name:46s} {s[:44]:44s} cost {table[-1][4]:8.3f}  worth {table[-1][7]:7.1f} [{table[-1][8]:.1f}, {table[-1][9]:.1f}]")
            if name == "best recipe" and unit == "read" and asked == DESIGN["main line"]:
                out = dict(test="H1 on the third log", limit=DESIGN["H1 limit"], worth=table[-1][7:10], p=M.p_value(w, DESIGN["H1 limit"]), outcome=M.verdict(w, DESIGN["H1 limit"]), setting=s, queries=int(n.sum()), curve={int(k): round(float(c), 4) for k, c in zip(z.ks, z.curve()[0])})
            if name == "best recipe" and "best general order" in z.sources:
                o = z.cost("best general order")[0]
                print(f"   {'best recipe over best general order':46s} ratio {M.interval(c / o)[0]:.3f} [{M.interval(c / o)[1]:.3f}, {M.interval(c / o)[2]:.3f}]")
                table.append([asked, unit, "best recipe over best general order (ratio of costs)", "", *(float(f"{x:.5g}") for x in M.interval(c / o)), "", "", "", z.ks[-1]])
os.makedirs(OUT, exist_ok=True)
csv.writer(open(os.path.join(OUT, "sky.csv"), "w", newline="")).writerows(table)
json.dump(out, open(os.path.join(OUT, "sky.json"), "w"), indent=1)
print("\nTEST", json.dumps(out))
