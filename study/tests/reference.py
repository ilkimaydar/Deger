"""Plain and slow versions of the methods, written from the definitions, for small random cases."""
import numpy as np
from worth import table as TB

NAMES, LEAST = ["lon", "lat", "date", "month", "uncertainty", "taxon"], [-180, -90, 0, 1, 0, 0]
UNITS, EXTRA = (("taxon",), ("lon", "lat"), ("date",)), ("month", "uncertainty")


def table(n, seed, blocks=25, threads=2):
    """a small table with ties, missing values and boxes with extent"""
    g = np.random.default_rng(seed)
    lo = np.empty((6, n), np.float32)
    lo[0], lo[1] = np.round(g.normal(0, 60, n).clip(-180, 180), 1), np.round(g.normal(30, 25, n).clip(-90, 90), 1)
    lo[2], lo[3], lo[4], lo[5] = g.integers(0, 3000, n), g.integers(1, 13, n), g.choice([0, 10, 100, 1000], n), np.floor(300 * g.random(n) ** 3)
    hi = lo.copy()
    e = g.random(n) < 0.3
    hi[0, e] += 0.5
    hi[1, e] += 0.5
    miss = g.random(n) < 0.05
    lo[:2, miss] = hi[:2, miss] = -999
    return TB.Table(NAMES, lo, hi, LEAST, UNITS, EXTRA, blocks, threads)


def some_queries(T, k, seed):
    g = np.random.default_rng(seed)
    p, q = np.full((k, T.d), -np.inf, np.float32), np.full((k, T.d), np.inf, np.float32)
    for i in range(k):
        for j in g.choice(T.d, g.integers(1, 4), replace=False):
            c, w, s = g.integers(0, T.n), float(g.choice([0, 1, 20, 100])), g.integers(0, 3)
            if s != 1:
                p[i, j] = T.lo[j, c] - w
            if s != 2:
                q[i, j] = T.hi[j, c] + w
    return p, q


def meets(lo, hi, p, q):
    return bool(all(lo[j] <= q[j] and hi[j] >= p[j] for j in range(len(p))))


def cost(T, of, m, p, q):
    """blocks, records and runs by looking at every record of every block"""
    out = []
    B = [np.flatnonzero(of == v) for v in range(m)]
    L, H = [T.lo[:, b].min(1) for b in B], [T.hi[:, b].max(1) for b in B]
    for a, b in zip(p, q):
        hit = [meets(L[v], H[v], a, b) for v in range(m)]
        out.append((sum(hit), sum(len(B[v]) for v in range(m) if hit[v]), sum(h and not (v and hit[v - 1]) for v, h in enumerate(hit))))
    return np.array(out).reshape(-1, 3)


def greedy(T, p, q, w, least):
    """the greedy cuts with plain loops; returns the parts in order as lists of record numbers"""
    out = []

    def go(R, act):
        m = len(R)
        best = (0, None)
        if m >= 2 * least and act:
            for j in range(T.d):
                use = [t for t in act if np.isfinite(p[t, j]) or np.isfinite(q[t, j])]
                free = sum(w[t] for t in act) - sum(w[t] for t in use)
                for upper in (False, True):                          # first the cuts below a lower limit, then those above an upper limit
                    for c in sorted({float((q if upper else p)[t, j]) for t in use if np.isfinite((q if upper else p)[t, j])}):
                        left = T.lo[j, R] <= np.float32(c) if upper else T.hi[j, R] < np.float32(c)
                        a = int(left.sum())
                        if a < least or m - a < least:
                            continue
                        x, y = T.hi[j, R[left]].max(), T.lo[j, R[~left]].min()
                        need = a * (free + sum(w[t] for t in use if p[t, j] <= x)) + (m - a) * (free + sum(w[t] for t in use if q[t, j] >= y))
                        save = m * sum(w[t] for t in act) - need
                        if save > best[0]:
                            best = (save, left)
        if best[1] is None:
            out.append(R)
            return
        for S in (R[best[1]], R[~best[1]]):
            go(S, [t for t in act if meets(T.lo[:, S].min(1), T.hi[:, S].max(1), p[t], q[t])])
    go(np.arange(T.n), list(range(len(p))))
    return out


def blocks_of(parts, least, n):
    """every part is cut into blocks of about 4/3 `least` records in the stored order"""
    of, b = np.empty(n, int), 0
    for R in parts:
        m, k = len(R), max(1, int(len(R) / (4 * least / 3) + 0.5))
        for v in range(k):
            of[R[m * v // k:m * (v + 1) // k]] = b
            b += 1
    return of, b
