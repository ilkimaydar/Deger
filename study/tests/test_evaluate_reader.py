"""The evaluation of the added counts on made-up rows with known worths: a curve that falls by 10 for every factor of ten, recipes and orders at known heights, another best setting in each year."""
import csv, json, os, subprocess, sys, tempfile
import numpy as np
from worth import varied, workloads as W

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIGH = lambda k: 100 - 10 * np.log10(k)                              # cost of k logged queries


def write(d, rows, periods, classes, cost, seed=0):
    """rows: (name, way); cost(name, way, log, class) -> mean cost per query"""
    g, S = np.random.default_rng(seed), {}
    for log, n in periods.items():
        for c in [None] + list(classes.get(log, {})):
            m = np.array(n if c is None else classes[log][c], float)
            S[f"{log}|read" + (f", {c}" if c else "")] = np.array([m * cost(n_, w, log, c) * (1 + 0.02 * np.sin(np.arange(len(m)))) for n_, w in rows], np.float32)
    os.makedirs(d)
    np.savez(d + "/sums.npz", **S)
    json.dump(dict(rows=[dict(name=n, way=w) for n, w in rows], complete=True, periods=periods, classes=classes, answers={l: {"all": [0.0] * len(n), **{c: [0.0] * len(n) for c in classes.get(l, {})}} for l, n in periods.items()}), open(d + "/rows.json", "w"))


def test_numbers():
    tmp = tempfile.mkdtemp()
    ks = [1, 3, 10, 30, 100]
    fresh = [(["fresh", p, k, i], "B") for p in ("logged", "logged before") for k in ks for i in range(6)]
    nine = lambda e: [(["recipe", r, list(s), i], "B") for r, (f, S) in W.RECIPES.items() for s in S for i in range(e)]
    vary = lambda e: [(["recipe", r, list(s), i], "B") for r, (f, S) in varied.RECIPES.items() for s in S for i in range(e if "1 to 4" in r else 3)]
    orders = [(["order", f"o{i}", "", 0], "none") for i in range(5)] + [(["default order", "", "", 0], "none")]
    more = [(["templates", "manual", 0.01, i], "B") for i in range(3)] + [(["language model", "an open model", "", 0], "B")]

    def cost(n, way, log, c):
        up = 0 if c is None else 50
        if n[0] == "fresh":
            return up + HIGH(n[2])
        if n[0] == "recipe":
            if n[1].endswith("1 to 4 attributes"):
                return up + (HIGH(30) if n[1:3] == ["fixed volume; 1 to 4 attributes", [1e-4]] else 99)
            if n[1:3] == ["Gaussian clusters", [0.01]]:
                return up + (HIGH(10) if log == "asked" else HIGH(3))
            if n[1:3] == ["windows on records", [0.01]]:
                return up + (HIGH(3) if log == "asked" else HIGH(10))
            return up + 98
        if n[0] == "order":
            return up + dict(o0=HIGH(60), o1=HIGH(10), o2=HIGH(3), o3=99, o4=120)[n[1]]
        return up + 99.5
    two = dict(asked=[50] * 52, **{"asked before": [40] * 52})
    write(tmp + "/g", fresh + nine(3) + orders, two, {}, cost)
    write(tmp + "/r", nine(10) + vary(10), two, {}, cost)
    write(tmp + "/c", [f for f in fresh if f[0][1] == "logged"] + nine(3) + orders + more, two, {}, cost)
    months, small = dict(asked=[30] * 24), dict(asked={"small answer": [6] * 24})
    write(tmp + "/s", fresh + nine(3) + orders, months, {}, cost)
    write(tmp + "/t", fresh + nine(3) + vary(10) + orders + more, months, small, cost)
    json.dump({"samples": 200, "mix recipe": "windows on records", "mix setting": [0.01]}, open(tmp + "/design.json", "w"))
    r = subprocess.run([sys.executable, "-B", "evaluate_reader.py", tmp + "/design.json", tmp + "/out", f"gbif={tmp}/g", f"stack={tmp}/s", f"recipes={tmp}/r", f"coarse={tmp}/c", f"stackrecipes={tmp}/t"], cwd=HERE, env=dict(os.environ, PYTHONPATH=HERE + os.pathsep + os.environ.get("PYTHONPATH", "")), capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-2500:]
    T = {(x["count"], x["log"], x["what"]): x for x in csv.DictReader(open(tmp + "/out/reader.csv"))}
    w = lambda *k: float(T[k]["worth"])
    near = lambda a, b: abs(a - b) <= 0.02 * b
    assert "largest difference of a weekly sum: 0.0" in r.stdout
    assert near(w("C2", "gbif, last year", "recipe, with hindsight"), 10) and near(w("C2", "gbif, last year", "recipe, chosen on the other year"), 3)
    assert near(w("C2", "gbif, a year earlier", "recipe, with hindsight"), 10) and near(w("C2", "gbif, a year earlier", "recipe, chosen on the other year"), 3)
    assert near(w("C2", "gbif, last year", "general order, the middle one"), 3) and near(w("C2", "stack, 2020", "general order, chosen on 2019"), 60)
    assert near(w("C3", "gbif, last year", "best of nine recipes, ten draws"), 10) and near(w("C3", "gbif, last year", "fixed recipe, ten draws"), 3)
    assert near(w("C1", "gbif, last year", "best recipe, sets of 1 to 4 attributes, ten draws"), 30) and near(w("C1", "stack", "best recipe, sets of 1 to 4 attributes, ten draws"), 30)
    assert T["C1", "stack", "best recipe, sets of 1 to 4 attributes, ten draws"]["setting"] == "fixed volume; 1 to 4 attributes [0.0001]"
    assert near(w("C4", "gbif, 100 blocks", "best of nine recipes, three draws"), 10) and near(w("C5", "stack, small answers", "best of nine recipes, three draws"), 10)
    lo, hi = (float(T["C1", "stack", "best recipe, sets of 1 to 4 attributes, ten draws"][c]) for c in ("worth_low", "worth_high"))
    assert lo <= 30.6 and hi >= 29.4


if __name__ == "__main__":
    test_numbers()
    print("PASS test_numbers", flush=True)
