#!/usr/bin/env python3
"""Reads the counted rows and gives worths, intervals and outcomes of the hypotheses.
usage: evaluate.py design.json OUT gbif=DIR[,DIR...] stack=DIR[,DIR...] [recipes=DIR] [seconds=FILE]        design.json: limits and choices that were fixed before the runs"""
import json, os, sys
import numpy as np
from worth import measure as M

DESIGN, OUT = json.load(open(sys.argv[1])), sys.argv[2]
os.makedirs(OUT, exist_ok=True)
SAMPLES = DESIGN["samples"]


class Rows:
    """rows of one or more runs of the same study, by name"""

    def __init__(self, dirs):
        self.rows, self.dirs, S = [], dirs, []
        for d in dirs:
            R, Z = json.load(open(os.path.join(d, "rows.json"))), np.load(os.path.join(d, "sums.npz"))
            if not R["complete"]:
                print("INCOMPLETE:", d)
            S.append({k: Z[k].astype(float) for k in Z.files})
            self.rows += R["rows"]
            self.meta = getattr(self, "meta", R)
            assert R["periods"] == self.meta["periods"], d
        self.S = {k: np.concatenate([s[k] for s in S]) for k in S[0]}

    def group(self, kind, way="B"):
        """{(second, third part of the name): {seed or draw: row}}"""
        out = {}
        for i, r in enumerate(self.rows):
            if r["name"][0] == kind and r["way"] == way:
                out.setdefault((str(r["name"][1]), str(r["name"][2])), {}).setdefault(int(r["name"][3]), i)
        return {k: [v[e] for e in sorted(v)] for k, v in out.items()}

    def study(self, log, pool, measure="read", way="B", seed=1, tag=""):
        fresh = {int(k[1]): v for k, v in self.group("fresh" + tag, way).items() if k[0] == pool}
        key = f"{log}|{measure}"
        cls = measure.split(", ", 1)[1] if ", " in measure else None
        n = np.array(self.meta["periods"][log] if cls is None else self.meta["classes"][log][cls], float)
        a = self.meta["answers"][log][cls or "all"] if measure.startswith("read") and log in self.meta["answers"] else None
        z = M.Study(self.S[key], n, fresh, {}, SAMPLES, seed, a)
        S = z.sources
        for (r, s), v in self.group("recipe" + tag, way).items():
            S.setdefault("recipe: " + r, {})[s] = v
            S.setdefault("best recipe", {})[r + " " + s] = v
        for kind in ("real sets, made-up limits", "real sets, real widths", "made-up sets, real limits", "real sets, real limits", "made-up sets, made-up limits", "every group, real limits"):
            for (p, s), v in self.group(kind, way).items():
                if p in (pool, "None", ""):
                    S.setdefault(kind, {})[s or "one"] = v
        for kind in ("templates", "language model"):
            for (r, s), v in self.group(kind, way).items():
                S.setdefault(f"{kind}: {r}", {})[s or "one"] = v
        for kind in ("old", "in a row"):
            for (p, k), v in self.group(kind, way).items():
                S.setdefault(f"{kind}: {p}, {k}", {})["one"] = v
        for kind in ("default order" + tag, "median tree" + tag):
            for (r, s), v in self.group(kind, "none").items():
                S.setdefault(kind.split(",")[0], {})["one"] = v
                S.setdefault("best without queries", {})[kind.split(",")[0]] = v
        if not tag:
            for (r, s), v in self.group("order", "none").items():
                S.setdefault("best of 60 orders", {})[r] = v
                S.setdefault("best without queries", {})[r] = v
        z.sources = {k: v for k, v in S.items() if not np.isnan(z.C[0][[i for r in v.values() for i in r]]).any()}
        return z


def r3(v):
    return [float(f"{x:.4g}") for x in v]


def price_list(z):
    """cost and worth of every source with its best setting"""
    out = {}
    for s in z.sources:
        c, best = z.cost(s)
        out[s] = dict(cost=r3(M.interval(c)), beyond=r3(M.interval(c - z.floor)), worth=r3(M.interval(z.worths(c))), setting=best)
    return dict(k=z.ks, curve=[r3(M.interval(z.curve()[:, i])) for i in range(len(z.ks))], beyond=[r3(M.interval(z.curve()[:, i] - z.floor)) for i in range(len(z.ks))], raw=r3([z.C[0][z.fresh[k]].mean() for k in z.ks]), sources=out)


def recipes_as_users(rows):
    """what each recipe is worth to the users of another one: {users: {recipe: worth with interval}} and the best of the others"""
    tag, out = ", users are recipes", {}
    for u in rows.meta["periods"]:
        z = rows.study(u, u, tag=tag)
        z.sources["best of the others"] = {f"{r} {s}": v for (r, s), v in rows.group("recipe" + tag).items() if r != u}
        out[u] = {s: dict(worth=r3(M.interval(z.worths(z.cost(s)[0]))), setting=z.cost(s)[1]) for s in z.sources if s.startswith("recipe: ") or s == "best of the others"}
        out[u]["default order"] = dict(worth=r3(M.interval(z.worths(z.cost("default order")[0]))))
    return out


def likeness(path, rows, log, pool):
    """rank correlation of three scores with the worth, over the sources that contain nothing from the log"""
    from scipy.stats import spearmanr
    J, z = json.load(open(path)), rows.study(log, pool)
    cost, names, X = [], [], {k: [] for k in ("frequencies", "answer_sizes", "confusion")}
    for r in J["rows"]:
        i = next((i for i, q in enumerate(rows.rows) if q["way"] == "B" and q["name"] == r["name"]), None)
        if i is not None and r["confusion"] == r["confusion"]:
            cost.append(z.C[0][i])
            names.append(r["name"][:3])
            for k in X:
                X[k].append(r[k])
    return dict(sources=len(cost), spearman={k: round(float(spearmanr(v, -np.array(cost)).statistic), 3) for k, v in X.items()}, cost=r3(cost), scores={k: r3(v) for k, v in X.items()}, names=names, answers_of_the_log=J["answers_of_the_log"])


def seconds(path, rows, log, pool):
    """measured seconds per layout; a straight fit of seconds on requests and pieces; and worths in seconds from the fit"""
    from scipy.optimize import nnls
    J, out = json.load(open(path)), {}
    g = np.random.default_rng(3)
    for h, host in enumerate(J["plan"]["hosts"]):
        t = [x for x in J["times"] if x[0] == h and x[5] > 0]
        if len(t) < 50:
            continue
        sec, req, pcs = np.array([x[3] for x in t]), np.array([x[4] for x in t], float), np.array([x[5] / J["plan"]["piece"] for x in t])
        X = np.stack([np.ones(len(t)), req, pcs], 1)
        a, b, c = nnls(X, sec)[0]
        fit = X @ [a, b, c]
        Q, names = len(J["picked"]), list(J["layouts"])
        M_ = np.zeros((len(names), Q))                               # requests that read nothing take no time
        for x in t:
            M_[names.index(x[1]), x[2]] = x[3]
        W = np.vstack([np.ones(Q), np.stack([np.bincount(g.integers(0, Q, Q), minlength=Q) for _ in range(SAMPLES)])])
        C = (M_ @ W.T / W.sum(1)).T
        z = rows.study(log, pool, "blocks")
        z.S = b * rows.S[f"{log}|runs"] + c * rows.S[f"{log}|blocks"]
        z.C, z._curve = (z.S @ z.W.T / (z.W @ z.n)).T, None
        del z._curve
        out[host] = dict(reads=len(t), start=float(a), per_request=float(b), per_piece=float(c), r2=float(1 - ((sec - fit) ** 2).sum() / ((sec - sec.mean()) ** 2).sum()), median_ratio=float(np.median(sec / fit)),
                         layouts={n: dict(seconds=r3(M.interval(C[:, i])), blocks=J["layouts"][n]["mean_blocks"], runs=J["layouts"][n]["mean_runs"]) for i, n in enumerate(names)},
                         worth={q: r3(M.interval(z.worths(z.cost(q)[0]))) for q in ("best recipe", "recipe: " + DESIGN["mix recipe"], "best without queries", "real sets, real limits") if q in z.sources}, curve=[r3(M.interval(z.curve()[:, i])) for i in range(len(z.ks))])
    return out


def main(studies, extra):
    R, H, P = {}, {}, {}
    for log, rows in studies.items():
        for asked, pool in DESIGN["logs"][log].items():
            if asked not in rows.meta["periods"] or not any(k[0] == pool for k in rows.group("fresh")):
                continue
            name = f"{log}, {asked}"
            size = rows.meta["answers"][asked]
            R[name] = dict(answers=sum(size["all"]) / sum(rows.meta["periods"][asked]), median_answers=size["median"], asked=int(sum(rows.meta["periods"][asked])), periods=int(np.count_nonzero(rows.meta["periods"][asked])), ways={}, measures={}, classes={})
            for way in "ABC":
                if rows.group("fresh", way):
                    R[name]["ways"][way] = price_list(rows.study(asked, pool, "read", way))
            for m in ("blocks", "runs"):
                R[name]["measures"][m] = price_list(rows.study(asked, pool, m))
            for c in rows.meta["classes"][asked]:
                if sum(rows.meta["classes"][asked][c]) >= 100:
                    R[name]["classes"][c] = dict(price_list(rows.study(asked, pool, "read, " + c)), asked=int(sum(rows.meta["classes"][asked][c])), answers=sum(size[c]) / sum(rows.meta["classes"][asked][c]))
            z = rows.study(asked, pool)
            first = asked == DESIGN["main log"][log]
            tests = {}
            best, setting = z.cost("best recipe")
            w = z.worths(best)
            tests["H1"] = dict(value=r3(M.interval(w)), outcome=M.verdict(w, DESIGN["H1 limit"]), p=M.p_value(w, DESIGN["H1 limit"]), setting=setting)
            plain, order = z.cost("best without queries")
            tests["recipe over the best layout without queries"] = dict(value=r3(M.interval(best / plain)), outcome=M.verdict(best / plain, 1), order=order)
            a, b = z.cost("made-up sets, real limits")[0], z.cost("real sets, made-up limits")[0]
            tests["H2"] = dict(value=r3(M.interval(a / b)), outcome=M.verdict(a / b, 1), p=M.p_value(a / b, 1))
            old = f"old: {DESIGN['H3 pool']}, {DESIGN['H3 k']}"
            if log == "gbif" and old in z.sources and DESIGN["H3 k"] in z.fresh:
                q = z.cost(old)[0] / z.mean(z.fresh[DESIGN["H3 k"]], ("k", len(z.fresh[DESIGN["H3 k"]]), DESIGN["H3 k"]))
                tests["H3"] = dict(value=r3(M.interval(q)), outcome=M.verdict(q, DESIGN["H3 limit"], "above"), p=M.p_value(q, DESIGN["H3 limit"]))
            mix = {int(k[1]): v for k, v in rows.group("mix").items() if k[0] == pool}
            if mix:
                rec = z.sources["recipe: " + DESIGN["mix recipe"]][str(DESIGN["mix setting"])]
                w0 = z.worths(z.mean(rec, ("s", "mix recipe", "one")))
                R[name]["mix"], err = dict(worth_of_recipe=r3(M.interval(w0)), cases={}), []
                wide = {}
                for g in {r["name"][0] for r in rows.rows if str(r["name"][0]).startswith("widened by")}:
                    for k, v in rows.group(g).items():
                        if k[0] == pool:
                            wide.setdefault(int(k[1]), {})[g] = v
                moved = {int(k[1]): v for k, v in rows.group("moved shapes").items() if k[0] == pool}
                C = {}
                for k in sorted(mix):
                    same = ("k", len(mix[k]), k)                     # the same real queries as in the curve, so the same draws in every resample
                    c, alone = z.mean(mix[k], same), z.mean(z.fresh[k][:len(mix[k])], same)
                    wm = z.worths(c)
                    e = np.abs(np.log(wm / (k + w0))) - np.abs(np.log(wm / np.maximum(k, w0)))
                    near = min(k, w0[0]) >= max(k, w0[0]) / 3
                    R[name]["mix"]["cases"][k] = dict(cost=r3(M.interval(c)), alone=r3(M.interval(alone)), worth=r3(M.interval(wm)), sum=round(k + float(w0[0]), 1), larger=round(max(k, float(w0[0])), 1), counts=bool(near))
                    if near:
                        err.append((np.abs(np.log(wm / (k + w0))), np.abs(np.log(wm / np.maximum(k, w0))), e))
                    C[k] = dict(mix=c, alone=alone)
                    if k in wide:
                        V = np.stack([z.mean(v, same) for v in wide[k].values()], 1)
                        C[k].update(widened=V, names=list(wide[k]))
                    if k in moved:
                        C[k]["moved"] = z.mean(moved[k], same)
                R[name]["mix"]["errors"] = [[float(a[0]), float(b[0])] for a, b, _ in err]
                P[name] = err
                two = {int(k[1]): v for k, v in rows.group("second mix").items() if k[0] == pool}
                if two:
                    r2, s2, _ = DESIGN["second mix"]
                    w2 = z.worths(z.mean(z.sources["recipe: " + r2][str(s2)], ("s", "second recipe", "one")))
                    R[name]["second mix"] = dict(recipe=r2, worth_of_recipe=r3(M.interval(w2)), cases={k: dict(cost=r3(M.interval(z.mean(v, ("k", len(v), k)))), worth=r3(M.interval(z.worths(z.mean(v, ("k", len(v), k))))), sum=round(k + float(w2[0]), 1), larger=round(max(k, float(w2[0])), 1)) for k, v in sorted(two.items())})
                R[name]["mix"]["rivals"] = {k: {q: r3(M.interval(v - z.floor)) for q, v in dict(mix=c["mix"], alone=c["alone"], **({"widened": c["widened"].min(1)} if "widened" in c else {}), **({"moved shapes": c["moved"]} if "moved" in c else {})).items()} for k, c in C.items()}
                few = [k for k in sorted(mix) if k <= DESIGN["H4 few"]]
                m = np.mean([C[k]["mix"] for k in few], 0)
                riv = {"the real queries alone": np.mean([C[k]["alone"] for k in few], 0)}
                if all("widened" in C[k] for k in few):
                    V = np.mean([C[k]["widened"] for k in few], 0)
                    riv["widened real queries"] = V.min(1)
                    R[name]["mix"]["best width"] = C[few[0]]["names"][int(V[0].argmin())]
                if all("moved" in C[k] for k in few):
                    riv["moved shapes"] = np.mean([C[k]["moved"] for k in few], 0)
                tests["H4b"] = {q: dict(value=r3(M.interval(m / v)), outcome=M.verdict(m / v, 1), p=M.p_value(m / v, 1)) for q, v in riv.items()}
            H[name] = dict(tests, main=first)
    main_names = [n for n in H if H[n]["main"]]
    if any(n in P for n in main_names):
        E = [e for n in main_names for e in P.get(n, [])]
        if E:
            d, a, b = np.mean([e[2] for e in E], 0), np.mean([e[0] for e in E], 0), np.mean([e[1] for e in E], 0)
            H["H4a"] = dict(value=r3(M.interval(d)), outcome=M.verdict(d, 0), p=M.p_value(d, 0), error_of_the_sum=r3(M.interval(a)), error_of_the_larger=r3(M.interval(b)), cases=len(E))
        else:                                                        # no k is within a factor of three of the worth of the recipe
            H["H4a"] = dict(value=[0.0, 0.0, 0.0], outcome="open", p=1.0, cases=0)
    p = {}
    for n in main_names:
        p.update({f"H1, {n}": H[n]["H1"]["p"], f"H2, {n}": H[n]["H2"]["p"]})
        if "H3" in H[n]:
            p[f"H3, {n}"] = H[n]["H3"]["p"]
        p.update({f"H4b, {n}, {q}": v["p"] for q, v in H[n].get("H4b", {}).items()})
    if "H4a" in H:
        p["H4a"] = H["H4a"]["p"]
    H["Holm"] = {k: round(v, 5) for k, v in M.holm(p).items()}
    for k, v in H["Holm"].items():                                   # an outcome counts only if it survives the correction
        t, n, q = (k.split(", ", 1) + [""])[0], next((n for n in main_names if n in k), None), None
        x = H["H4a"] if k == "H4a" else H[n][t] if t != "H4b" else H[n][t][k.split(n + ", ", 1)[1]]
        x["p_holm"], x["final"] = v, x["outcome"] if v <= 0.05 else "open"
    if "recipes" in extra:
        R["recipes as users"] = recipes_as_users(extra["recipes"])
        print("\nRECIPES AS USERS"), [print("  ", u, {s: x["worth"] for s, x in v.items()}) for u, v in R["recipes as users"].items()]
    for log, rows in studies.items():
        for d in rows.dirs:
            f = os.path.join(d, "likeness.json")
            if os.path.exists(f):
                a = DESIGN["main log"][log]
                R[f"{log}, likeness"] = likeness(f, rows, a, DESIGN["logs"][log][a])
                print("\nLIKENESS", log, R[f"{log}, likeness"]["sources"], R[f"{log}, likeness"]["spearman"])
        for tag in sorted({r["name"][0][len("fresh"):] for r in rows.rows if r["name"][0].startswith("fresh, ")}):
            a = DESIGN["main log"][log]
            R[f"{log}{tag}"] = {m: price_list(rows.study(a, DESIGN["logs"][log][a], m, tag=tag)) for m in ("read", "runs")}
            print("\nSCALE", log + tag, {m: {q: x["sources"][q]["worth"] for q in ("best recipe", "default order", "median tree") if q in x["sources"]} for m, x in R[f"{log}{tag}"].items()})
    if SECONDS:
        a = DESIGN["main log"]["gbif"]
        R["seconds"] = seconds(SECONDS, studies["gbif"], a, DESIGN["logs"]["gbif"][a])
        print("\nSECONDS", json.dumps(R["seconds"])[:3000])
    names = [k for k in R if k in H]
    json.dump(dict(prices=R, tests=H, design=DESIGN), open(os.path.join(OUT, "results.json"), "w"), indent=1)
    for n in names:
        v = R[n]
        for way, L in v["ways"].items():
            print(f"\n== {n}, way {way}: {v['asked']} asked queries\n   k     " + " ".join(f"{k:7d}" for k in L["k"]) + "\n   cost  " + " ".join(f"{x[0]:7.1f}" for x in L["curve"]))
            for s, x in sorted(L["sources"].items(), key=lambda q: q[1]["cost"][0]):
                print(f"   {s:44s} cost {x['cost'][0]:7.1f}  worth {x['worth'][0]:7.1f} [{x['worth'][1]:.1f}, {x['worth'][2]:.1f}]  {x['setting'] if x['setting'] != 'one' else ''}")
        if "mix" in v:
            print("   mix:", json.dumps(v["mix"]))
        if "second mix" in v:
            print("   second mix:", json.dumps(v["second mix"]))
    print("\nTESTS")
    for n, v in H.items():
        print(n, json.dumps(v))


if __name__ == "__main__":
    SECONDS = next((a.split("=")[1] for a in sys.argv[3:] if a.startswith("seconds=")), None)
    A = {a.split("=")[0]: Rows(a.split("=")[1].split(",")) for a in sys.argv[3:] if not a.startswith("seconds=")}
    main({k: v for k, v in A.items() if k in ("gbif", "stack")}, {k: v for k, v in A.items() if k not in ("gbif", "stack")})
