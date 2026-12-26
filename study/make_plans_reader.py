#!/usr/bin/env python3
"""Plans of the counts that were added after the sealed tests: ten draws of the recipes, recipes with varying sets of attributes, a coarser block, and small answers on the second log.
usage: make_plans_reader.py PLANS OUT"""
import json, os, sys

P, O = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worth import varied, workloads as W

os.makedirs(O, exist_ok=True)
plan = lambda log: json.load(open(os.path.join(P, f"study_{log}.json")))
nine = lambda draws: [["recipe", r, list(s), e] for r, (f, S) in W.RECIPES.items() for s in S for e in range(draws)]
other = lambda rule, draws: [["recipe", r, list(s), e] for r, (f, S) in varied.RECIPES.items() if r.endswith("; " + rule) for s in S for e in range(draws)]
curve = lambda most, few: [["fresh", "logged", k, i] for k in (1, 2, 3, 5, 10, 20, 30, 50, 100, 200, 300, 500, 1000, 2000) if k <= most for i in range(few if k <= 300 else 12)]

manual = [["templates", "manual", x, e] for x in (1e-6, 1e-5, 1e-4, 1e-3, 1e-2) for e in range(3)]


def write(name, p, **new):
    p.update(new)
    json.dump(p, open(os.path.join(O, name), "w"), indent=1, sort_keys=True)
    print(name, len(p["only"]), "layouts to learn")


one, two = "; 1 to 4 attributes", "; groups at random"
again = lambda *names: {"run": "", "threads": 5, "names": [["default order", "", "", 0]] + [["recipe", r, s, e] for r, s, e in names]}
some = [("fixed share of records" + one, [0.0001], 0), ("fixed volume" + one, [1e-4], 1), ("Gaussian clusters" + one, [0.01], 0), ("windows on records" + two, [0.01], 0)]
# C1 and C3, first log: all 35 settings with ten draws; the varying sets with ten and with three
s = again(("Gaussian clusters", [0.01], 3), ("windows on records", [0.01], 5), *some)
write("gbif_recipes.json", plan("gbif"), seeds=10, ways="B", only=nine(10) + other("1 to 4 attributes", 10) + other("groups at random", 3), second=dict(s, run="out/recipes"))
# C1 and, for small answers, the curve once more: second log
s = again(("fixed share of records", [0.0001], 0), *some)
s["names"] += [["fresh", "logged", k, 0] for k in (10, 100)]
write("stack_recipes.json", plan("stack"), seeds=10, ways="AB", only=nine(3) + other("1 to 4 attributes", 10) + other("groups at random", 3) + curve(500, 24) + manual, second=dict(s, run="out/stack"), **{"small answer": 0.1})
# C4, first log: blocks of a hundred thousand records
s = again(("Gaussian clusters", [0.01], 0), ("windows on records", [0.01], 0))
s["names"] += [["fresh", "logged", k, 0] for k in (10, 100, 1000)] + [["templates", "manual", 0.01, 0]]
write("gbif_coarse.json", plan("gbif"), blocks=100, ways="AB", only=nine(3) + curve(2000, 24) + manual + [["language model", "an open model", "", 0]], second=dict(s, run="out/coarse"))
