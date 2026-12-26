#!/usr/bin/env python3
"""The third log with the two other ways to learn a layout, counted after the result of its test was known (26 December 2026): no test, no verdict. The plan asks for the main way alone (way B, cuts at the ends of the queries); the stored sums hold all three.
Way A: the general order that reads least for the workload. Way C: the cuts of way B with the order of way A inside. A general order needs no learning, so its cost is the same everywhere; its worth differs, because the logged queries learn in the same way as the recipes.
Equal costs count as reached: with general orders alone many samples choose the very same order, and the last digit of a sum must not decide between them. same_from is the number of logged queries from which on every sample leads to the cost of the source.
Resamples are those of evaluate_sky.py. The lines of way B must come out as in sky.csv, or the program stops.
usage: PYTHONPATH=. python sky_ways.py RUN(rows.json, sums.npz) results/tables/sky.csv OUT.csv"""
import csv
import json
import sys

import numpy as np

from worth import measure as M


def main(run, stored, out):
    with open(run + "/rows.json", encoding="utf-8") as f:
        J = json.load(f)
    S, n = np.load(run + "/sums.npz")["asked|read"].astype(float), np.array(J["periods"]["asked"], float)

    def group(kind, way, ok=lambda name: True):
        rows = {}
        for i, r in enumerate(J["rows"]):
            a, b, c, draw = r["name"]
            if a == kind and r["way"] == way and ok(b):
                rows.setdefault((str(b), str(c)), {}).setdefault(int(draw), i)
        return {k: [v[e] for e in sorted(v)] for k, v in rows.items()}
    table = [["way", "source", "setting", "cost", "cost_low", "cost_high", "worth", "worth_low", "worth_high", "largest_k", "same_from"]]
    for way in "ABC":
        fresh = {int(k[1]): v for k, v in group("fresh", way).items() if k[0] == "logged"}
        sources = {"best recipe": group("recipe", way, lambda b: ";" not in b), "best recipe, 1 to 4 attributes at random": group("recipe", way, lambda b: b.endswith("; 1 to 4 attributes")), "best general order": group("order", "none")}
        used = [i for x in (fresh, *sources.values()) for v in x.values() for i in v]
        assert not np.isnan(S[used]).any(), way
        z = M.Study(S, n, fresh, {k: {" ".join(s): v for s, v in x.items()} for k, x in sources.items() if x}, 2000, 1)
        z.curve()
        for name in z.sources:
            c, s = z.cost(name)
            first = S.sum(1) / n.sum()
            even = [k for k in z.ks if all(abs(first[i] - c[0]) <= 1e-9 * c[0] for q in z.ks if q >= k for i in fresh[q])]
            table.append([way, name, s, *(float(f"{x:.5g}") for x in M.interval(c)), *(float(f"{x:.4g}") for x in M.interval(z.worths(c * (1 + 1e-9)))), z.ks[-1], even[0] if even else ""])
    with open(stored, encoding="utf-8", newline="") as f:
        main_way = {r["source"]: r for r in csv.DictReader(f) if (r["later queries"], r["unit"]) == ("asked", "read")}
    for r in table[1:]:
        if r[0] == "B":
            o = [float(main_way[r[1]][c]) for c in ("cost", "cost_low", "cost_high", "worth", "worth_low", "worth_high")]
            assert o == r[3:9], (r, o)
    with open(out, "w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(table)
    for r in table[1:]:
        print("way", r[0], "|", r[1], "|", r[2].strip(), "| cost", r[3:6], "| worth", r[6:9], *(["| the same cost after every sample from", r[10], "logged queries on"] if r[10] else []))


if __name__ == "__main__":
    main(*sys.argv[1:4])
