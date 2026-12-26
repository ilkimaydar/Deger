"""The engine in numpy against plain loops written from the definitions, and against the engine in C++ with which the experiments ran (needs the folder study and g++).   python -m pytest tests"""
import importlib
import os
import shutil
import sys

import numpy as np
import pytest

from deger import engine as E
from deger import table as TB

NAMES, LEAST, UNITS = ["a", "b", "c", "d"], [0, 0, 0, 0], (("a",), ("b",), ("c",), ("d",))
STUDY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "study")


def small(seed, n=None, module=TB):
    """a small table with ties, records with extent and missing values"""
    g = np.random.default_rng(seed)
    n = n or int(g.integers(40, 260))
    lo = np.stack([np.round(g.normal(50, 20, n).clip(0, 100), 1), g.integers(0, 12, n), np.floor(300 * g.random(n) ** 3), g.choice([0, 10, 1000], n)]).astype(np.float32)
    hi = lo.copy()
    wide = g.random(n) < .3
    hi[0, wide] += np.float32(2.5)
    miss = g.random(n) < .06
    lo[1, miss] = hi[1, miss] = -1
    return module.Table(NAMES, lo, hi, LEAST, UNITS, (), int(g.integers(3, max(4, n // 9))), 1)


def some(T, k, seed):
    g = np.random.default_rng([seed, 1])
    p, q = np.full((k, T.d), -np.inf, np.float32), np.full((k, T.d), np.inf, np.float32)
    for i in range(k):
        for j in g.choice(T.d, g.integers(1, 4), replace=False):
            c, w, s = g.integers(0, T.n), float(g.choice([0, 1, 20])), g.integers(0, 3)
            if s != 1:
                p[i, j] = T.lo[j, c] - w
            if s != 2:
                q[i, j] = T.hi[j, c] + w
    return p, q


def meets(lo, hi, p, q):
    return all(a <= y and b >= x for a, b, x, y in zip(lo, hi, p, q))


@pytest.mark.parametrize("seed", range(12))
def test_counts(seed):
    T = small(seed)
    of = np.random.default_rng(seed).integers(0, T.blocks, T.n)
    size = np.bincount(of, minlength=T.blocks)
    lo, hi = E.boxes(T.lo, T.hi, T.blocks, of)
    q = some(T, 25, seed)
    B, R, S, H = E.cost(size, lo, hi, q, True)
    for t, (a, b) in enumerate(zip(*q)):
        hit = [size[v] > 0 and meets([min(T.lo[j][of == v]) for j in range(T.d)], [max(T.hi[j][of == v]) for j in range(T.d)], a, b) for v in range(T.blocks)]
        assert H[t].tolist() == [int(h) for h in hit]
        assert (B[t], R[t], S[t]) == (sum(hit), sum(s for s, h in zip(size, hit) if h), sum(h and not (v and hit[v - 1]) for v, h in enumerate(hit)))
        assert E.answers(T.lo, T.hi, (q[0][t:t + 1], q[1][t:t + 1]))[0] == sum(meets(T.lo[:, i], T.hi[:, i], a, b) for i in range(T.n))


def plain(T, p, q, w, least):
    """the greedy cuts with plain loops: a part is cut where the (record, query) pairs that have to be read fall most; both halves keep `least` records"""
    out = []

    def go(R, act):
        m, best = len(R), (0, None)
        if m >= 2 * least and act:
            for j in range(T.d):
                use = [t for t in act if np.isfinite(p[t, j]) or np.isfinite(q[t, j])]
                free = sum(w[t] for t in act) - sum(w[t] for t in use)
                for upper in (False, True):                          # the cuts below a lower limit come before those above an upper limit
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


@pytest.mark.parametrize("seed", range(12))
def test_greedy_cuts(seed):
    T = small(seed)
    p, q = some(T, int(np.random.default_rng(seed).integers(1, 14)), seed)
    A = T.learn((p, q))
    least = round(A.info["least"] * T.n / T.blocks)
    parts, want = plain(T, p, q, [1] * len(p), least), []
    for R in parts:                                                  # every part is cut into blocks of about 4/3 `least` records in the order of the table
        k = max(1, int(len(R) / (4 * least / 3) + .5))
        want += [R[len(R) * v // k:len(R) * (v + 1) // k] for v in range(k)]
    assert A.size.tolist() == [len(r) for r in want]
    assert all(A.lo[v].tolist() == T.lo[:, r].min(1).tolist() and A.hi[v].tolist() == T.hi[:, r].max(1).tolist() for v, r in enumerate(want))
    assert min(A.size) >= min(least, T.n) and abs(A.m - T.blocks) <= max(.02 * T.blocks, T.blocks)      # so many trees are tried until the number of blocks fits


def test_curves_and_trees():
    x, y = (a.ravel().astype(np.uint16) << 13 for a in np.meshgrid(np.arange(8), np.arange(8)))
    o = np.argsort(E.hilbert([x, y], 3))
    assert (np.abs(np.diff((x >> 13)[o].astype(int))) + np.abs(np.diff((y >> 13)[o].astype(int)))).max() == 1
    z = E.weave([x, y], [0, 1] * 3)
    assert z.tolist() == [sum((int(a >> 13) >> b & 1) << (2 * b + 1) | (int(c >> 13) >> b & 1) << (2 * b) for b in range(3)) for a, c in zip(x, y)]
    g = np.random.default_rng(3)
    r = np.stack([g.permutation(100), g.permutation(100)]).astype(np.uint32)
    of = E.kd(r, 7)
    assert sorted(np.bincount(of)) == [14] * 5 + [15] * 2 and r[0][of < 3].max() < r[0][of >= 3].min()
    w = E.widths(r, r[:, :5].T.copy(), np.array([1, 2, 3, 3, 3]), np.array([10, 10, 10, 1, 100]))
    for t, (m, k) in enumerate(((1, 10), (2, 10), (3, 10), (3, 1), (3, 100))):
        far = sorted(max(abs(int(r[j, i]) - int(r[j, t])) for j in range(2) if m >> j & 1) for i in range(100))
        assert w[t] == far[k - 1]


@pytest.mark.skipif(not (os.path.isdir(STUDY) and shutil.which("g++")), reason="needs the folder study and g++")
def test_same_layouts_as_the_engine_of_the_experiments(tmp_path, monkeypatch):
    monkeypatch.setenv("WORTH_ENGINE", str(tmp_path / "engine.so"))
    monkeypatch.syspath_prepend(STUDY)
    for m in [m for m in sys.modules if m == "worth" or m.startswith("worth.")]:
        monkeypatch.delitem(sys.modules, m)
    C, TC = importlib.import_module("worth.engine"), importlib.import_module("worth.table")
    for seed in range(40):
        A, B = small(seed, 40 + 40 * seed), small(seed, 40 + 40 * seed, TC)
        assert np.array_equal(A.origin, B.origin) and np.array_equal(A.median_tree().lo, B.median_tree().lo)
        for rule in list(A.orders().values())[::9]:
            assert np.array_equal(A.order(rule), B.order(rule))
        g = np.random.default_rng(seed)
        for k in (1, 5, 60):
            q, w, o = some(A, k, seed + k), g.random(k) + .1, A.order(("weave", A.main * 16))
            (a, a2), (b, b2) = (T.learn(q, w, order=o) for T in (A, B))
            assert a.info == b.info and all(np.array_equal(x, y) for x, y in ((a.size, b.size), (a.lo, b.lo), (a.hi, b.hi), (a2.lo, b2.lo), (a2.hi, b2.hi)))
            z = some(A, 20, seed)
            assert all(np.array_equal(x, y) for x, y in zip(a.cost(z, True), b.cost(z, True))) and np.array_equal(E.answers(A.lo, A.hi, z), C.answers(B.lo, B.hi, z))
        c, mask, want = A.rank[:, g.integers(0, A.n, 6)].T.copy(), g.integers(1, 16, 6).astype(np.uint32), g.integers(1, A.n, 6)
        assert np.array_equal(E.widths(A.rank, c, mask, want), C.widths(B.rank, c, mask, want))


def test_sources_are_those_of_the_experiments():
    if not os.path.isdir(STUDY):
        pytest.skip("the folder study is not here")
    for f in ("table.py", "workloads.py", "measure.py"):
        with open(os.path.join(STUDY, "worth", f), encoding="utf-8") as a, open(os.path.join(os.path.dirname(E.__file__), f), encoding="utf-8") as b:
            assert a.read() == b.read()
