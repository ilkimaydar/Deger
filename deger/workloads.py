"""Sources of sample queries. A workload is a pair (p, q) of float32 arrays, k x d: closed limits, infinite where nothing is limited.
Made-up queries limit the main attributes of the table; T is a table.Table, g a numpy Generator."""
import numpy as np
from . import engine as E


def empty(T, k):
    return np.full((k, T.d), -np.inf, np.float32), np.full((k, T.d), np.inf, np.float32)


def down(x):
    y = np.asarray(x, np.float64).astype(np.float32)
    return np.where(y > x, np.nextafter(y, np.float32(-np.inf)), y)


def up(x):
    y = np.asarray(x, np.float64).astype(np.float32)
    return np.where(y < x, np.nextafter(y, np.float32(np.inf)), y)


def pick(W, i):
    return W[0][i], W[1][i]


def join(*W):
    return np.concatenate([w[0] for w in W]), np.concatenate([w[1] for w in W])


def limited(T, W):
    """attributes that each query limits, as a k x d table"""
    return np.isfinite(W[0]) | np.isfinite(W[1])


# ------------------------------------------------------------------------------------------------ recipes that know only the table
def _windows(T, z, w):
    """windows with centers z and full widths w (k x main attributes, in units of the attribute), cut at the ends of the domain"""
    p, q = empty(T, len(z))
    for c, j in enumerate(T.main):
        a, b = T.span(j)
        half = np.round(w[:, c], 9) / 2
        p[:, j], q[:, j] = down(np.clip(z[:, c] - half, a, b)), up(np.clip(z[:, c] + half, a, b))
    return p, q


def _range(T):
    return np.array([T.span(j)[1] - T.span(j)[0] for j in T.main])


def _records(T, g, k):
    ok = T.valid(T.main)
    i = ok[g.integers(0, len(ok), k)]
    return np.stack([T.middle[j, i].astype(np.float64) for j in T.main], 1)


def _anywhere(T, g, k):
    a = np.array([T.span(j)[0] for j in T.main])
    return a + g.random((k, len(T.main))) * _range(T)


def uniform(T, g, k, side):
    """windows of a fixed share of the domain, centers anywhere (R*-tree and many after it)"""
    return _windows(T, _anywhere(T, g, k), np.full((k, len(T.main)), side) * _range(T))


def on_records(T, g, k, side):
    """windows of a fixed share of the domain around random records (Indexicon, benchmark of indexes by reinforcement learning)"""
    return _windows(T, _records(T, g, k), np.full((k, len(T.main)), side) * _range(T))


def log_uniform(T, g, k, low, high):
    """windows around random records, every side drawn log-uniformly between 10^low and 10^high of the domain (PLATON when no workload is known)"""
    return _windows(T, _records(T, g, k), 10.0 ** (low + (high - low) * g.random((k, len(T.main)))) * _range(T))


def fixed_area(T, g, k, area):
    """windows around random records with a fixed volume and varying shape (RSMI)"""
    m = len(T.main)
    r = np.log(0.5) + np.log(4.0) * g.random((k, m))
    return _windows(T, _records(T, g, k), area ** (1 / m) * np.exp(r - r.mean(1, keepdims=True)) * _range(T))


def corners(T, g, k, width):
    """random records as lower corners, random widths up to a share of the domain (survey of Liu et al.)"""
    w = width * g.random((k, len(T.main))) * _range(T)
    return _windows(T, _records(T, g, k) + np.round(w, 9) / 2, w)


def nine_tenths(T, g, k, width):
    """nine tenths of the centers on records, one tenth anywhere, random widths up to a share of the domain (LMSFC)"""
    n = round(0.9 * k)
    return _windows(T, np.concatenate([_records(T, g, n), _anywhere(T, g, k - n)]), width * g.random((k, len(T.main))) * _range(T))


def clusters(T, g, k, side):
    """centers from ten Gaussian clusters around random records, windows of a fixed share of the domain (WISK, PAW)"""
    m, R = len(T.main), _range(T)
    c, s, i = _records(T, g, 10), (0.01 + 0.09 * g.random((10, m))) * R, g.integers(0, 10, k)
    return _windows(T, c[i] + g.standard_normal((k, m)) * s[i], np.full((k, m), side) * R)


def pairs(T, g, k, of):
    """a random pair of limits in every attribute (Hellerstein et al.): of = 'values': any two different values are equally likely; 'records': the values of two random records"""
    p, q = empty(T, k)
    for j in T.main:
        v = T.sorted[j][np.searchsorted(T.sorted[j], T.least[j]):]
        v = np.unique(v) if of == "values" else v
        r = np.sort(g.integers(0, len(v), (k, 2)), 1)
        p[:, j], q[:, j] = v[r[:, 0]], v[r[:, 1]]
    return p, q


def share(T, g, sets, part):
    """windows around random records, equally wide in ranks in the attributes of each set, that hold the wanted part of the records"""
    k, step = len(sets), 8 if part * T.n >= 400 else 1               # large windows are measured on every eighth record
    i = np.array([T.valid(s)[g.integers(0, len(T.valid(s)))] for s in sets])
    if step not in T._thin:
        T._thin[step] = np.ascontiguousarray(T.rank[:, ::step])
    R = T._thin[step]
    mask, want, Z = np.array([sum(1 << j for j in s) for s in sets], np.uint32), np.full(k, max(1, round(part * R.shape[1])), np.int64), np.ascontiguousarray(T.rank[:, i].T)
    w = np.concatenate(list(T.pool.map(lambda a: E.widths(R, Z[a:a + 32].copy(), mask[a:a + 32].copy(), want[a:a + 32].copy()), range(0, k, 32)))).astype(np.int64)
    p, q = empty(T, k)
    for t, s in enumerate(sets):
        for j in s:
            z = int(T.rank[j, i[t]])
            p[t, j], q[t, j] = max(_value(T, j, z - w[t]), T.least[j]), _value(T, j, z + w[t])
    return p, q


def _value(T, j, r):
    return T.sorted[j][min(max(int(r), 0), T.n - 1)]


RECIPES = {                                                          # name: (function, settings)
    "windows anywhere": (uniform, [(0.02,), (0.05,), (0.1,), (0.2,), (0.4,)]),
    "windows on records": (on_records, [(0.0001,), (0.001,), (0.01,), (0.03,), (0.1,)]),
    "log-uniform sides": (log_uniform, [(-4, -2), (-4, 0), (-3, -1), (-2, 0)]),
    "fixed volume": (fixed_area, [(1e-8,), (1e-6,), (1e-4,), (1e-2,)]),
    "records as corners": (corners, [(0.01,), (0.05,), (0.2,), (0.5,)]),
    "nine tenths on records": (nine_tenths, [(0.01,), (0.05,), (0.2,)]),
    "Gaussian clusters": (clusters, [(0.01,), (0.05,), (0.2,)]),
    "random pairs": (pairs, [("values",), ("records",)]),
    "fixed share of records": (lambda T, g, k, part: share(T, g, [tuple(T.main)] * k, part), [(1e-6,), (1e-5,), (1e-4,), (1e-3,), (1e-2,)]),
}


def templates(T, g, k, sets, part=1e-3):
    """an expert, or the examples of a manual, name the sets of attributes; the values come from random records"""
    return share(T, g, [tuple(sorted(T.col(c) for c in sets[i % len(sets)])) for i in range(k)], part)


# ------------------------------------------------------------------------------------------------ statistics of a log
def _sets(T, pool):
    return [tuple(np.flatnonzero(z).tolist()) for z in limited(T, pool)]


def real_sets(T, g, k, pool, part):
    """which attributes are limited together: real; the limits: made up (windows with a fixed share of the records)"""
    S = [s for s in _sets(T, pool) if s]
    return share(T, g, [S[i] for i in g.integers(0, len(S), k)], part)


def made_sets(g, k, groups):
    """every group of attributes limited with probability one half, at least one group"""
    on = g.random((k, groups)) < 0.5
    while (~on.any(1)).any():
        bad = ~on.any(1)
        on[bad] = g.random((int(bad.sum()), groups)) < 0.5
    return on


def real_limits(T, g, k, pool, groups=None):
    """which attributes are limited together: made up; the limits of each group: from a random logged query that limits this group. groups: those of the main attributes if nothing else is said"""
    p, q = empty(T, k)
    L = limited(T, pool)
    groups = [js for js in (groups or T.units) if L[:, list(js)].any()]
    on = made_sets(g, k, len(groups))
    for u, js in enumerate(groups):
        h, t = np.flatnonzero(L[:, list(js)].any(1)), np.flatnonzero(on[:, u])
        s = h[g.integers(0, len(h), len(t))]
        for j in js:
            p[t, j], q[t, j] = pool[0][s, j], pool[1][s, j]
    return p, q


def neither(T, g, k, part):
    """sets and limits made up"""
    return share(T, g, [tuple(sorted(j for u, js in enumerate(T.units) if o[u] for j in js)) for o in made_sets(g, k, len(T.units))], part)


def both_apart(T, g, k, pool, groups):
    """sets real and limits real, but the limits of every group drawn separately. groups: all groups of attributes of the table"""
    p, q = empty(T, k)
    i, L = g.integers(0, len(pool[0]), k), limited(T, pool)
    for js in groups:
        h = np.flatnonzero(L[:, list(js)].any(1))
        t = np.flatnonzero(np.isin(i, h))
        s = h[g.integers(0, len(h), len(t))] if len(t) else []
        for j in js:
            p[t, j], q[t, j] = pool[0][s, j], pool[1][s, j]
    return p, q


def moved(T, g, k, pool):
    """the shape of a random query of the pool (which attributes, how wide in ranks), moved to a random record"""
    p, q = empty(T, k)
    S, i = _sets(T, pool), g.integers(0, len(pool[0]), k)
    for t in range(k):
        s = S[i[t]]
        c = T.valid(s)[g.integers(0, len(T.valid(s)))]
        for j in s:
            a, b = pool[0][i[t], j], pool[1][i[t], j]
            lo = int(np.searchsorted(T.sorted[j], a, "left")) if np.isfinite(a) else 0
            hi = int(np.searchsorted(T.sorted[j], b, "right")) - 1 if np.isfinite(b) else T.n - 1
            w, z = max(hi - lo, 0), int(T.rank[j, c])
            f = int(g.integers(0, w + 1))
            p[t, j], q[t, j] = max(_value(T, j, z - f), T.least[j]), _value(T, j, z - f + w)
    return p, q


def widened(T, pool, by):
    """every limit moved outward by a share of the domain (PAW)"""
    p, q = pool[0].copy(), pool[1].copy()
    for j in np.flatnonzero(limited(T, pool).any(0)):
        a, b = T.span(j)
        x, y = np.isfinite(p[:, j]), np.isfinite(q[:, j])
        p[x, j], q[y, j] = np.maximum(down(p[x, j].astype(float) - by * (b - a)), T.least[j]), up(q[y, j].astype(float) + by * (b - a))
    return p, q


def mix(real, made, total):
    """real queries with weight one beside made-up ones that weigh `total` together: (workload, weights)"""
    return join(real, made), np.r_[np.ones(len(real[0])), np.full(len(made[0]), total / len(made[0]))]
