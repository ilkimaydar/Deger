#!/usr/bin/env python3
"""Writes all plans of the study from the frozen facts: starts of the download service (starts.json), files of the snapshot (files.json) and keys that stay out (leave_out.json).
usage: make_plans.py FACTS PLANS"""
import json, os, sys

F, P = sys.argv[1], sys.argv[2]
os.makedirs(P, exist_ok=True)
load = lambda n: json.load(open(os.path.join(F, n)))
S, files = load("starts.json"), load("files.json")


def write(name, x):
    with open(os.path.join(P, name), "w") as f:
        json.dump(x, f, indent=1, sort_keys=True)
        f.write("\n")
    print(name)


# ---- drawing the requests: 35,500 numbers, at most eight questions a second
sample = {"rate": 8, "starts": S["starts"], "borders": S["borders"], "files": files["files"], "older_taxonomy": "https://hosted-datasets.gbif.org/datasets/backbone/current/simple.txt.gz",
          "species_question": "usageKey={key}&checklistKey=7ddf754f-d193-4cc9-b351-99906754a03b", "leave out": load("leave_out.json"), "seconds": 2700}
write("requests_1.json", dict(sample, seed=41001, windows=[["asked", "2025-12-01", "2026-12-01", 8000], ["logged", "2024-12-01", "2025-12-01", 8000]], keys={"example": ["NUMBER_OF_THE_EXAMPLE"]}))
write("requests_2.json", dict(sample, seed=41002, windows=[["before", "2023-12-01", "2024-12-01", 6500], ["three to five years", "2020-12-01", "2022-12-01", 5000], ["eight to nine years", "2016-12-01", "2017-12-01", 3000]],
                              series=[["in a row", "2024-12-01", "2025-12-01", 10, 500]]))
# ---- the study
few, more, many = [1, 2, 3, 5, 10, 20, 30, 50, 100], [200, 300], [500, 1000, 2000]
fresh = {"logged": [[k, 48] for k in few] + [[k, 24] for k in more] + [[k, 12] for k in many], "others": [[k, 24] for k in few + more] + [[k, 12] for k in many]}
both = {"seeds": 3, "log seeds": 12, "fresh": fresh, "largest share": 0.55, "made": 1000, "blocks": 2441, "records": 10_000_000, "ways": "ABC", "shares": [1e-6, 1e-5, 1e-4, 1e-3, 1e-2], "old draws": 12, "mix recipe": "windows on records", "mix setting": [0.01], "mix k": [5, 10, 20, 50, 100],
        "mix draws": {"logged": 48, "logged before": 24}, "mix weight": 20, "second mix": ["random pairs", ["records"], 10], "rivals up to": 20, "widths": [0.001, 0.01, 0.03, 0.1], "scale draws": 12, "scale blocks": 4, "scale records": 2_500_000, "written": "facts/written.json", "threads": 8,
        "users": [["windows anywhere", [0.1]], ["windows on records", [0.01]], ["log-uniform sides", [-3, -1]], ["records as corners", [0.05]], ["nine tenths on records", [0.05]], ["Gaussian clusters", [0.05]]], "users asked": 3000, "users fresh": [1, 3, 10, 30, 100, 300, 1000], "users draws": 8}
gbif = dict(both, seed=41003, files=files["files"], requests=["facts/requests_1.json.xz", "facts/requests_2.json.xz"], old=[100, 300, 1000])
gbif.update({"in a row": [100, 300], "series": ["in a row"], "series logs": ["asked"], "pools": {"logged": ["logged"], "logged before": ["before"], "one to two years": ["before"], "three to five years": ["three to five years"], "eight to nine years": ["eight to nine years"], "example": ["example"]},
             "asked": {"asked": ["asked", "2025-12-01", 52, "logged"], "asked before": ["logged", "2024-12-01", 52, "logged before"]}, "fresh pools": {"logged": ["asked"], "logged before": ["asked before"]},
             "older pools": {k: ["asked"] for k in ("one to two years", "three to five years", "eight to nine years")}, "example": {"pool": "example", "k": 1000, "draws": 12},
             "templates": {"manual": [["taxon"]] * 4 + [["lon", "lat"]] * 3 + [["date"]] * 2 + [["taxon", "lon", "lat"]]}})
gbif["seconds"] = {"piece": 100_000, "file bytes": 27_000_000, "connections": 16, "queries": 100, "fresh": [10, 30, 100], "orders": [], "limit": 1500, "files": files["timing"], "hosts": ["gbif-open-data-eu-central-1.s3.eu-central-1.amazonaws.com", "gbif-open-data-us-east-1.s3.us-east-1.amazonaws.com"]}
again = [["default order", "", "", 0]] + [["recipe", r, [0.01], e] for r in ("windows on records", "nine tenths on records") for e in range(3)] + [["made-up sets, real limits", "logged", "", e] for e in range(3)]
gbif["second"] = {"run": "out/sources", "threads": 5, "names": again + [["fresh", "logged", k, i] for k in (10, 30, 100, 1000) for i in range(4)] + [["old", "three to five years", 1000, i] for i in range(2)]}
write("study_gbif.json", gbif)
stack = dict(both, seed=41004, files=[f"https://datasets-documentation.s3.eu-west-3.amazonaws.com/stackoverflow/parquet/posts/{y}.parquet" for y in range(2008, 2021)], log="https://raw.githubusercontent.com/hirupert/sede/main/data/sede/train.jsonl",
             old=[100, 300], series=[], templates={"manual": [["posttypeid"]]})
stack.update({"log sha256": "a03a0cfc0dd04158cc98fd5467ad5b45e001455459f18a4b9e30caeedf333871", "in a row": [], "series logs": None, "pools": {"logged": [[2016, 2018], False], "logged with values": [[2016, 2018], True], "six or more years": [[2010, 2013], False]},
              "asked": {"asked": [[2019, 2020], False, "logged"], "asked with values": [[2019, 2020], True, "logged with values"]}, "fresh pools": {"logged": ["asked"], "logged with values": ["asked with values"]}, "older pools": {"six or more years": ["asked"]}, "example": {"k": 100, "draws": 12}})
stack["second"] = {"run": "out/sources", "threads": 5, "names": again + [["recipe", "random pairs", "records", e] for e in range(3)] + [["fresh", "logged", k, i] for k in (10, 30, 100, 300) for i in range(4)]}
write("study_stack.json", stack)
# ---- limits and choices of the evaluation
write("design.json", {"samples": 2000, "H1 limit": 50, "H3 pool": "three to five years", "H3 k": 1000, "H3 limit": 1.05, "H4 few": 20, "mix recipe": both["mix recipe"], "mix setting": both["mix setting"], "second mix": both["second mix"], "main log": {"gbif": "asked", "stack": "asked"},
                      "logs": {"gbif": {"asked": "logged", "asked before": "logged before"}, "stack": {"asked": "logged", "asked with values": "logged with values"}}})
