"""Recipes with varying sets of attributes: which attributes are limited, how often, and that every recipe keeps its own rule on the chosen ones."""
import collections
import numpy as np
from worth import engine as E, varied as V, workloads as W
import reference as R


def test_sets():
    T = R.table(4000, 5)
    m = len(T.main)
    on = V.any_number(T, np.random.default_rng(1), 40000)
    n = np.bincount(on.sum(1), minlength=m + 1) / len(on)
    assert n[0] == 0 and np.abs(n[1:] - 1 / m).max() < 0.01 and np.abs(on.mean(0) - on.mean()).max() < 0.01
    on = V.any_groups(T, np.random.default_rng(2), 40000)
    groups = [[T.main.index(j) for j in u] for u in T.units]
    assert on.any(1).all() and all((on[:, g].all(1) == on[:, g].any(1)).all() for g in groups)
    want = 0.5 / (1 - 0.5 ** len(groups))
    assert all(abs(on[:, g[0]].mean() - want) < 0.01 for g in groups)


def test_recipes():
    T = R.table(6000, 6)
    for name, (f, S) in V.RECIPES.items():
        for s in S:
            p, q = f(T, np.random.default_rng(3), 200, *s)
            a, b = f(T, np.random.default_rng(3), 200, *s)
            assert np.array_equal(p, a) and np.array_equal(q, b)      # the same random numbers, the same queries
            L = W.limited(T, (p, q))
            assert L.any(1).all() and not L[:, [j for j in range(T.d) if j not in T.main]].any() and len({tuple(z) for z in L.tolist()}) > 3, name
            assert (p <= q).all()
        r = name.split(";")[0]
        full = W.RECIPES[r][0](T, np.random.default_rng(4), 200, *S[0])
        assert W.limited(T, full)[:, T.main].all()                   # the nine recipes themselves limit all main attributes
    p, q = V.RECIPES["fixed share of records; 1 to 4 attributes"][0](T, np.random.default_rng(5), 200, 0.01)
    n = E.answers(T.lo, T.hi, (p, q))
    assert 0.5 * 60 <= np.median(n) <= 4 * 60, np.median(n)           # one percent of 6,000 records, ties and boxes with extent add some
    p, q = V.RECIPES["windows anywhere; 1 to 4 attributes"][0](T, np.random.default_rng(6), 2000, 0.1)
    for j in T.main:
        i = np.isfinite(p[:, j])
        a, b = T.span(j)
        assert ((q[i, j] - p[i, j]) <= 0.1001 * (b - a) + 1e-3).all() and ((q[i, j] - p[i, j]) > 0.099 * (b - a)).mean() > 0.8


if __name__ == "__main__":
    for f in (test_sets, test_recipes):
        f()
        print("PASS", f.__name__, flush=True)
