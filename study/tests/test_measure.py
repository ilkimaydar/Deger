"""The estimators on data with a known answer."""
import numpy as np
from worth import measure as M


def test_falling():
    assert np.allclose(M.falling([5, 4, 3]), [5, 4, 3]) and np.allclose(M.falling([1, 3, 2]), [2, 2, 2]) and np.allclose(M.falling([5, 1, 3, 2]), [5, 2, 2, 2])
    g = np.random.default_rng(0)
    for _ in range(50):                                              # against the min-max formula
        v = g.random(9)
        c = np.r_[0, np.cumsum(v)]
        m = lambda i, j: (c[j + 1] - c[i]) / (j + 1 - i)
        w = [min(max(m(i, j) for j in range(t, 9)) for i in range(t + 1)) for t in range(9)]
        assert np.allclose(M.falling(v), w)


def test_worth():
    ks, c = [1, 10, 100, 1000], np.array([40.0, 30, 20, 10])
    assert np.isclose(M.worth(ks, c, 30), 10) and np.isclose(M.worth(ks, c, 25), 10 ** 1.5) and M.worth(ks, c, 41) == 0.5 and M.worth(ks, c, 9) == 2000 and np.isclose(M.cost_at(ks, c, 10 ** 1.5), 25)
    for a, b in ((3.0, 0.0), (0.2, 7.0)):                            # a factor and a cost that every layout pays change nothing
        assert np.isclose(M.worth(ks, a * c + b, a * 23 + b), M.worth(ks, c, 23))


def known(seed, weeks=52, spread=0.15, reps=24):
    """asked queries with a cost that falls like k to the power -0.4 above a floor; a source that is worth exactly 40 queries, another worth 300"""
    g = np.random.default_rng(seed)
    n = g.integers(20, 120, weeks)
    level = np.exp(g.normal(0, 0.4, weeks))                          # weeks differ in how dear their queries are
    f = lambda k: 70 + 130 * k ** -0.4
    S, fresh, sources = [], {}, {}

    def add(mean, r):
        S.append(n * level * mean * np.exp(g.normal(0, spread / 3, weeks)) * np.exp(g.normal(0, r)))
        return len(S) - 1
    for k in (1, 2, 3, 5, 10, 20, 30, 50, 100, 200, 300, 500, 1000):
        fresh[k] = [add(f(k), spread * k ** -0.25) for _ in range(reps)]
    sources["forty"] = {"good": [add(f(40), 0.02) for _ in range(3)], "bad": [add(1.3 * f(40), 0.02) for _ in range(3)]}
    sources["three hundred"] = {"only": [add(f(300), 0.02) for _ in range(3)]}
    return M.Study(np.array(S), n, fresh, sources, samples=400, seed=seed)


def test_interval_holds_the_known_worth():
    inside, width = 0, []
    for seed in range(20):
        Z = known(seed)
        c, setting = Z.cost("forty")
        v, lo, hi = M.interval(Z.worths(c))
        assert setting == "good"
        inside += lo <= 40 <= hi
        width.append(hi / lo)
        assert M.verdict(Z.worths(Z.cost("three hundred")[0]), 50) == "refuted"
    assert inside >= 17 and np.median(width) < 4, (inside, np.median(width))


def test_verdicts():
    v = np.r_[1.0, np.linspace(0.8, 1.2, 1001)]
    assert M.verdict(v, 1.3) == "held" and M.verdict(v, 0.7) == "refuted" and M.verdict(v, 1.0) == "open" and M.verdict(v, 1.3, "above") == "refuted" and M.verdict(v, 0.7, "above") == "held"
    assert M.p_value(v, 1.3) < 0.01 and M.p_value(v, 1.0) > 0.9
    h = M.holm(dict(a=0.01, b=0.04, c=0.03))
    assert np.isclose(h["a"], 0.03) and np.isclose(h["c"], 0.06) and np.isclose(h["b"], 0.06)


def test_law_of_mixing():
    """if cost rises with the mean squared error of a weighted average, the best total weight of a source beside k queries is its worth w, and the mix is as good as k + w"""
    g = np.random.default_rng(4)
    for _ in range(2000):
        s2, b2, k = g.uniform(0.1, 10), g.uniform(1e-3, 3), int(g.integers(1, 200))
        w = s2 / b2
        err = lambda W: (k * s2 + W * W * b2) / (k + W) ** 2
        t = np.linspace(0, 6 * w, 4001)
        assert abs(t[np.argmin(err(t))] - w) <= 6 * w / 4000 + 1e-9 and np.isclose(err(w), s2 / (k + w))
    n, k, w = 4000, 20, 30                                           # and by simulation: averages of k real values beside a source with a fixed error
    b = 1 / np.sqrt(w)
    x = (g.normal(0, 1, (n, k)).sum(1) + w * b) / (k + w)
    assert np.isclose((x ** 2).mean(), 1 / (k + w), rtol=0.1)


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("PASS", k, flush=True)
