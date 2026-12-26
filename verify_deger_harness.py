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
    import lzma
    lists = [json.loads(lzma.open(os.path.join(study, "facts", f"requests_{i}.json.xz")).read())["requests"] for i in (1, 2)]
    check("the stored requests carry no number and no minute", all(q[1] == "" and q[3].endswith("T00:00") and q[4] is None for x in lists for q in x) and not re.search(r"\d{7}-\d{12}", json.dumps(lists)), f"{sum(map(len, lists)):,} boxes")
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
            if all(importlib.util.find_spec(x) for x in ("pyarrow", "sqlglot")):
                for t in ("engine", "workloads", "measure", "second", "seconds"):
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
