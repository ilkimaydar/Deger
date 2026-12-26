#!/usr/bin/env python3
"""Main numbers once more, by other code than evaluate.py: plain loops over the resamples, the falling curve from scipy, the worth from a fine grid of k, other random numbers.
usage: recount.py design.json results.json gbif=DIR[,DIR] stack=DIR[,DIR]        prints both values side by side; exit code 1 if an observed value differs by more than 0.2 percent"""
import json, sys
import numpy as np
from scipy.optimize import isotonic_regression

D, R, N = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), 1000
bad = 0


def worth(ks, cost, c):
    grid = np.exp(np.linspace(0, np.log(ks[-1]), 200001))
    y = np.interp(np.log(grid), np.log(ks), isotonic_regression(cost, increasing=False).x)
    if c >= y[0]:
        return 0.5
    return float(grid[np.argmax(y <= c)]) if y[-1] <= c else 2.0 * ks[-1]


def show(name, values, stored):
    global bad
    lo, hi = np.percentile(values[1:], [2.5, 97.5])
    ok = abs(values[0] - stored[0]) <= 2e-3 * max(1, abs(stored[0]))
    bad += not ok
    print(f"{'same ' if ok else 'OTHER'} {name:62s} here {values[0]:9.4g} [{lo:.4g}, {hi:.4g}]   stored {stored[0]:9.4g} [{stored[1]:.4g}, {stored[2]:.4g}]")


for part in sys.argv[3:]:
    log, dirs = part.split("=")
    for asked, pool in D["logs"][log].items():
        layouts, queries = {}, None                                  # {(kind, second, third): {draw or seed: costs per period}}
        for d in dirs.split(","):
            J, Z = json.load(open(d + "/rows.json")), np.load(d + "/sums.npz")
            if asked not in J["periods"]:
                continue
            queries, S = np.array(J["periods"][asked], float), Z[asked + "|read"]
            for i, r in enumerate(J["rows"]):
                if r["way"] in ("B", "none") and not np.isnan(S[i]).any():
                    a, b, c, e = r["name"]
                    layouts.setdefault((a, json.dumps(b), json.dumps(c)), {}).setdefault(int(e), S[i].astype(float))
        X = {k: np.array([v[e] for e in sorted(v)]) for k, v in layouts.items()}
        fresh = {json.loads(k[2]): v for k, v in X.items() if k[0] == "fresh" and k[1] == json.dumps(pool)}
        if not fresh:
            continue
        g, ks, name = np.random.default_rng(77), sorted(fresh), f"{log}, {asked}"
        plain = {k: v for k, v in X.items() if k[0] in ("default order", "median tree", "order")}
        recipes = {k: v for k, v in X.items() if k[0] == "recipe"}
        of = lambda kind: {k: v for k, v in X.items() if k[0] == kind and k[1] in ('""', "null", json.dumps(pool))}
        limits, sets = of("made-up sets, real limits"), of("real sets, made-up limits")
        one = ("recipe", json.dumps(D["mix recipe"]), json.dumps(D["mix setting"]))
        mixes = {json.loads(k[2]): v for k, v in X.items() if k[0] == "mix" and k[1] == json.dumps(pool)}
        moved = {json.loads(k[2]): v for k, v in X.items() if k[0] == "moved shapes" and k[1] == json.dumps(pool)}
        wide = {}
        for k, v in X.items():
            if k[0].startswith("widened by") and k[1] == json.dumps(pool):
                wide.setdefault(k[0], {})[json.loads(k[2])] = v
        old, few = X.get(("old", json.dumps(D["H3 pool"]), json.dumps(D["H3 k"]))), [k for k in sorted(mixes) if k <= D["H4 few"]]
        out = {}
        for t in range(N + 1):
            week = np.arange(len(queries)) if t == 0 else g.integers(0, len(queries), len(queries))
            n = queries[week].sum()
            draws = {}

            def mean(v, tag=None):
                """mean cost over the seeds; the same tag gives the same seeds"""
                if tag is None or tag not in draws:
                    i = np.arange(len(v)) if t == 0 else g.integers(0, len(v), len(v))
                    draws[tag] = i
                else:
                    i = draws[tag]
                return v[i][:, week].sum() / n / len(v)
            curve = [mean(fresh[k], (len(fresh[k]), k)) for k in ks]
            put = lambda key, x: out.setdefault(key, []).append(x)
            r = min(mean(v) for v in recipes.values())
            p = min(mean(v) for v in plain.values())
            put(("H1",), worth(ks, curve, r))
            put(("recipe over the best layout without queries",), r / p)
            put(("H2",), min(mean(v) for v in limits.values()) / min(mean(v) for v in sets.values()))
            if old is not None and log == "gbif" and D["H3 k"] in fresh:
                put(("H3",), mean(old) / mean(fresh[D["H3 k"]], (len(fresh[D["H3 k"]]), D["H3 k"])))
            if few:
                m = np.mean([mean(mixes[k], (len(mixes[k]), k)) for k in few])
                put(("H4b", "the real queries alone"), m / np.mean([mean(fresh[k][:len(mixes[k])], (len(mixes[k]), k)) for k in few]))
                if wide:
                    put(("H4b", "widened real queries"), m / min(np.mean([mean(v[k], (len(mixes[k]), k)) for k in few]) for v in wide.values()))
                if moved:
                    put(("H4b", "moved shapes"), m / np.mean([mean(moved[k], (len(mixes[k]), k)) for k in few]))
                w = worth(ks, curve, mean(X[one]))
                put(("recipe of the mix",), w)
                for k in sorted(mixes):
                    put(("mix", k), worth(ks, curve, mean(mixes[k], (len(mixes[k]), k))))
        T = R["tests"][name]
        for key, v in out.items():
            if key[0] == "mix":
                s = R["prices"][name]["mix"]["cases"][str(key[1])]["worth"]
            elif key[0] == "recipe of the mix":
                s = R["prices"][name]["mix"]["worth_of_recipe"]
            else:
                s = (T[key[0]][key[1]] if len(key) > 1 else T[key[0]])["value"]
            show(name + ": " + ", ".join(map(str, key)), v, s)
print("all observed values agree" if not bad else f"{bad} observed values differ")
sys.exit(bool(bad))
