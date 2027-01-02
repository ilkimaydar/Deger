#!/usr/bin/env python3
"""R1 and R2 again, with the random numbers drawn in the order of the evaluation program of the study (evaluate.py), so that the row "E0 paper" is the number that
the study printed and every other row differs from it in one thing. robust.py draws in another order: the same point values, interval ends up to about 3 percent apart.
usage: python robust_sealed_draws.py SUMS_DIR PACKAGE_DIR OUT_DIR"""
import importlib.util, json, os, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sp = importlib.util.spec_from_file_location("robust", os.path.join(HERE, "robust.py"))
R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)            # reads SUMS, PKG, OUT from argv
M = R.M
argv = sys.argv[:]
sys.argv = ["evaluate.py", os.path.join(R.PKG, "plans", "design.json"), tempfile.mkdtemp()]
sp = importlib.util.spec_from_file_location("sealed", os.path.join(R.PKG, "evaluate.py"))
E = importlib.util.module_from_spec(sp); sp.loader.exec_module(E)
sys.argv = argv


def sealed(log):
    """(study as the sealed program builds it, names of the sources in it)"""
    if log == "sky":
        run, asked, S, n, fresh, _ = R.load(log)
        G = run.group
        recipes = G("recipe", ok=lambda x: ";" not in str(x[1]))
        src = {"best recipe": recipes, "best recipe, 1 to 4 attributes at random": G("recipe", ok=lambda x: str(x[1]).endswith("; 1 to 4 attributes")),
               "best general order": G("order", "none"), "attribute sets of the sample queries": G("templates"), "Hilbert curve": G("default order", "none"), "k-d tree": G("median tree", "none")}
        z = M.Study(S, n, fresh, {k: v for k, v in src.items() if v}, R.N, 1)
        z.curve()
        for name in z.sources:                                                # the order of evaluate_sky.py
            z.cost(name)
        return z, {"best recipe": "best recipe", "best order": "best general order"}
    dirs, asked, pool = R.LOGS[log]
    rows = E.Rows([os.path.join(R.SUMS, d) for d in dirs])
    z = rows.study(asked, pool, "read", "B")
    first = True
    for s in z.sources:                                                       # the order of price_list
        c, _ = z.cost(s)
        if first:
            z.worths(c); first = False
    names = {"best recipe": "best recipe", "best order": "best of 60 orders"}
    for s in z.sources:
        if s.startswith("templates:"):
            names.setdefault("templates", s)
        if s.startswith("language model:"):
            names.setdefault("language model", s)
    return z, names


def claim_one(log):
    """the study as the sealed program builds it for claim 1: the best recipe is drawn first, then the curve"""
    dirs, asked, pool = R.LOGS[log]
    z = E.Rows([os.path.join(R.SUMS, d) for d in dirs]).study(asked, pool)
    best, _ = z.cost("best recipe")
    z.worths(best)
    return z


def r1_r2(log):
    z2, names = sealed(log)                                                   # the study of the price list (all sources but the best recipe)
    use = {k: z2 for k, v in names.items() if v in z2.sources}
    if log != "sky":                                                          # sky: one study serves both, see sealed()
        use["best recipe"] = claim_one(log)
    out, rel, ks = {}, {}, z2.ks
    for name, z in use.items():
        c, setting = z.cost(names[name])
        curve = z.curve()
        rc, mc = R.raw_curve(z), R.median_curve(z)
        e = {"E0 paper": R.three(z.worths(c)),
             "E1 linear in k": R.three(np.array([R.worth_linear_k(z.ks, cu, x) for cu, x in zip(curve, c)])),
             "E2 no monotone fit": R.three(np.array([R.worth_raw(z.ks, cu, x) for cu, x in zip(rc, c)])),
             "E3 median sample": R.three(np.array([M.worth(z.ks, cu, x) for cu, x in zip(mc, c)])),
             "E4 power law": R.three(R.worth_power(z.ks, rc, c))}
        out[name] = dict(source=names[name], setting=setting, cost=R.three(c), variants=e)
        share = []
        for k in z.ks:
            rows = np.asarray(z.fresh[k])
            pick = z.pick[("k", len(rows), k)]
            share.append((np.take_along_axis(z.C[:, rows], pick, 1) <= c[:, None]).mean(1))
        share = -M.falling(-np.stack(share, 1))
        res = {}
        for p in (0.5, 0.9):
            kp = []
            for s in share:
                if s[0] >= p:
                    kp.append(M.BELOW)
                elif s[-1] < p:
                    kp.append(M.ABOVE * z.ks[-1])
                else:
                    j = int(np.argmax(s >= p))
                    t = (p - s[j - 1]) / (s[j] - s[j - 1])
                    kp.append(float(z.ks[j - 1] * (z.ks[j] / z.ks[j - 1]) ** t))
            res[f"k{int(p * 100)}"] = R.three(np.array(kp))
        res["share observed"] = {int(k): round(float(x), 4) for k, x in zip(z.ks, share[0])}
        res["samples per k"] = {int(k): len(z.fresh[k]) for k in z.ks}
        rel[name] = res
    # blocks of periods: the same studies, other weights of the periods (the picks of samples and seeds stay)
    for z in {id(v): v for v in use.values()}.values():
        P = len(z.n)
        for label, block in (("B1 blocks of 4 weeks", 3 if log == "stack" else 4), ("B2 blocks of 13 weeks", 6 if log == "stack" else 13)):
            g = np.random.default_rng([1, block, 5])
            W = [np.ones(P)]
            for _ in range(R.N):
                starts = g.integers(0, P, -(-P // block))
                W.append(np.bincount(((starts[:, None] + np.arange(block)) % P).ravel()[:P], minlength=P))
            keep = z.W, z.C, z._curve
            z.W = np.stack(W).astype(float)
            z.C = (z.S @ z.W.T / (z.W @ z.n)).T
            del z._curve
            for name, zz in use.items():
                if zz is z:
                    out[name]["variants"][label] = R.three(z.worths(z.cost(names[name])[0]))
            z.W, z.C, z._curve = keep
    return dict(k=ks, sources=out), rel


if __name__ == "__main__":
    Es, Rs = {}, {}
    for log in R.LOGS:
        Es[log], Rs[log] = r1_r2(log)
        R.say("done", log)
    R.dump("r1_estimator.json", Es)
    R.dump("r2_reliability.json", Rs)
