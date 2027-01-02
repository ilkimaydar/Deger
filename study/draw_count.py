#!/usr/bin/env python3
"""Counts again how many request numbers each of the two periods of the GBIF study asked for, from the sealed plan, with the drawing code of the package.
The result file of the run that drew and read the requests is not held any more; only its total (15,973 requests read, from the log of that run) and the frozen list of usable requests remain.
This program draws the same numbers again (same seed, same order as requests_gbif.py), takes out the frozen leave-out list, and counts. It reads nothing from the download service.
It needs plans/requests_1.json, the plan with the drawn request numbers, and the frozen list with those numbers. Neither is public: the repository holds the requests without their numbers.
So this program cannot run from the public files; it is here to show how results/checks/draw_count.json was made.
usage: python draw_count.py PACKAGE_DIR OUT.json"""
import hashlib, json, lzma, os, sys
import numpy as np

PKG, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, PKG)
from worth import gbif as B

sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
PLAN_FILE, FROZEN = os.path.join(PKG, "plans", "requests_1.json"), os.path.join(PKG, "facts", "requests_1.json.xz")
PLAN = json.load(open(PLAN_FILE))
assert not PLAN.get("series") and list(PLAN.get("keys", {})) == ["example"]
rng = np.random.default_rng(PLAN["seed"])
drawn = {}
for name, begin, end, k in PLAN["windows"]:
    W = B.numbers_of_window(PLAN["starts"], PLAN["borders"], begin, end)
    drawn[name] = B.draw_numbers(W, k, rng)
skip = set(PLAN["leave out"])
asked_for = {name: [k for k in keys if k not in skip] for name, keys in drawn.items()}
F = json.loads(lzma.open(FROZEN).read())
usable = {name: sum(r[0] == name for r in F["requests"]) for name in drawn}
outside = {name: sum(r[0] == name and r[1] not in set(asked_for[name]) for r in F["requests"]) for name in drawn}
out = dict(
    what="counted again from the sealed plan; not the result file of the run that drew the requests",
    plan_sha256=sha(PLAN_FILE), frozen_list_sha256=sha(FROZEN), numpy=np.__version__,
    drawn={k: len(v) for k, v in drawn.items()},
    left_out={k: len(drawn[k]) - len(asked_for[k]) for k in drawn},
    asked_for={k: len(v) for k, v in asked_for.items()},
    total_asked_for=sum(len(v) for v in asked_for.values()),
    usable=usable,
    usable_not_among_drawn=outside,
    share_usable_percent={k: 100 * usable[k] / len(asked_for[k]) for k in drawn},
    example_request_read=len(PLAN["keys"]["example"]),
    total_read=sum(len(v) for v in asked_for.values()) + len(PLAN["keys"]["example"]),
    runner_log_total=15973)
assert out["total_read"] == out["runner_log_total"], "the recount does not meet the log of the run"
json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps(out, indent=1))
