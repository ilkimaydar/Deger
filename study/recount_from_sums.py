"""Every price of the experiments once more, from the stored sums: what a later query reads under each layout, and how many logged queries lead to the same. Some seconds.
The sums (results/sums): records that the later queries read under one layout, added up for each week or month; rows.json names the layouts: what it was learned from, the setting, the size, the number of the draw.
Then the same for the counts that were added after the tests (results/tables/reader.csv) and for the third log (sky.csv, sky_after.csv, sky_after_counts.csv and sky_ways.csv of the same folder).
numpy opens the files; everything else is plain Python and shares no code with evaluate.py, evaluate_reader.py and evaluate_sky.py. The intervals come from random resamples: these programs make the same ones again (README.md).
Usage: python recount_from_sums.py [--quiet]"""
import collections
import csv
import json
import lzma
import math
import os
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = {"gbif": ("gbif_main", "gbif_before", "gbif_mixes", "gbif_more"), "stack": ("stack_main", "stack_waiting", "stack_mixes", "stack_more")}
READER = {"gbif": ("gbif_main", "gbif_before"), "stack": ("stack_main",), "recipes": ("reader_gbif",), "coarse": ("reader_coarse",), "small": ("reader_stack",)}      # what reader.csv was made from; a run that is not here yet has no line there
FROM_THE_LOG = ("real sets, made-up limits", "real sets, real widths", "made-up sets, real limits", "real sets, real limits", "made-up sets, made-up limits", "every group, real limits")


def load(*p):
    with open(os.path.join(HERE, *p), encoding="utf-8") as f:
        return json.load(f)


class Log:
    """all layouts of one log: name -> {number of the draw: row}; the first run that holds a layout counts"""

    def __init__(self, runs):
        self.at, self.meta, S = {}, None, []
        n = 0
        for r in runs:
            J, Z = load("results", "sums", r, "rows.json"), np.load(os.path.join(HERE, "results", "sums", r, "sums.npz"))
            self.meta = self.meta or J
            for i, row in enumerate(J["rows"]):
                kind, second, third, draw = row["name"]
                self.at.setdefault((kind, row["way"]), {}).setdefault((str(second), str(third)), {}).setdefault(int(draw), n + i)
            n += len(J["rows"])
            S.append({k: Z[k] for k in Z.files})
        self.S = {k: np.concatenate([s[k] for s in S]).astype(float).tolist() for k in S[0]}

    def cost(self, key, queries, rows):
        """mean over the draws of the mean cost of a later query"""
        return math.fsum(math.fsum(self.S[key][i]) for i in rows.values()) / len(rows) / queries

    def sources(self, pool, way):
        """what was priced: {name: {setting: rows}}"""
        out = {}
        for (r, s), v in self.at.get(("recipe", way), {}).items():
            out.setdefault("recipe: " + r, {})[s] = v
            out.setdefault("best recipe", {})[f"{r} {s}"] = v
        for kind in FROM_THE_LOG:
            for (p, s), v in self.at.get((kind, way), {}).items():
                if p in (pool, "None", ""):
                    out.setdefault(kind, {})[s or "one"] = v
        for kind in ("templates", "language model"):
            for (r, s), v in self.at.get((kind, way), {}).items():
                out.setdefault(f"{kind}: {r}", {})[s or "one"] = v
        for kind in ("old", "in a row"):
            for (p, k), v in self.at.get((kind, way), {}).items():
                out.setdefault(f"{kind}: {p}, {k}", {})["one"] = v
        for kind in ("default order", "median tree"):
            for v in self.at.get((kind, "none"), {}).values():
                out.setdefault(kind, {})["one"] = v
                out.setdefault("best without queries", {})[kind] = v
        for (r, _), v in self.at.get(("order", "none"), {}).items():
            out.setdefault("best of 60 orders", {})[r] = v
            out.setdefault("best without queries", {})[r] = v
        return out


def falling(v):
    """the falling curve closest to v: where it rises, neighbors get their common mean"""
    pool = []
    for y in v:
        pool.append((y, 1))
        while len(pool) > 1 and pool[-2][0] < pool[-1][0]:
            (b, m), (a, n) = pool.pop(), pool.pop()
            pool.append(((a * n + b * m) / (n + m), n + m))
    return [y for y, n in pool for _ in range(n)]


def worth(ks, curve, c):
    """so many logged queries lead to cost c; the curve is straight between the tested numbers on a logarithmic axis"""
    if c >= curve[0]:
        return 0.5                                                            # less than one query
    if c < curve[-1]:
        return 2 * ks[-1]                                                     # more than the largest number that was tried
    j = next(i for i, y in enumerate(curve) if y <= c)
    a, b = curve[j - 1], curve[j]
    return math.exp(math.log(ks[j - 1]) + (math.log(ks[j]) - math.log(ks[j - 1])) * (a - c) / (a - b))


def prices(L, asked, pool, way, unit):
    """{"curve", "raw", source: (cost, worth, setting)}"""
    cls = unit.split(", ", 1)[1] if ", " in unit else None
    n = sum(L.meta["periods"][asked] if cls is None else L.meta["classes"][asked][cls])
    key = f"{asked}|{unit}"
    fresh = {int(k): v for (p, k), v in L.at.get(("fresh", way), {}).items() if p == pool}
    ks = sorted(fresh)
    raw = [L.cost(key, n, fresh[k]) for k in ks]
    curve = falling(raw)
    out = {"k": ks, "curve": curve, "raw": raw}
    for name, S in L.sources(pool, way).items():
        if any(math.isnan(x) for v in S.values() for i in v.values() for x in L.S[key][i]):
            continue
        c, best = min(((L.cost(key, n, v), i, s) for i, (s, v) in enumerate(S.items())), key=lambda z: z[:2])[::2]
        out[name] = (c, worth(ks, curve, c), best)
    return out


class Judge:
    """some of the later queries of one log: whole periods, or one kind of them"""

    def __init__(self, L, asked, months=None, kind=None):
        n = L.meta["periods"][asked] if kind is None else L.meta["classes"][asked][kind]
        self.t = range(len(n)) if months is None else months
        self.S, self.n = L.S[f"{asked}|read" + (f", {kind}" if kind else "")], sum(n[t] for t in self.t)

    def cost(self, rows):
        return math.fsum(self.S[i][t] for i in rows for t in self.t) / len(rows) / self.n

    def curve(self, L, pool):
        fresh = {int(k): list(v.values()) for (p, k), v in L.at[("fresh", "B")].items() if p == pool}
        return sorted(fresh), falling([self.cost(fresh[k]) for k in sorted(fresh)])


def added(D):
    """every line of reader.csv once more: (name, stored cost, cost here, stored worth, worth here, is the setting the same)"""
    with open(os.path.join(HERE, "results", "tables", "reader.csv"), encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    L = {k: Log(v) for k, v in READER.items() if all(os.path.isdir(os.path.join(HERE, "results", "sums", r)) for r in v)}
    ONE, TWO = "; 1 to 4 attributes", "; groups at random"
    half = {"2019": range(12), "2020": range(12, 24)}
    year = {"gbif, last year": ("asked", "logged", "asked before"), "gbif, a year earlier": ("asked before", "logged before", "asked")}

    def settings(run, kind, ok=lambda name: True, first=None):
        """name and setting -> rows of its draws in order"""
        return {f"{a} {b}": [v[e] for e in sorted(v)][:first] for (a, b), v in L[run].at[(kind, "none" if "order" in kind else "B")].items() if ok(a)}

    def nine(name):
        return ";" not in name

    def group(run, what):
        """the settings among which a line chooses"""
        if what.endswith("general orders") or what == "general order":
            return settings(run, "order")
        plain = {"attribute sets of the manual": "templates", "language model": "language model", "Hilbert curve": "default order"}
        if what in plain:
            return settings(run, plain[what])
        if what.startswith("fixed recipe"):
            return {k: v for k, v in settings(run, "recipe").items() if k == f"{D['mix recipe']} {D['mix setting']}"}
        if "sets of 1 to 4 attributes" in what or "groups at random, three draws" in what:
            return settings(run, "recipe", lambda n: n.endswith(ONE if "1 to 4" in what else TWO))
        if ";" in what:
            return settings(run, "recipe", lambda n: n == what)
        return settings(run, "recipe", nine, 3 if "three draws" in what else None)
    for r in rows:
        count, log, what = r["count"], r["log"], r["what"]
        name, _, how = what.rpartition(", ")
        far = "1 to 4 attributes" in what or "groups at random" in what or count in ("C3", "C5") or log == "stack"      # lines that rest on the added runs
        if log in year:
            asked, pool, other = year[log]
            base, run = "gbif", "recipes" if far else "gbif"
            here, there, curve = Judge(L[run], asked), Judge(L[run], other), Judge(L[base], asked)
        elif log.startswith("stack, 20"):
            base, run, y = "stack", "small" if far else "stack", log[-4:]
            pool, o = "logged", next(x for x in half if x != y)
            here, there, curve = Judge(L[run], "asked", half[y]), Judge(L[run], "asked", half[o]), Judge(L[base], "asked", half[y])
        else:
            base, run = {"gbif, 100 blocks": ("coarse", "coarse"), "stack": ("stack", "small"), "stack, small answers": ("small", "small")}[log]
            pool, kind, there = "logged", "small answer" if "small" in log else None, None
            here, curve = Judge(L[run], "asked", None, kind), Judge(L[base], "asked", None, kind)
        ks, C = curve.curve(L[base], pool)
        if count == "C2":
            G = group(run, name)
            c = {k: here.cost(v) for k, v in G.items()}
            pick = min(c, key=lambda k: there.cost(G[k])) if how.startswith("chosen") else min(c, key=c.get)
            cost, word = (statistics.median(c.values()), f"of {len(c)}") if how == "the middle one" else (math.fsum(c.values()) / len(c), f"of {len(c)}") if how.startswith("one at random") else (c[pick], pick)
        else:
            c = {k: here.cost(v) for k, v in group(run, what).items()}
            word = min(c, key=c.get)
            cost = c[word]
        yield f"{count} {log}, {what}", float(r["cost"]), cost, float(r["worth"]), worth(ks, C, cost), word.strip() == r["setting"].strip()


def third():
    """every line of the third log once more, from its sums and its list of boxes: (name, [(stored, here), ...], is the setting the same)"""
    L, pool = Log(["sky"]), {"asked": "logged", "all asked": "all logged"}

    def settings(kind, ok=lambda name: True, way="B"):
        return {f"{a} {b}": list(v.values()) for (a, b), v in L.at[(kind, "none" if kind in ("order", "default order", "median tree") else way)].items() if ok(a)}
    recipe = settings("recipe", lambda a: ";" not in a)
    S = {"best recipe": recipe, "best recipe, 1 to 4 attributes at random": settings("recipe", lambda a: a.endswith("; 1 to 4 attributes")), "best general order": settings("order"), "attribute sets of the sample queries": settings("templates"), "Hilbert curve": settings("default order"), "k-d tree": settings("median tree")}
    S.update({"recipe: " + r: {k: v for k, v in recipe.items() if k.startswith(r + " [")} for r in {k.split(" [")[0] for k in recipe}})
    known = {}

    def part(asked, unit):
        """for some of the later queries: cost of a list of rows, numbers of logged queries, costs after them, falling curve, size of the answers"""
        if (asked, unit) not in known:
            n, kinds, a, X = L.meta["periods"][asked], L.meta["classes"][asked], L.meta["answers"][asked], None
            if unit == "box in the log":                                      # all later queries without those whose box is not in the log
                X = [[x - y for x, y in zip(p, q)] for p, q in zip(L.S[asked + "|read"], L.S[asked + "|read, box not logged"])]
                size, least = sum(n) - sum(kinds["box not logged"]), sum(a["all"]) - sum(a["box not logged"])
            else:
                kind = unit.split(", ", 1)[1] if ", " in unit else None
                X, size, least = L.S[f"{asked}|{unit}"], sum(kinds[kind] if kind else n), sum(a[kind or "all"])

            def cost(v):
                return math.fsum(math.fsum(X[i]) for i in v) / len(v) / size
            fresh = {int(k): list(v.values()) for (p, k), v in L.at[("fresh", "B")].items() if p == pool[asked]}
            ks = sorted(fresh)
            raw = [cost(fresh[k]) for k in ks]
            known[asked, unit] = cost, ks, raw, falling(raw), least / size
        return known[asked, unit]
    for name in ("sky.csv", "sky_after.csv"):
        with open(os.path.join(HERE, "results", "tables", name), encoding="utf-8", newline="") as f:
            lines = list(csv.DictReader(f))
        for r in lines:
            who, source, best = r["later queries"], r["source"], None
            asked, unit = (who, r["unit"]) if name == "sky.csv" else ("asked", "box in the log" if who == "box in the log" else "read")
            cost, ks, raw, curve, least = part(asked, unit)
            if source == "logged queries":
                c = raw[ks.index(int(r["setting"]))]
            elif source.startswith("best recipe over"):
                c = min(map(cost, recipe.values())) / min(map(cost, S["best general order"].values()))
            elif who in ("every recipe", "every order"):
                c = cost(recipe[source] if who == "every recipe" else next(v for k, v in {**S["best general order"], "Hilbert curve": S["Hilbert curve"][" "]}.items() if k.strip() == source))
            else:
                c, best = min((cost(v), k) for k, v in S[source].items())
            pairs = [(r["cost"], c)] + ([(r["worth"], worth(ks, curve, c))] if r["worth"] else []) + ([(r["beyond"], c - least)] if r.get("beyond") else [])
            yield f"third log, {who}, {unit}, {source}" + (f" {r['setting']}" if source == "logged queries" else ""), [(float(x), y) for x, y in pairs], best is None or any(cost(v) <= c * (1 + 1e-7) for k, v in S[source].items() if k.strip() == r["setting"].strip())      # two orders can read the same
    # the two other ways to learn a layout; costs that differ in the last digits alone are equal
    X, size = L.S["asked|read"], sum(L.meta["periods"]["asked"])

    def cost(v):
        return math.fsum(math.fsum(X[i]) for i in v) / len(v) / size
    with open(os.path.join(HERE, "results", "tables", "sky_ways.csv"), encoding="utf-8", newline="") as f:
        lines = list(csv.DictReader(f))
    for r in lines:
        fresh = {int(k): list(v.values()) for (p, k), v in L.at[("fresh", r["way"])].items() if p == "logged"}
        ks, among = sorted(fresh), settings("order") if r["source"] == "best general order" else settings("recipe", (lambda a: a.endswith("; 1 to 4 attributes")) if "1 to 4" in r["source"] else (lambda a: ";" not in a), r["way"])
        c = min(map(cost, among.values()))
        even = [k for k in ks if all(abs(cost([i]) - c) <= 1e-9 * c for q in ks if q >= k for i in fresh[q])]
        yield f"third log, way {r['way']}, {r['source']}", [(float(r["cost"]), c), (float(r["worth"]), worth(ks, falling([cost(fresh[k]) for k in ks]), c * (1 + 1e-9))), (float(r["same_from"] or 0), even[0] if even else 0)], cost(fresh[ks[-1]]) < cost(fresh[ks[0]]) and any(cost(v) <= c * (1 + 1e-7) for k, v in among.items() if k.strip() == r["setting"].strip())
    # what the boxes of the list limit
    with lzma.open(os.path.join(HERE, "facts", "sky_queries.json.xz")) as f:
        Q = json.loads(f.read())["queries"]
    names, place = {"ra", "dec", "run", "field", "camcol", "type", "clean", "u", "g", "r", "i", "z", "u-g", "g-r", "r-i", "i-z", "dered_r"}, {"ra", "dec", "run", "field", "camcol"}

    def key(box):
        return tuple((c, *(None if x is None else round(float(x), 5) for x in box[c])) for c in sorted(box))
    number = {w: collections.Counter(key(q[3]) for q in Q if q[0] == w) for w in ("asked", "logged")}
    often = {b for v in number.values() for b, n in v.items() if n > .05 * sum(v.values())}                      # the very frequent boxes, left out of the main line
    asked, logged = ([{c: v for c, v in q[3].items() if c in names} for q in Q if q[0] == w and key(q[3]) not in often and names & set(q[3])] for w in ("asked", "logged"))
    seen = {key(b) for b in logged}
    back, fresh = [b for b in asked if key(b) in seen], [b for b in asked if key(b) not in seen]
    far = [b for b in back if not place & set(b)]
    here = [len(asked), len(back), len({key(b) for b in back}), len(far), sum(set(b) <= {"type", "clean"} for b in far), sum(not set(b) <= {"type", "clean"} for b in far), sum(not place & set(b) for b in fresh), len(logged), sum(not place & set(b) for b in logged)]
    with open(os.path.join(HERE, "results", "tables", "sky_after_counts.csv"), encoding="utf-8", newline="") as f:
        lines = list(csv.DictReader(f))
    assert len(lines) == len(here)
    for r, n in zip(lines, here):
        yield f"third log, {r['measure']}", [(float(r["value"]), n)], True


def main():
    D, R, quiet, n, bad = load("plans", "design.json"), load("results", "results.json")["prices"], "--quiet" in sys.argv, 0, []

    def same(a, b):
        return abs(a - b) <= 5.1e-4 * abs(b) + 1e-9                          # stored with four digits

    def say(name, good, text):
        nonlocal n
        n += 1
        if not good:
            bad.append(name)
        if not quiet or not good:
            print("PASS" if good else "FAIL", name + ":", text)
    for log, runs in RUNS.items():
        L = Log(runs)
        for asked, pool in D["logs"][log].items():
            study = f"{log}, {asked}"
            old = R[study]
            say(study + ", records that a later query asks for", same(sum(L.meta["answers"][asked]["all"]) / sum(L.meta["periods"][asked]), old["answers"]), f"{old['answers']:.4g} blocks")
            lists = [("way " + w, w, "read", o) for w, o in old["ways"].items()] + [("way B, " + m, "B", m, o) for m, o in old["measures"].items()] + [("way B, " + c, "B", "read, " + c, o) for c, o in old["classes"].items()]
            for label, way, unit, o in lists:
                got = prices(L, asked, pool, way, unit)
                for i, k in enumerate(o["k"]):
                    say(f"{study}, {label}, {k} logged queries", got["k"] == o["k"] and same(got["curve"][i], o["curve"][i][0]) and same(got["raw"][i], o["raw"][i]), f"cost {o['curve'][i][0]}")
                for s, x in o["sources"].items():
                    c, w, best = got.get(s, (float("nan"), float("nan"), None))
                    say(f"{study}, {label}, {s}", same(c, x["cost"][0]) and same(w, x["worth"][0]) and best == x["setting"], f"cost {x['cost'][0]}, worth {x['worth'][0]}" + (f" here {c:.5g}, {w:.5g}, {best}" if not (same(c, x['cost'][0]) and same(w, x['worth'][0])) else ""))
    m = n
    for name, c0, c, w0, w, setting in added(D):
        good = same(c, c0) and same(w, w0) and setting
        say(name, good, f"cost {c0}, worth {w0}" + ("" if good else f" here {c:.5g}, {w:.5g}"))
    k = n
    for name, pairs, setting in third():
        say(name, setting and all(same(here, stored) for stored, here in pairs), ", ".join(f"{stored:g}" + ("" if same(here, stored) else f" here {here:.6g}") for stored, here in pairs))
    print(f"{n - len(bad)} of {n} agree: {m:,} prices and points of the plan, {k - m} counts made after the tests, {n - k} lines of the third log" + (": FAIL " + "; ".join(bad[:5]) if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
