#!/usr/bin/env python3
"""Plans of the third log: which slices of the log are drawn, how the table is sampled, which layouts are learned.   usage: make_plans_sky.py PLANS SAMPLES OUT        SAMPLES: attribute sets of the service's sample queries"""
import json, os, sys

P, F, O = sys.argv[1:4]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worth import varied, workloads as W

os.makedirs(O, exist_ok=True)


def write(name, x):
    with open(os.path.join(O, name), "w") as f:
        json.dump(x, f, indent=1, sort_keys=True)
    print(name)


old, facts = json.load(open(os.path.join(P, "study_gbif.json"))), json.load(open(F))
write("queries.json", dict(seed=41005, pause=0.8, windows=[["asked", "2025-12-01", "2026-12-01", 800], ["logged", "2024-12-01", "2025-12-01", 800]]))
plan = {k: old[k] for k in ("made", "seeds", "shares", "widths", "mix recipe", "mix setting", "mix weight", "second mix", "largest share", "scale blocks", "scale draws", "scale records", "blocks", "records", "threads")}
plan.update(seed=41006, slices=500, keep=[0, 1410], ways="AB", queries=["facts/sky_queries.json.xz"], examples=facts["examples"], often=0.05, templates={"samples": facts["sets"]}, old=[], series=[], pools={"logged": ["logged", False], "all logged": ["logged", True]},
            asked={"asked": ["asked", "2025-12-01", 52, False, "logged"], "all asked": ["asked", "2025-12-01", 52, True, "all logged"]})
few, more, many = [1, 2, 3, 5, 10, 20, 30, 50, 100], [200, 300], [500, 1000, 2000]
fresh = {"logged": [[k, 48] for k in few] + [[k, 24] for k in more] + [[k, 12] for k in many], "all logged": [[k, 12] for k in few + more + many]}
recipes = lambda R, draws: [["recipe", r, list(s), e] for r, (f, S) in R.items() for s in S for e in range(draws)]
names = recipes(W.RECIPES, 3) + recipes({k: v for k, v in varied.RECIPES.items() if k.endswith("; 1 to 4 attributes")}, 3) + [["templates", "samples", x, e] for x in plan["shares"] for e in range(3)] + [["fresh", p, k, i] for p, L in fresh.items() for k, n in L for i in range(n)]
again = [["default order", "", "", 0], ["recipe", "windows on records", [0.01], 0], ["recipe", "windows anywhere", [0.1], 1], ["recipe", "Gaussian clusters; 1 to 4 attributes", [0.01], 0], ["templates", "samples", 0.0001, 0]] + [["fresh", "logged", k, 0] for k in (10, 100, 1000)]
plan.update({"fresh pools": {"logged": ["asked"], "all logged": ["all asked"]}, "table rate": 1.0, "log seeds": 1, "old draws": 0, "in a row": [], "mix k": [], "mix draws": {}, "rivals up to": 0, "fresh": dict(fresh, others=[]), "only": names, "second": {"run": "out/study", "threads": 5, "names": again}})
write("study.json", plan)
write("design.json", {"lines": {"asked": "logged", "all asked": "all logged"}, "main line": "asked", "H1 limit": 50})
print(len(names), "layouts to learn")
