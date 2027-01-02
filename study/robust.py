#!/usr/bin/env python3
"""Checks R1 to R6 of plans/PLAN_CHECKS.md, added after the results, from the stored sums per layout and period. No layout is learned.
usage: python robust.py SUMS_DIR PACKAGE_DIR OUT_DIR        SUMS_DIR: results/sums; PACKAGE_DIR: the folder that holds worth/measure.py (this folder)"""
import json, os, sys, time
import numpy as np

SUMS, PKG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, PKG)
from worth import measure as M

N = 2000
T0 = time.time()
os.makedirs(OUT, exist_ok=True)


def say(*a):
    print(f"{time.time() - T0:7.1f} s ", *a, flush=True)


class Run:
    def __init__(self, dirs):
        names, S, self.meta = [], [], None
        for d in dirs:
            R, Z = json.load(open(os.path.join(SUMS, d, "rows.json"))), np.load(os.path.join(SUMS, d, "sums.npz"))
            assert R["complete"], d
            self.meta = self.meta or R
            names += [(r["name"], r["way"]) for r in R["rows"]]
            S.append({k: Z[k].astype(float) for k in Z.files})
        self.names = names
        self.S = {k: np.concatenate([s[k] for s in S]) for k in S[0]}

    def group(self, kind, way="B", ok=lambda n: True):
        out = {}
        for i, (n, w) in enumerate(self.names):
            if n[0] == kind and w == way and ok(n):
                out.setdefault((str(n[1]), str(n[2])), {}).setdefault(int(n[3]), i)
        return {f"{k[0]} {k[1]}".strip(): [v[e] for e in sorted(v)] for k, v in out.items()}


# log: (runs, key of the later queries, pool of logged queries, periods in a year-part)
LOGS = {
    "gbif": (["gbif_main", "gbif_before", "gbif_mixes", "gbif_more"], "asked", "logged"),
    "before": (["gbif_main", "gbif_before", "gbif_mixes", "gbif_more"], "asked before", "logged before"),
    "stack": (["stack_main", "stack_waiting", "stack_mixes", "stack_more"], "asked", "logged"),
    "sky": (["sky"], "asked", None),
}
RUNS = {}


def load(log):
    dirs, asked, pool = LOGS[log]
    key = tuple(dirs)
    if key not in RUNS:
        RUNS[key] = Run(dirs)
    run = RUNS[key]
    if pool is None:
        pool = json.load(open(os.path.join(PKG, "plans_sky", "design.json")))["lines"][asked]
    fresh = {int(k.rsplit(" ", 1)[1]): v for k, v in run.group("fresh").items() if k.rsplit(" ", 1)[0] == pool}
    assert fresh, (log, pool)
    if log == "sky":
        sources = {"best recipe": run.group("recipe", ok=lambda n: ";" not in str(n[1]))}
    else:
        sources = {"best recipe": run.group("recipe")}
    sources["best order"] = run.group("order", "none")
    for name, kind in (("templates", "templates"), ("language model", "language model")):
        g = run.group(kind)
        if g:
            sources[name] = g
    S = run.S[f"{asked}|read"]
    n = np.array(run.meta["periods"][asked], float)
    return run, asked, S, n, fresh, sources


def study(S, n, fresh, sources, block=1, seed=1):
    """the estimator of the study; block > 1: circular blocks of consecutive periods are drawn instead of single periods"""
    z = M.Study(S, n, fresh, sources, N, seed)
    if block > 1:
        g, P = np.random.default_rng([seed, block, 5]), len(n)
        W = [np.ones(P)]
        for _ in range(N):
            starts = g.integers(0, P, -(-P // block))
            idx = ((starts[:, None] + np.arange(block)) % P).ravel()[:P]
            W.append(np.bincount(idx, minlength=P))
        z.W = np.stack(W).astype(float)
        z.C = (z.S @ z.W.T / (z.W @ z.n)).T
    return z


def three(v):
    return [round(float(x), 4) for x in M.interval(v)]


def nonzero(z):
    return {k: v for k, v in z.sources.items() if not np.isnan(z.C[0][[i for r in v.values() for i in r]]).any()}


# ---------------------------------------------------------------- R1 estimator
def raw_curve(z):
    return np.stack([z.mean(z.fresh[k], ("k", len(z.fresh[k]), k)) for k in z.ks], 1)


def median_curve(z):
    cols = []
    for k in z.ks:
        rows = np.asarray(z.fresh[k])
        pick = z.pick[("k", len(rows), k)]
        cols.append(np.median(np.take_along_axis(z.C[:, rows], pick, 1), 1))
    return M.falling(np.stack(cols, 1))


def worth_linear_k(ks, curve, c):
    if c >= curve[0]:
        return M.BELOW
    if c < curve[-1]:
        return M.ABOVE * ks[-1]
    j = int(np.argmax(curve <= c))
    a, b = curve[j - 1], curve[j]
    return float(ks[j - 1] + (ks[j] - ks[j - 1]) * (a - c) / (a - b))


def worth_raw(ks, curve, c):
    if c >= curve[0]:
        return M.BELOW
    hit = np.flatnonzero(curve <= c)
    if not len(hit):
        return M.ABOVE * ks[-1]
    j = int(hit[0])
    a, b = curve[j - 1], curve[j]
    return float(ks[j - 1] * (ks[j] / ks[j - 1]) ** ((a - c) / (a - b)))


def worth_power(ks, Y, c):
    """Y: resample x k, measured means; least squares a + b k^-g, g on a grid"""
    k = np.array(ks, float)
    grid = np.linspace(0.02, 3.0, 299)
    sse, A, B = [], [], []
    for g in grid:
        X = np.stack([np.ones_like(k), k ** -g], 1)
        coef = np.linalg.lstsq(X, Y.T, rcond=None)[0]
        r = Y.T - X @ coef
        sse.append((r ** 2).sum(0)); A.append(coef[0]); B.append(coef[1])
    j = np.argmin(np.stack(sse), 0)
    a, b, g = np.stack(A)[j, np.arange(len(j))], np.stack(B)[j, np.arange(len(j))], grid[j]
    out = []
    for i in range(len(j)):
        if b[i] <= 0 or c[i] <= a[i]:
            out.append(M.ABOVE * ks[-1])
            continue
        x = (c[i] - a[i]) / b[i]
        w = x ** (-1.0 / g[i]) if x > 0 else np.inf
        out.append(M.BELOW if w < 1 else min(w, M.ABOVE * ks[-1]))
    return np.array(out)


def r1_r2(log):
    run, asked, S, n, fresh, sources = load(log)
    z = study(S, n, fresh, sources)
    z.sources = nonzero(z)
    costs = {name: z.cost(name) for name in z.sources}        # first "best recipe", as in the sealed test
    curve = z.curve()
    out, rel = {}, {}
    rc, mc = raw_curve(z), median_curve(z)
    for name, (c, setting) in costs.items():
        e = {"E0 paper": three(z.worths(c)),
             "E1 linear in k": three(np.array([worth_linear_k(z.ks, cu, x) for cu, x in zip(curve, c)])),
             "E2 no monotone fit": three(np.array([worth_raw(z.ks, cu, x) for cu, x in zip(rc, c)])),
             "E3 median sample": three(np.array([M.worth(z.ks, cu, x) for cu, x in zip(mc, c)])),
             "E4 power law": three(worth_power(z.ks, rc, c))}
        out[name] = dict(setting=setting, cost=three(c), variants=e)
    for label, block in (("B1 blocks of 4 weeks", 3 if log == "stack" else 4), ("B2 blocks of 13 weeks", 6 if log == "stack" else 13)):
        zb = study(S, n, fresh, sources, block=block)
        zb.sources = nonzero(zb)
        for name in zb.sources:
            out[name]["variants"][label] = three(zb.worths(zb.cost(name)[0]))
    # R2: share of single samples of k logged queries that cost no more than the source
    for name, (c, setting) in costs.items():
        share = []
        for k in z.ks:
            rows = np.asarray(z.fresh[k])
            pick = z.pick[("k", len(rows), k)]
            v = np.take_along_axis(z.C[:, rows], pick, 1)
            share.append((v <= c[:, None]).mean(1))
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
            res[f"k{int(p * 100)}"] = three(np.array(kp))
        res["share observed"] = {int(k): round(float(x), 4) for k, x in zip(z.ks, share[0])}
        res["samples per k"] = {int(k): len(z.fresh[k]) for k in z.ks}
        rel[name] = res
    return dict(k=z.ks, sources=out), rel


# ---------------------------------------------------------------- R3 quarters, R4 no hindsight
def r3_r4(log):
    run, asked, S, n, fresh, sources = load(log)
    P = len(n)
    full = study(S, n, fresh, sources)
    full.sources = nonzero(full)
    chosen = {name: full.cost(name)[1] for name in ("best recipe", "best order")}
    step = P // 4
    quarters = {}
    for q in range(4):
        part = slice(q * step, (q + 1) * step)
        z = study(S[:, part], n[part], fresh, {})
        res = {}
        for name in ("best recipe", "best order"):
            z.sources = {name: sources[name], "fixed": {chosen[name]: sources[name][chosen[name]]}}
            c, s = z.cost(name)
            f = z.cost("fixed")[0]
            res[name] = dict(within=three(z.worths(c)), setting=s, fixed=three(z.worths(f)))
        res["queries"] = int(n[part].sum())
        quarters[f"Q{q + 1}"] = res
    half = P // 2
    idx = np.arange(P)
    splits = {"first then second": (idx[:half], idx[half:]), "second then first": (idx[half:], idx[:half]), "odd then even": (idx[0::2], idx[1::2]), "even then odd": (idx[1::2], idx[0::2])}
    held = {}
    for label, (A, B) in splits.items():
        za = study(S[:, A], n[A], fresh, {})
        zb = study(S[:, B], n[B], fresh, {})
        res = {}
        for name in ("best recipe", "best order"):
            za.sources = {name: sources[name]}
            picked = za.cost(name)[1]
            zb.sources = {name: sources[name], "held": {picked: sources[name][picked]}}
            c, s = zb.cost(name)
            h = zb.cost("held")[0]
            res[name] = dict(chosen_on_other_part=picked, held_out=three(zb.worths(h)), best_on_this_part=s, with_hindsight=three(zb.worths(c)))
        held[label] = res
    return dict(year_setting=chosen, quarters=quarters, held_out=held)


# ---------------------------------------------------------------- R5 budget of pricing, R6 known answer
def r5_r6(log):
    run, asked, S, n, fresh, sources = load(log)
    z = study(S, n, fresh, {"best recipe": sources["best recipe"]})
    c = float(z.cost("best recipe")[0][0])
    C0 = z.C[0]
    g = np.random.default_rng(11)
    full = M.worth(z.ks, M.falling(np.array([C0[fresh[k]].mean() for k in z.ks])), c)
    budget = {"full": dict(worth=round(full, 3), layouts_logged=int(sum(len(v) for v in fresh.values())))}
    coarse = [k for k in z.ks if k in (1, 3, 10, 30, 100, 300, 1000)]
    for gname, grid in (("all k", z.ks), ("coarse k", coarse)):
        for r in (3, 6, 12, None):
            got = []
            for _ in range(500):
                cur = M.falling(np.array([C0[g.choice(fresh[k], min(r or len(fresh[k]), len(fresh[k])), replace=False)].mean() for k in grid]))
                got.append(M.worth(grid, cur, c))
            got = np.array(got)
            budget[f"{gname}, r={r or 'all'}"] = dict(layouts_logged=int(sum(min(r or len(fresh[k]), len(fresh[k])) for k in grid)), median=round(float(np.median(got)), 3), low=round(float(np.quantile(got, 0.025)), 3), high=round(float(np.quantile(got, 0.975)), 3),
                                               within_factor_1_5=round(float(np.mean((got <= full * 1.5) & (got >= full / 1.5))), 4))
    known = {}
    for m in (3, 5, 10, 20, 30, 50, 100):
        if m not in fresh:
            continue
        mean_w, one_w = [], []
        for _ in range(200):
            curve, halves = [], {}
            for k in z.ks:
                p = g.permutation(fresh[k])
                halves[k] = (p[: len(p) // 2], p[len(p) // 2:])
                curve.append(C0[halves[k][0]].mean())
            curve = M.falling(np.array(curve))
            B = halves[m][1]
            mean_w.append(M.worth(z.ks, curve, float(C0[B].mean())))
            one_w.append(M.worth(z.ks, curve, float(C0[g.choice(B)])))
        known[m] = {lab: dict(median=round(float(np.median(v)), 3), low=round(float(np.quantile(v, 0.025)), 3), high=round(float(np.quantile(v, 0.975)), 3)) for lab, v in (("mean of half", mean_w), ("single sample", one_w))}
    return budget, known


# ---------------------------------------------------------------- R5a stored cost of the runs
def run_costs():
    out = {}
    for d in sorted(os.listdir(SUMS)):
        f = os.path.join(SUMS, d, "rows.json")
        if os.path.isfile(f):
            R = json.load(open(f))
            out[d] = dict(layouts=len(R["rows"]), seconds=R.get("seconds"), peak_GB=R.get("peak_GB"), records=R.get("records"), blocks=R.get("blocks"))
    return out


def dump(name, obj):
    json.dump(obj, open(os.path.join(OUT, name), "w"), indent=1)
    say("wrote", name)


if __name__ == "__main__":
    E, R, T, B, K = {}, {}, {}, {}, {}
    for log in LOGS:
        say("log", log)
        E[log], R[log] = r1_r2(log)
        say("  R1, R2 done")
        T[log] = r3_r4(log)
        say("  R3, R4 done")
        B[log], K[log] = r5_r6(log)
        say("  R5, R6 done")
    dump("r1_estimator.json", E)
    dump("r2_reliability.json", R)
    dump("r3_r4_time.json", T)
    dump("r5_budget.json", B)
    dump("r6_known_answer.json", K)
    dump("r5_run_costs.json", run_costs())
    say("done, numpy", np.__version__)
