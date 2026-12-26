"""The engine against plain loops on small random tables with ties, missing values and boxes with extent."""
import numpy as np
from worth import engine as E, table as TB, workloads as W
import reference as R


def test_cost_and_answers():
    for seed in range(5):
        T = R.table(700, seed)
        p, q = R.some_queries(T, 40, seed + 50)
        L = T.cut(np.random.default_rng(seed).permutation(T.n).astype(np.int32))
        place = np.random.default_rng(seed).permutation(T.n)
        of = np.empty(T.n, int)
        start = [T.n * v // T.blocks for v in range(T.blocks + 1)]
        for v in range(T.blocks):
            of[place[start[v]:start[v + 1]]] = v
        got = np.stack(L.cost((p, q)), 1)
        assert np.array_equal(got, R.cost(T, of, T.blocks, p, q))
        count = E.answers(T.lo, T.hi, (p, q))
        assert count.tolist() == [sum(R.meets(T.lo[:, i], T.hi[:, i], a, b) for i in range(T.n)) for a, b in zip(p, q)]
        assert (got[:, 1] >= count).all()
        hit = L.cost((p, q), hits=True)[3]
        assert np.array_equal(hit.sum(1), got[:, 0])


def test_greedy():
    for seed in range(12):
        T = R.table(500, seed)
        p, q = R.some_queries(T, 25 if seed % 2 else 8, seed + 9)
        w = np.ones(len(p)) if seed < 6 else np.random.default_rng(seed).choice([0.25, 1.0, 3.0], len(p))
        L = T.learn((p, q), w, first=20 * T.blocks / T.n, tries=1)
        parts = R.greedy(T, p, q, np.rint(w * TB.UNIT).astype(int).tolist(), 20)
        of, b = R.blocks_of(parts, 20, T.n)
        assert L.info["parts"] == len(parts) and L.m == b and np.array_equal(L.size, np.bincount(of))
        assert np.array_equal(np.stack(L.cost((p, q)), 1), R.cost(T, of, b, p, q))
        z = R.some_queries(T, 30, seed + 99)
        assert np.array_equal(np.stack(L.cost(z), 1), R.cost(T, of, b, *z))


def test_other_order_inside_parts():
    for seed in range(4):
        T = R.table(900, seed)
        p, q = R.some_queries(T, 3, seed + 2)
        o = np.random.default_rng(seed).permutation(T.n).astype(np.int32)
        A, B = T.learn((p, q), first=0.5, tries=1, order=o)
        least = round(0.5 * T.n / T.blocks)
        parts = R.greedy(T, p, q, [TB.UNIT] * 3, least)
        place = np.empty(T.n, int)
        place[o] = np.arange(T.n)
        z = R.some_queries(T, 30, seed + 99)
        assert np.array_equal(np.stack(A.cost(z), 1), R.cost(T, *R.blocks_of(parts, least, T.n), *z))
        assert np.array_equal(np.stack(B.cost(z), 1), R.cost(T, *R.blocks_of([x[np.argsort(place[x])] for x in parts], least, T.n), *z))


def test_wanted_number_of_blocks():
    T = R.table(20000, 3, blocks=200)
    for k in (1, 5, 40, 300):
        L = T.learn(R.some_queries(T, k, k))
        assert abs(L.m / 200 - 1) <= (0.02 if k < 300 else 0.04) and L.size.sum() == T.n and L.size.min() >= int(L.info["least"] * T.n / 200) - 1 and L.size.max() <= 2 * L.info["least"] * T.n / 200, (k, L.info)
    assert T.cut().m == 200 and T.median_tree().m == 200


def test_weight_is_a_count():
    """a query of weight three gives the same layout as the query three times"""
    for seed in range(4):
        T = R.table(600, seed + 20)
        p, q = R.some_queries(T, 12, seed)
        w = np.random.default_rng(seed).integers(1, 4, 12)
        i = np.repeat(np.arange(12), w)
        A, B = T.learn((p, q), w, tries=1), T.learn((p[i], q[i]), tries=1)
        assert np.array_equal(A.size, B.size) and np.array_equal(A.lo, B.lo) and np.array_equal(A.hi, B.hi)


def test_orders():
    T = R.table(400, 1)
    X = [np.repeat(np.arange(16), 16).astype(np.uint16) << 12, np.tile(np.arange(16), 16).astype(np.uint16) << 12]
    o = np.argsort(E.hilbert(X, 4))
    assert len(np.unique(E.hilbert(X, 4))) == 256 and all(abs(int(X[0][a] >> 12) - int(X[0][b] >> 12)) + abs(int(X[1][a] >> 12) - int(X[1][b] >> 12)) == 1 for a, b in zip(o[:-1], o[1:]))
    L = T.orders()
    assert len(L) == 60
    for rule in L.values():
        assert sorted(T.order(rule).tolist()) == list(range(T.n))
    key = [T.rank[T.col("taxon")], T.rank[T.col("date")]]
    s = T.order(L["sort taxon > date > lon+lat"])
    r = [(int(T.r16[T.col("taxon")][i]), int(T.r16[T.col("date")][i])) for i in s]
    assert r == sorted(r) and key[0].shape == (400,)
    Z = TB.Table(R.NAMES, T.lo, T.hi, R.LEAST, (("taxon",), ("lon",), ("lat",), ("date",)), (), 25, 2)
    assert len(Z.orders()) == 60


def test_median_tree():
    T = R.table(1000, 4, blocks=16)
    r = [np.argsort(np.argsort(T.rank[j], kind="stable")) for j in T.main]
    of = np.empty(T.n, int)

    def go(ids, b, first, t):
        if b == 1:
            of[ids] = first
            return
        s = ids[np.argsort(r[t % 4][ids])]
        c = len(ids) * (b // 2) // b
        go(s[:c], b // 2, first, t + 1), go(s[c:], b - b // 2, first + b // 2, t + 1)
    go(np.arange(T.n), 16, 0, 0)
    z = R.some_queries(T, 50, 5)
    assert np.array_equal(np.stack(T.median_tree().cost(z), 1), R.cost(T, of, 16, *z))


def test_widths():
    for n in (3000, 300000):
        g = np.random.default_rng(n)
        r = np.stack([g.permutation(n) for _ in range(3)]).astype(np.uint32)
        k = 25
        z, mask, want = g.integers(0, n, (k, 3)).astype(np.uint32), g.integers(1, 8, k).astype(np.uint32), g.choice([1, 2, 10, 500, n // 3], k)
        w = E.widths(np.ascontiguousarray(r), z, mask, want.astype(np.int64))
        for t in range(k):
            on = [j for j in range(3) if mask[t] >> j & 1]
            D = np.max([np.abs(r[j].astype(np.int64) - int(z[t, j])) for j in on], axis=0)
            assert w[t] == np.sort(D)[want[t] - 1]


def test_same_answer_with_any_number_of_threads():
    a, b = R.table(3000, 8, threads=1), R.table(3000, 8, threads=5)
    g, h = np.random.default_rng(1), np.random.default_rng(1)
    for name, (f, S) in W.RECIPES.items():
        x, y = f(a, g, 40, *S[0]), f(b, h, 40, *S[0])
        assert np.array_equal(x[0], y[0]) and np.array_equal(x[1], y[1]), name


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("PASS", k, flush=True)
