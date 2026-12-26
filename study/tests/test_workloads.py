"""Every source of queries does what its description says."""
import numpy as np
from worth import engine as E, workloads as W
import reference as R


def test_recipes():
    T = R.table(20000, 1, blocks=50)
    for name, (f, S) in W.RECIPES.items():
        for s in S:
            p, q = f(T, np.random.default_rng(3), 200, *s)
            on = W.limited(T, (p, q))
            assert on[:, T.main].all() and not on[:, [T.col("month"), T.col("uncertainty")]].any(), name
            assert (p <= q).all() and (p[:, T.main] >= T.least[T.main]).all() and p.dtype == q.dtype == np.float32
    g = np.random.default_rng(5)
    p, q = W.on_records(T, g, 300, 0.01)
    R_ = W._range(T)
    assert np.allclose(np.median(q[:, T.main] - p[:, T.main], 0), 0.01 * R_, rtol=0.02)
    assert (E.answers(T.lo, T.hi, (p, q)) >= 1).all()                # a window around a record holds it
    p, q = W.log_uniform(T, g, 4000, -3, -1)
    w = np.log10((q[:, T.col("date")] - p[:, T.col("date")]) / R_[T.main.index(T.col("date"))])
    assert -3.01 < w.min() and w.max() < -0.99 and abs(np.median(w[w > -2.9]) + 2) < 0.15
    p, q = W.fixed_area(T, g, 500, 1e-4)
    inside = (p[:, T.main] > np.array([T.span(j)[0] for j in T.main])).all(1) & (q[:, T.main] < np.array([T.span(j)[1] for j in T.main])).all(1)
    v = np.prod((q[:, T.main] - p[:, T.main]) / R_, 1)[inside]
    assert inside.sum() > 50 and np.allclose(np.median(v), 1e-4, rtol=0.02)


def test_share():
    T = R.table(40000, 2, blocks=50)
    x, y, t = T.col("lon"), T.col("lat"), T.col("date")
    for part in (0.001, 0.03):
        n = E.answers(T.lo, T.hi, W.share(T, np.random.default_rng(1), [(x, y, t)] * 80, part))
        assert 0.6 * part * T.n <= np.median(n) <= 3 * part * T.n


def test_statistics_of_a_log():
    T = R.table(20000, 3, blocks=50)
    pool = R.some_queries(T, 60, 4)
    groups = [[T.col(c) for c in g] for g in (("taxon",), ("lon", "lat"), ("date",), ("month",), ("uncertainty",))]
    sets = {tuple(z) for z in W.limited(T, pool)}
    limits = {(j, float(v)) for A in pool for j in range(T.d) for v in A[:, j] if np.isfinite(v)}
    g = np.random.default_rng(1)
    A = W.real_sets(T, g, 300, pool, 0.01)
    assert {tuple(z) for z in W.limited(T, A)} <= sets
    M = W.moved(T, g, 300, pool)
    assert {tuple(z) for z in W.limited(T, M)} <= sets and (M[0] <= M[1]).all()
    for B in (W.real_limits(T, g, 300, pool), W.both_apart(T, g, 300, pool, groups), W.real_limits(T, g, 300, pool, groups)):
        assert {(j, float(v)) for A in B for j in range(T.d) for v in A[:, j] if np.isfinite(v)} <= limits
    on = W.made_sets(g, 40000, 3)
    assert on.any(1).all() and np.allclose(on.mean(0), 4 / 7, atol=0.02)
    B = W.real_limits(T, g, 2000, pool)
    assert not W.limited(T, B)[:, [T.col("month"), T.col("uncertainty")]].any()


def test_rivals_and_mixes():
    T = R.table(20000, 3, blocks=50)
    real = R.some_queries(T, 10, 4)
    p, q = W.widened(T, real, 0.1)
    a, b = np.isfinite(real[0]), np.isfinite(real[1])
    assert np.array_equal(a, np.isfinite(p)) and np.array_equal(b, np.isfinite(q)) and (p <= np.maximum(real[0], T.least)).all() and (q[b] >= real[1][b]).all()
    j = T.col("date")
    lo, hi = T.span(j)
    k = a[:, j] & (real[0][:, j] - 0.1 * (hi - lo) > T.least[j])
    assert k.any() and np.allclose(real[0][k, j] - p[k, j], 0.1 * (hi - lo), rtol=1e-4)
    made = W.on_records(T, np.random.default_rng(0), 100, 0.01)
    (p, q), w = W.mix(real, made, 20)
    assert len(p) == 110 and np.isclose(w[:10].sum(), 10) and np.isclose(w[10:].sum(), 20)
    n = np.random.default_rng(1).permutation(40)
    assert np.array_equal(W.pick(made, n)[0], made[0][n])


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("PASS", k, flush=True)
