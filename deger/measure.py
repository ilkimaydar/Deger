"""The worth of a workload: the smallest number k of fresh logged queries whose layouts cost no more on average, read from the curve C(k), made falling and straight between the tested k on a logarithmic axis.
Costs come as sums per period (week or month) of the asked queries: S[layout, period], and n[period] queries per period, so that whole periods can be drawn again."""
import numpy as np

BELOW, ABOVE = 0.5, 2.0                                              # below one query: 0.5; above the largest tested k: twice that k


def falling(v):
    """the falling curve closest to v in the least-squares sense; v may hold many curves (last axis: k)"""
    v = np.asarray(v, float)
    one = v.ndim == 1
    V = v[None] if one else v.reshape(-1, v.shape[-1])
    out = np.empty_like(V)
    for r, x in enumerate(V):
        pool = []
        for y in x:
            pool.append([y, 1])
            while len(pool) > 1 and pool[-2][0] < pool[-1][0]:
                b, a = pool.pop(), pool.pop()
                pool.append([(a[0] * a[1] + b[0] * b[1]) / (a[1] + b[1]), a[1] + b[1]])
        out[r] = np.concatenate([[y] * n for y, n in pool])
    return out[0] if one else out.reshape(v.shape)


def worth(ks, curve, c):
    """number of fresh queries at which the falling curve reaches cost c"""
    if c >= curve[0]:
        return BELOW
    if c < curve[-1]:
        return ABOVE * ks[-1]
    j = int(np.argmax(curve <= c))
    a, b = curve[j - 1], curve[j]
    return float(ks[j - 1] * (ks[j] / ks[j - 1]) ** ((a - c) / (a - b)))


def cost_at(ks, curve, k):
    """the falling curve at k queries"""
    return float(np.interp(np.log(k), np.log(ks), curve))


class Study:
    """S: layouts x periods, n: queries per period; fresh: {k: [rows of the random samples of k queries]}; sources: {name: {setting: [rows of the seeds]}}.
    A source counts with its best setting: the one with the least mean cost on the asked queries, chosen anew in every resample."""

    def __init__(self, S, n, fresh, sources, samples=2000, seed=1, answers=None):
        self.S, self.n, self.fresh, self.sources = np.asarray(S, float), np.asarray(n, float), fresh, sources
        self.ks = sorted(fresh)
        g = np.random.default_rng(seed)
        P = len(self.n)
        self.W = np.vstack([np.ones(P), np.stack([np.bincount(g.integers(0, P, P), minlength=P) for _ in range(samples)])])   # first row: as observed
        self.C = (self.S @ self.W.T / (self.W @ self.n)).T          # resample x layout: mean cost
        self.floor = np.zeros(samples + 1) if answers is None else self.W @ np.asarray(answers, float) / (self.W @ self.n)      # mean size of the answers: every layout pays it, so it changes no worth
        self.pick, self.g, self.samples = {}, g, samples

    def mean(self, rows, name):
        """mean cost over the random samples or seeds `rows`, which are drawn again in every resample; the same name always gets the same draw"""
        rows = np.asarray(rows)
        if name not in self.pick:
            self.pick[name] = np.vstack([np.arange(len(rows)), self.g.integers(0, len(rows), (self.samples, len(rows)))])
        i = self.pick[name]
        return np.take_along_axis(self.C[:, rows], i, 1).mean(1)

    def curve(self):
        if not hasattr(self, "_curve"):
            self._curve = falling(np.stack([self.mean(self.fresh[k], ("k", len(self.fresh[k]), k)) for k in self.ks], 1))
        return self._curve

    def cost(self, name):
        """cost of a source in every resample (first: as observed) and the best setting as observed"""
        S = self.sources[name]
        V = np.stack([self.mean(r, ("s", name, t)) for t, r in S.items()], 1)
        return V.min(1), list(S)[int(V[0].argmin())]

    def worths(self, cost):
        return np.array([worth(self.ks, c, x) for c, x in zip(self.curve(), cost)])


def interval(v, level=0.95):
    """as observed, lower and upper end (percentiles of the resamples)"""
    a = (1 - level) / 2
    return [float(v[0]), float(np.quantile(v[1:], a)), float(np.quantile(v[1:], 1 - a))]


def verdict(v, limit, side="below"):
    """held if the whole interval lies on the claimed side of the limit, refuted if it lies on the other side, else open"""
    _, lo, hi = interval(v)
    low, high = hi < limit, lo > limit
    return ("held" if low else "refuted" if high else "open") if side == "below" else ("held" if high else "refuted" if low else "open")


def p_value(v, limit):
    """two-sided: the resamples on the emptier side of the limit, counted twice, as a share"""
    x = v[1:]
    return float(min(1.0, 2 * (min(np.sum(x >= limit), np.sum(x <= limit)) + 1) / (len(x) + 1)))


def holm(p):
    """adjusted p-values of Holm; p: {name: value}"""
    out, top = {}, 0.0
    for i, (k, x) in enumerate(sorted(p.items(), key=lambda z: z[1])):
        top = max(top, min(1.0, (len(p) - i) * x))
        out[k] = top
    return out
