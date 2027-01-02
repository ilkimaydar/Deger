#!/usr/bin/env python3
"""Checks the software: self test, tests with plain loops, sources, all prices again from the stored sums, tables and figure. A minute; with g++, scipy, pyarrow and sqlglot also the programs of the experiments (a minute more)."""
import csv
import filecmp
import importlib
import importlib.util
import json
import os
import pkgutil
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
DONE = []


def check(name, good, more=""):
    DONE.append(bool(good))
    print(f"{'PASS' if good else 'FAIL'}  {name} {more}", flush=True)


def run(*cmd, cwd=ROOT, **more):
    return subprocess.run([sys.executable, "-B", *cmd], cwd=cwd, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", **more))


def text(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def last(r):
    return (r.stdout.strip().split("\n") or [""])[-1] + (r.stdout[-900:] + r.stderr[-700:] if r.returncode else "")


def leaves(x):
    return sum(map(leaves, x.values())) if isinstance(x, dict) else 1


def rows(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8", newline="") as f:
        return [[number(x) for x in r] for r in csv.reader(f)]


def number(x):
    try:
        return float(x)
    except ValueError:
        return x


def alike(a, b):
    """equal, but for the last digit of a sum of floats, which differs between Python 3.10 and 3.12"""
    if isinstance(b, dict):
        return isinstance(a, dict) and a.keys() == b.keys() and all(alike(a[k], b[k]) for k in b)
    if isinstance(b, float) and isinstance(a, float):
        return a == b or abs(a - b) <= 1e-12 * abs(b)
    return a == b


def close(a, b):
    """equal, but for the last of the four digits with which the checks are stored"""
    if isinstance(b, dict):
        return isinstance(a, dict) and a.keys() == b.keys() and all(close(a[k], b[k]) for k in b)
    if isinstance(b, list):
        return isinstance(a, list) and len(a) == len(b) and all(map(close, a, b))
    if isinstance(b, float) and isinstance(a, (int, float)):
        return abs(a - b) <= max(2e-4, 1e-6 * abs(b))
    return a == b


def main():
    study = os.path.join(ROOT, "study")
    r = run("-m", "deger.selftest")
    check("self test", r.returncode == 0, last(r))
    r = run("-m", "pytest", "-q", "-p", "no:cacheprovider", "tests")
    check("the package against its definition in plain loops, and against the engine of the experiments", r.returncode == 0, last(r))
    r = run("sync_metadata.py", "--check")
    check("name, author, version and addresses are the same in all files", r.returncode == 0, last(r))
    import deger as package
    names = [m.name for m in pkgutil.walk_packages(package.__path__, "deger.") if not m.name.endswith(("selftest", "__main__"))]
    check("every module of the package can be loaded", all(importlib.import_module(n) for n in names), f"{len(names)} modules")
    r = run("recount_from_sums.py", "--quiet", cwd=study)
    check("our prices again from the stored sums, by a second program", r.returncode == 0, last(r))
    with tempfile.TemporaryDirectory() as d:
        for program, folder in (("robust.py", "checks"), ("robust_sealed_draws.py", "checks_sealed_draws")):
            r = run(program, "results/sums", ".", os.path.join(d, folder), cwd=study)
            names = sorted(f for f in os.listdir(os.path.join(ROOT, "study", "results", folder)) if f.startswith("r") and f.endswith(".json"))
            off = [f for f in names if not os.path.isfile(os.path.join(d, folder, f)) or not close(json.loads(text(d, folder, f)), json.loads(text("study", "results", folder, f)))]
            check(f"checks added after the results, made again: {program}", r.returncode == 0 and names and not off, f"{len(names)} files {off or 'equal'}" if r.returncode == 0 else last(r))
    import lzma
    lists = [json.loads(lzma.open(os.path.join(study, "facts", f"requests_{i}.json.xz")).read())["requests"] for i in (1, 2)]
    check("the stored requests carry no number and no minute", all(q[1] == "" and q[3].endswith("T00:00") and q[4] is None for x in lists for q in x) and not re.search(r"\d{7}-\d{12}", json.dumps(lists)), f"{sum(map(len, lists)):,} boxes")
    begin = {"asked": "2025-12-01T00:00", "logged": "2024-12-01T00:00"}
    boxes = json.loads(lzma.open(os.path.join(study, "facts", "sky_queries.json.xz")).read())["queries"]
    check("the stored queries of the third log are boxes alone: no time, no tool, no order of time", all(q[1] == begin[q[0]] and q[2] == "" and q[4] is None and len(q) == 5 for q in boxes) and boxes == sorted(boxes, key=lambda q: (q[0], json.dumps(q[3], sort_keys=True))), f"{len(boxes):,} boxes")
    with tempfile.TemporaryDirectory() as d:
        r = run("tables_from_results.py", d, cwd=study)
        here = sorted(f for f in os.listdir(d) if f.endswith(".csv"))
        off = [f for f in here if not filecmp.cmp(os.path.join(d, f), os.path.join(ROOT, "results_deger", "tables", f), shallow=False)]
        stored = [t["source"] for t in json.loads(text("results_deger", "tables", "tables.json"))]
        check("tables made again from the stored results equal the stored ones", r.returncode == 0 and here == sorted(stored) and not off, f"{len(here)} tables {off or ''}{r.stderr[-500:]}")
        r = run("export_deger_tables.py", "--out", d)
        check("printed tables equal the stored ones", r.returncode == 0 and text("results_deger", "tables", "tables.md") == open(os.path.join(d, "tables.md"), encoding="utf-8").read(), last(r))
        r = run("plot_deger_figures.py", "--out", d)
        check("figure", r.returncode == 0 and os.path.getsize(os.path.join(d, "worth.png")) > 20000, last(r))
        r, w = run("samples_after.py", os.path.join(d, "samples_after.csv"), cwd=study), run("second_count_samples.py", cwd=study)
        old, new = rows("study", "results", "tables", "samples_after.csv"), rows(d, "samples_after.csv") if r.returncode == 0 else []
        good = w.returncode == 0 and len(old) == len(new) and all(x == y or isinstance(x, float) and isinstance(y, float) and abs(x - y) <= 1.1e-3 for a, b in zip(old, new) for x, y in zip(a, b))      # numbers of samples whole, costs with three digits
        check("single samples of logged queries beside the best recipe, by the program that counted them and by other code", good, f"{len(old) - 1} lines equal" if good else last(r) + last(w))
        if shutil.which("g++") and importlib.util.find_spec("scipy"):
            S, env = "results/sums/", dict(PYTHONPATH=study, WORTH_ENGINE=os.path.join(d, "engine.so"))
            r = run("evaluate.py", "plans/design.json", os.path.join(d, "again"), "gbif=" + ",".join(S + x for x in ("gbif_main", "gbif_before", "gbif_mixes", "gbif_more")), "stack=" + ",".join(S + x for x in ("stack_main", "stack_waiting", "stack_mixes", "stack_more")), f"recipes={S}users", f"seconds={S}seconds/seconds.json", cwd=study, **env)
            with open(os.path.join(study, "results", "results.json"), encoding="utf-8") as f:
                old = json.load(f)
            new = {}
            if r.returncode == 0:
                with open(os.path.join(d, "again", "results.json"), encoding="utf-8") as f:
                    new = json.load(f)
            check("all intervals and tests again, by the program of the study", alike(new, old), f"{leaves(old):,} numbers equal" if alike(new, old) else last(r))
            more = [f"{k}={S}{x}" for k, x in (("recipes", "reader_gbif"), ("coarse", "reader_coarse"), ("stackrecipes", "reader_stack")) if os.path.isdir(os.path.join(study, S, x))]
            r = run("evaluate_reader.py", "plans/design.json", os.path.join(d, "after"), f"gbif={S}gbif_main,{S}gbif_before", f"stack={S}stack_main", *more, cwd=study, **env)
            old, new = rows("study", "results", "tables", "reader.csv"), rows(d, "after", "reader.csv") if r.returncode == 0 else []
            good = len(old) == len(new) and all(x == y or isinstance(x, float) and isinstance(y, float) and abs(x - y) <= 1.1e-3 * abs(y) for a, b in zip(old, new) for x, y in zip(a, b))      # stored with four digits
            check("the counts that were added after the tests, with their intervals, by the program that made them", good, f"{len(old) - 1} lines equal" if good else last(r))


            def equal(name, folder):
                old, new = rows("study", "results", "tables", name), rows(folder, name) if os.path.exists(os.path.join(folder, name)) else []
                return len(old) if len(old) == len(new) and all(len(a) == len(b) and all(x == y or isinstance(x, float) and isinstance(y, float) and abs(x - y) <= 1.1e-3 * abs(y) for x, y in zip(a, b)) for a, b in zip(old, new)) else 0
            r = run("evaluate_sky.py", "plans_sky/design.json", os.path.join(d, "sky"), S + "sky", cwd=study, **env)
            n = equal("sky.csv", os.path.join(d, "sky"))
            check("the third log: its planned test and every worth, with their intervals, by the program of its plan", r.returncode == 0 and n and '"outcome": "open"' in text("study", "results", "sky.json") and '"outcome": "open"' in r.stdout, f"{n - 1} lines equal, the test is open" if n else last(r))
            r = run("sky_after.py", S + "sky", "results/tables/sky.csv", os.path.join(d, "sky_after.csv"), cwd=study, **env)
            w = run("sky_ways.py", S + "sky", "results/tables/sky.csv", os.path.join(d, "sky_ways.csv"), cwd=study, **env)
            n = [equal(f, d) for f in ("sky_after.csv", "sky_after_counts.csv", "sky_ways.csv")]
            check("the third log: what was counted after its result", r.returncode == w.returncode == 0 and all(n), f"{sum(n) - 3} lines equal" if all(n) else last(r) + last(w))
            r = run("recount_sky.py", "plans_sky/design.json", "results/tables/sky.csv", S + "sky", cwd=study, **env)
            check("the third log: the main numbers by other code", r.returncode == 0, last(r))
            if all(importlib.util.find_spec(x) for x in ("pyarrow", "sqlglot")):
                for t in ("engine", "workloads", "measure", "second", "seconds", "sky", "sky_chain"):
                    r = run(f"tests/test_{t}.py", cwd=study, **env)
                    check(f"programs of the experiments: {t}", r.returncode == 0, last(r)[:900])
            else:
                print("left out: the tests of the programs of the experiments (pip install pyarrow sqlglot==25.20.2)")
        else:
            print("left out: the programs of the experiments (they need g++ and scipy)")
    print(f"{sum(DONE)} of {len(DONE)} checks passed")
    return 0 if all(DONE) else 1


if __name__ == "__main__":
    sys.exit(main())
