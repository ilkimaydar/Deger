"""Two independent programs give the same blocks."""
import os, sys
import numpy as np
import reference as R
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "second"))
import second as S


def test_second_count():
    for seed in range(6):
        T = R.table(20000, seed, blocks=150)
        q, z = R.some_queries(T, [3, 40, 200][seed % 3], seed), R.some_queries(T, 60, seed + 50)
        w = np.ones(len(q[0])) if seed < 3 else np.random.default_rng(seed).choice([1.0, 0.25, 3.0], len(q[0]))
        L = T.learn(q, w)
        order, start = S.greedy(T.lo, T.hi, q, w, round(L.info["least"] * T.n / T.blocks), lambda j, e: np.argsort(T.hi[j] if e else T.lo[j], kind="stable").astype(np.int32))
        assert len(start) - 1 == L.m and np.array_equal(np.diff(start), L.size) and np.array_equal(S.hits(T.lo, T.hi, order, start, z).sum(1), L.cost(z)[0])


if __name__ == "__main__":
    test_second_count()
    print("PASS test_second_count", flush=True)
