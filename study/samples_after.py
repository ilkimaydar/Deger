"""How many single samples of k logged queries teach a layout that reads less than the best recipe (counted after the tests, without a verdict).
Nothing is measured here. Read are the stored sums per week or month of every layout (results/sums) and the costs of the best recipes in results/tables: prices.csv, reader.csv, sky.csv.
One row per log and k: samples; how many read less data than the best recipe with the same four attributes in every query, how many less than the best recipe with made-up sets, how many more than the Hilbert curve; least, middle and largest cost of a sample.
usage: python samples_after.py OUT.csv"""
import csv, json, os, sys
import numpy as np
OUT = os.path.abspath(sys.argv[1]); os.chdir(os.path.dirname(os.path.abspath(__file__))); T = "results/tables/"
table = lambda n: list(csv.DictReader(open(T + n, encoding="utf-8")))


def stored(job):
    return json.load(open(f"results/sums/{job}/rows.json", encoding="utf-8")), np.load(f"results/sums/{job}/sums.npz")


P, RD, SK = table("prices.csv"), table("reader.csv"), table("sky.csv")
price = lambda study, source: next(float(r["cost"]) for r in P if r["study"] == study and r["way"] == "way B" and r["unit"] == "read" and r["source"] == source)
made = lambda log: next(float(r["cost"]) for r in RD if r["count"] == "C1" and r["log"] == log and r["what"] == "best recipe, groups at random, three draws")
sky = lambda source: next(float(r["cost"]) for r in SK if r["later queries"] == "asked" and r["unit"] == "read" and r["source"] == source)
LOGS = (("gbif", ("gbif_main",), "asked", "logged", price("gbif, asked", "best recipe"), made("gbif, last year"), price("gbif, asked", "default order")),
        ("before", ("gbif_main", "gbif_before"), "asked before", "logged before", price("gbif, asked before", "best recipe"), made("gbif, a year earlier"), price("gbif, asked before", "default order")),
        ("stack", ("stack_main",), "asked", "logged", price("stack, asked", "best recipe"), made("stack"), price("stack, asked", "default order")),
        ("sky", ("sky",), "asked", "logged", sky("best recipe"), None, sky("Hilbert curve")))
out = []
for log, jobs, later, pool, recipe, sets, hilbert in LOGS:
    cost, seen = {}, {}
    for job in jobs:
        J, Z = stored(job)
        if later not in J["periods"]: continue
        n, S = np.array(J["periods"][later], float), Z[later + "|read"].astype(float)
        for i, r in enumerate(J["rows"]):
            if r["way"] != "B" or np.isnan(S[i]).any(): continue
            kind, sub, setting, seed = r["name"]; c = float(S[i].sum() / n.sum())
            if kind == "fresh" and sub == pool: cost.setdefault(int(setting), {})[int(seed)] = c
            if kind == "recipe" and ";" not in str(sub): seen.setdefault((sub, json.dumps(setting)), {})[int(seed)] = c
    best = min(np.mean(list(v.values())) for v in seen.values()); assert abs(best - recipe) < 6e-4 * recipe, (log, best, recipe)      # the stored rows give the printed cost of the best recipe
    for k in sorted(cost):
        v = np.array(sorted(cost[k].values()))
        out.append(dict(log=log, k=k, samples=len(v), below_recipe=int((v < best).sum()), below_made="" if sets is None else int((v < sets).sum()), above_hilbert=int((v > hilbert).sum()), least=round(float(v[0]), 3), middle=round(float(np.median(v)), 3), largest=round(float(v[-1]), 3), recipe=round(float(best), 3), made="" if sets is None else round(sets, 3), hilbert=round(hilbert, 3)))
with open(OUT, "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
for r in out: print(*r.values(), sep="\t")
