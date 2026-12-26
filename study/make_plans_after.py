#!/usr/bin/env python3
"""Plans that were added after the seal: every recipe and setting once more with 100 and with 10,000 instead of 1,000 made-up queries (first seed only, second way to build a layout);
and the mixtures of the second line of the second log, which the sealed plan left out because it named the pool of the first log.
usage: make_plans_after.py PLANS OUT"""
import json, os, sys

P, O = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worth import workloads as W

os.makedirs(O, exist_ok=True)
names = [["recipe", r, list(s), 0] for r, (f, S) in W.RECIPES.items() for s in S]
for log in ("gbif", "stack"):
    for made in (100, 10000):
        plan = dict(json.load(open(os.path.join(P, f"study_{log}.json"))), made=made, seeds=1, ways="B", only=names)
        json.dump(plan, open(os.path.join(O, f"{log}_{made}.json"), "w"), indent=1, sort_keys=True)
        print(log, made, len(names))
plan = json.load(open(os.path.join(P, "study_stack.json")))
plan["mix draws"] = {"logged with values": 24}
plan["second"]["names"] = [[n[0], n[1], ["records"], n[3]] if n[2] == "records" else n for n in plan["second"]["names"]]    # the sealed plan writes this setting without its brackets
json.dump(plan, open(os.path.join(O, "stack_mixes_with_values.json"), "w"), indent=1, sort_keys=True)
print("stack, mixtures with waiting queries")
