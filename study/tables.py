#!/usr/bin/env python3
"""Flat tables for the figures and the text, from the output of evaluate.py. usage: tables.py results.json OUT
cost: data read per query in blocks of mean size; beyond: the same without the answers themselves, which no layout can avoid"""
import csv, json, os, sys

R, OUT = json.load(open(sys.argv[1])), sys.argv[2]
os.makedirs(OUT, exist_ok=True)
GROUP = [("recipe: ", "recipe"), ("best recipe", "recipe"), ("default order", "no query"), ("median tree", "no query"), ("best of 60 orders", "no query"), ("best without queries", "no query"), ("templates", "manual or model"), ("language model", "manual or model"),
         ("old", "old log"), ("in a row", "log in a row"), ("", "statistics of the log")]


def group(s):
    return next(g for p, g in GROUP if s.startswith(p))


def write(name, head, rows):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)
    print(name, len(rows))


curves, prices, mixes, rivals, tests = [], [], [], [], []
for study, v in R["prices"].items():
    if "ways" not in v:
        continue
    sets = [("way " + w, "read", L) for w, L in v["ways"].items()] + [("way B", m, L) for m, L in v["measures"].items()] + [("way B, " + c, "read", L) for c, L in v["classes"].items()]
    for way, unit, L in sets:
        curves += [[study, way, unit, k, *c, *b, r] for k, c, b, r in zip(L["k"], L["curve"], L["beyond"], L["raw"])]
        prices += [[study, way, unit, s, group(s), x["setting"], *x["cost"], *x["beyond"], *x["worth"], L["k"][-1]] for s, x in L["sources"].items()]
    if "mix" in v:
        w = v["mix"]["worth_of_recipe"]
        mixes += [[study, k, *x["cost"], *x["alone"], *x["worth"], *w, x["sum"], x["larger"], x["counts"]] for k, x in v["mix"]["cases"].items()]
        rivals += [[study, k, q, *c] for k, x in v["mix"]["rivals"].items() for q, c in x.items()]
for study, v in R["prices"].items():
    if study.split(",")[0] in ("gbif", "stack") and "read" in v and isinstance(v["read"], dict):
        for unit, L in v.items():
            curves += [[study, "way B", unit, k, *c, *b, r] for k, c, b, r in zip(L["k"], L["curve"], L["beyond"], L["raw"])]
            prices += [[study, "way B", unit, s, group(s), x["setting"], *x["cost"], *x["beyond"], *x["worth"], L["k"][-1]] for s, x in L["sources"].items()]
write("answers.csv", ["study", "asked", "answers", "median_answers"], [[s, v["asked"], v["answers"], v["median_answers"]] for s, v in R["prices"].items() if "ways" in v])
for study, v in R["tests"].items():
    if study == "Holm":
        continue
    for t, x in ({"H4a": v} if study == "H4a" else v).items():
        for name, y in ({t: x} if isinstance(x, dict) and "value" in x else {f"{t}, {q}": z for q, z in x.items()} if isinstance(x, dict) else {}).items():
            tests.append(["both" if study == "H4a" else study, name, *y["value"], y["outcome"], y.get("p"), y.get("p_holm"), y.get("final")])
write("curves.csv", ["study", "way", "unit", "k", "cost", "low", "high", "beyond", "beyond_low", "beyond_high", "raw"], curves)
write("prices.csv", ["study", "way", "unit", "source", "group", "setting", "cost", "cost_low", "cost_high", "beyond", "beyond_low", "beyond_high", "worth", "worth_low", "worth_high", "largest_k"], prices)
write("mixes.csv", ["study", "k", "cost", "cost_low", "cost_high", "alone", "alone_low", "alone_high", "worth", "worth_low", "worth_high", "recipe_worth", "recipe_low", "recipe_high", "sum", "larger", "counts"], mixes)
write("rivals.csv", ["study", "k", "what", "beyond", "low", "high"], rivals)
write("tests.csv", ["study", "test", "value", "low", "high", "outcome", "p", "p_holm", "final"], tests)
if "recipes as users" in R["prices"]:
    U = R["prices"]["recipes as users"]
    write("recipes_as_users.csv", ["users", "recipe", "worth", "low", "high", "setting"], [[u, s, *x["worth"], x.get("setting", "")] for u, v in U.items() for s, x in v.items()])
if "seconds" in R["prices"]:
    U = R["prices"]["seconds"]
    write("seconds.csv", ["host", "layout", "seconds", "low", "high", "blocks", "runs"], [[h, n, *x["seconds"], x["blocks"], x["runs"]] for h, v in U.items() for n, x in v["layouts"].items()])
    write("seconds_fit.csv", ["host", "reads", "start", "per_request", "per_piece", "r2", "median_ratio"], [[h] + [v[c] for c in ("reads", "start", "per_request", "per_piece", "r2", "median_ratio")] for h, v in U.items()])
    write("seconds_worth.csv", ["host", "source", "worth", "low", "high"], [[h, n, *x] for h, v in U.items() for n, x in v["worth"].items()])
second = [[s, k, v["second mix"]["recipe"], *x["cost"], *x["worth"], *v["second mix"]["worth_of_recipe"], x["sum"], x["larger"]] for s, v in R["prices"].items() if "second mix" in v for k, x in v["second mix"]["cases"].items()]
if second:
    write("second_mix.csv", ["study", "k", "recipe", "cost", "cost_low", "cost_high", "worth", "worth_low", "worth_high", "recipe_worth", "recipe_low", "recipe_high", "sum", "larger"], second)
like = {s.split(",")[0]: v for s, v in R["prices"].items() if s.endswith(", likeness")}
if like:
    write("likeness.csv", ["log", "source", "cost", "frequencies", "answer_sizes", "confusion"], [[s, "; ".join(str(x) for x in n if x != ""), c, *z] for s, v in like.items() for n, c, *z in zip(v["names"], v["cost"], *v["scores"].values())])
    write("likeness_rank.csv", ["log", "score", "spearman", "sources"], [[s, k, x, v["sources"]] for s, v in like.items() for k, x in v["spearman"].items()])
