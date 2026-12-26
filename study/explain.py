#!/usr/bin/env python3
"""Written after the results were known, to explain them; no hypothesis rests on it. Costs of some layouts for each kind of request, old logs against logs of the last year for each kind,
what a recipe or an order is worth when nobody picks the best one, and paired ratios of costs that the text needs.
usage: explain.py design.json OUT gbif=DIR[,DIR] [stack=DIR[,DIR]]        writes OUT/classes.csv, age.csv, blind.csv, pairs.csv"""
import csv, json, os, sys
import numpy as np
import evaluate as V
from worth import measure as M

design, out = json.load(open(sys.argv[1])), sys.argv[2]
R = V.Rows(sys.argv[3].split("=")[1].split(","))
asked = design["main log"]["gbif"]
pool, total = design["logs"]["gbif"][asked], sum(R.meta["periods"][asked])
KINDS = ["all", "taxon only", "taxon and more", "no taxon", "box not logged", "box says all"]
classes = [["kind of request", "percent of requests", "layout learned from", "cost", "low", "high", "answers", "percent of the cost of all requests"]]
age = [["kind of request", "logged queries", "k", "cost over the last year's", "low", "high"]]
whole = {}
for c in KINDS:
    z = R.study(asked, pool, "read" + ("" if c == "all" else ", " + c))
    n = sum(R.meta["classes"][asked][c]) if c != "all" else total
    pick = lambda s: whole.setdefault(s, z.cost(s)[1])               # the setting that is best for all requests together
    rows = {"no query, Hilbert curve": ("default order", None), "no query, best of 60 orders": ("best of 60 orders", None), "best recipe": ("best recipe", None), "filters of the manual": ("templates: manual", None), "language model": ("language model: an open model", None),
            "made-up sets, real limits": ("made-up sets, real limits", None), "real sets, made-up limits": ("real sets, made-up limits", None)}
    lines = {name: z.mean(z.sources[s][pick(s)], ("s", s, pick(s))) for name, (s, _) in rows.items() if s in z.sources}
    lines.update({f"{k} logged queries": z.mean(z.fresh[k], ("k", len(z.fresh[k]), k)) for k in (10, 100, 1000)})
    for name, v in lines.items():
        classes.append([c, round(100 * n / total, 1), name, *V.r3(M.interval(v)), float(f"{z.floor[0]:.4g}"), ""])
    if c == "all":
        everything = {name: v[0] for name, v in lines.items()}
    for r in classes[-len(lines):]:
        r[-1] = round(100 * r[3] * n / total / everything[r[2]], 1)
    for p in ("one to two years", "three to five years", "eight to nine years"):
        for k in (100, 300, 1000):
            if f"old: {p}, {k}" in z.sources:
                age.append([c, p + " old", k, *V.r3(M.interval(z.cost(f"old: {p}, {k}")[0] / z.mean(z.fresh[k], ("k", len(z.fresh[k]), k))))])
    for k in (100, 300):
        if f"in a row: in a row, {k}" in z.sources:
            age.append([c, "last year, in a row", k, *V.r3(M.interval(z.cost(f"in a row: in a row, {k}")[0] / z.mean(z.fresh[k], ("k", len(z.fresh[k]), k))))])
for name, t in (("classes.csv", classes), ("age.csv", age)):
    csv.writer(open(os.path.join(out, name), "w", newline="")).writerows(t)
    print(name, len(t) - 1)
blind = [["log", "what", "how many", "best", "lower quarter", "middle", "upper quarter", "worth of the best", "worth of the middle", "worse than the Hilbert curve", "better than the best recipe"]]
for part in sys.argv[3:]:
    log, dirs = part.split("=")
    Q = V.Rows(dirs.split(","))
    for a, p in design["logs"][log].items():
        if a in Q.meta["periods"] and any(k[0] == p for k in Q.group("fresh")) and Q.group("recipe"):
            z = Q.study(a, p)
            cost = {"recipes and settings": [z.C[0][r].mean() for s, S in z.sources.items() if s.startswith("recipe: ") for r in S.values()], "general orders": [z.C[0][r].mean() for r in z.sources.get("best of 60 orders", {}).values()]}
            hilbert, top = z.C[0][z.sources["default order"]["one"][0]], min(cost["recipes and settings"])
            for what, v in cost.items():
                if v:
                    e = np.percentile(v, [0, 25, 50, 75])
                    blind.append([f"{log}, {a}", what, len(v), *V.r3(e), *V.r3([M.worth(z.ks, z.curve()[0], e[0]), M.worth(z.ks, z.curve()[0], e[2])]), int(np.sum(np.array(v) > hilbert)), int(np.sum(np.array(v) < top))])
csv.writer(open(os.path.join(out, "blind.csv"), "w", newline="")).writerows(blind)
print("blind.csv", len(blind) - 1)
pairs = [["log", "cost of", "over", "ratio", "low", "high"]]
for part in sys.argv[3:]:
    log, dirs = part.split("=")
    Q = V.Rows(dirs.split(","))
    for a, p in design["logs"][log].items():
        if a not in Q.meta["periods"] or not any(k[0] == p for k in Q.group("fresh")):
            continue
        z = Q.study(a, p)
        same = lambda v, k: z.mean(v, ("k", len(v), k))
        put = lambda x, y, r: pairs.append([f"{log}, {a}", x, y, *(float(f"{q:.5g}") for q in M.interval(r))])
        c = {n: z.cost(s)[0] for n, s in (("best recipe", "best recipe"), ("no query, Hilbert curve", "default order"), ("no query, best of 60 orders", "best of 60 orders"), ("filters of the manual", "templates: manual"), ("language model", "language model: an open model")) if s in z.sources}
        many = max(k for k in z.ks if k <= 1000)
        c[f"{many} logged queries"] = same(z.fresh[many], many)
        for x, y in (("best recipe", "no query, Hilbert curve"), ("best recipe", "no query, best of 60 orders"), (f"{many} logged queries", "best recipe"), (f"{many} logged queries", "no query, Hilbert curve"), ("filters of the manual", "best recipe"), ("language model", "best recipe")):
            if x in c and y in c:
                put(x, y, c[x] / c[y])
        put(f"{many} logged queries, beyond the answers", "best recipe, beyond the answers", (c[f"{many} logged queries"] - z.floor) / (c["best recipe"] - z.floor))
        for kind, name in (("mix", "logged and windows on records, weight 20"), ("second mix", "logged and random pairs, weight 10")):
            g = {int(k[1]): v for k, v in Q.group(kind).items() if k[0] == p}
            for k in sorted(g):
                put(f"{k} {name}", f"{k} logged queries alone", same(g[k], k) / same(z.fresh[k][:len(g[k])], k))
            few = [k for k in sorted(g) if k <= design["H4 few"]]
            if few:
                put(f"5, 10, 20 {name}", "the same logged queries alone", np.mean([same(g[k], k) for k in few], 0) / np.mean([same(z.fresh[k][:len(g[k])], k) for k in few], 0))
        for name in z.sources:
            if name.startswith("old: "):
                k = int(name.rsplit(", ", 1)[1])
                put(name[5:], f"{k} logged queries of the last period", z.cost(name)[0] / same(z.fresh[k], k))
                put(name[5:], "no query, Hilbert curve", z.cost(name)[0] / c["no query, Hilbert curve"])
csv.writer(open(os.path.join(out, "pairs.csv"), "w", newline="")).writerows(pairs)
print("pairs.csv", len(pairs) - 1)
