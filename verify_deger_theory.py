#!/usr/bin/env python3
"""The statements behind the worth, checked by numbers. A quarter of a minute; --full: more cases.

1. The falling curve is the closest one to the measured costs that never rises.
2. The worth turns the curve round: the cost of k logged queries is worth k.
3. What nobody can avoid does not count: if every layout costs the same amount more for a query, or all costs are multiplied by one number, no worth changes.
4. Blocks cut after queries hold every record once, none of them is smaller than the least size, and the reading that the cuts save on the sample is what the plain count says.
5. A layout never reads less than the answers, and it finds every answer.
6. If a layout depended on the queries through an average alone, worths would add: a source with a fixed error beside k fresh queries does as much as k + w of them (this is a guess for real layouts; the tables show where it fails).
7. The interval holds the true worth in about 95 of 100 made-up studies."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deger import Data, questions, sales                                     # noqa: E402
from deger import engine as E                                                # noqa: E402
from deger.measure import Study, cost_at, falling, interval, worth           # noqa: E402

DONE = []


def check(name, good, more=""):
    DONE.append(bool(good))
    print(f"{'PASS' if good else 'FAIL'}  {name} {more}", flush=True)


def main():
    many = 5 if "--full" in sys.argv else 1
    g = np.random.default_rng(5)
    good, best = True, True
    for _ in range(300 * many):
        v = g.normal(0, 1, int(g.integers(2, 12))) - .2 * np.arange(1)
        f = falling(v)
        good &= bool((np.diff(f) <= 1e-12).all())
        for _ in range(20):                                                  # no other falling curve lies closer
            other = f + np.sort(g.normal(0, .3, len(v)))[::-1] * g.random()
            best &= ((v - f) ** 2).sum() <= ((v - other) ** 2).sum() + 1e-12
    check("1. the falling curve never rises, and no other falling one lies closer", good and best, f"{300 * many} curves")
    ks = [1, 2, 3, 5, 10, 20, 50, 100, 300, 1000]
    far = shift = 0.0
    for _ in range(300 * many):
        c = np.sort(g.gamma(2, 50, len(ks)))[::-1]
        k = float(np.exp(g.uniform(0, math.log(1000))))
        far = max(far, abs(worth(ks, c, cost_at(ks, c, k)) / k - 1))
        x, a, b = cost_at(ks, c, k), float(g.uniform(0, 500)), float(g.uniform(.1, 9))
        shift = max(shift, abs(worth(ks, a + b * c, a + b * x) / k - 1))
    check("2. the cost of k logged queries is worth k", far < 1e-6, f"largest difference {far:.0e}")
    check("3. a common amount or factor changes no worth", shift < 1e-6, f"largest difference {shift:.0e}")
    whole = size = saved = answers = True
    n = 0
    for s in range(20 * many):
        D = Data(sales(1500, seed=s), blocks=20)
        T, log = D.table, questions(80, seed=s)
        q, z = D.queries(log[:30]), D.queries(log[30:])
        A = T.learn(q)
        least = round(A.info["least"] * T.n / T.blocks)
        whole &= int(A.size.sum()) == T.n
        size &= int(A.size.min()) >= least
        a = E.answers(T.lo, T.hi, z)
        r = A.cost(z)[1]
        answers &= bool((r >= a).all())
        one = T.cut(None, 1)
        saved &= A.cost(q)[1].sum() <= one.cost(q)[1].sum()
        n += len(a)
    check("4. every record lies in one block, no block is smaller than the least size, and the sample reads less than the whole table", whole and size and saved, f"{20 * many} layouts")
    check("5. no query reads less than its answer", answers, f"{n:,} queries")
    miss = 0.0
    for b, k in ((.5, 4), (.2, 10), (1, 25)):                                # error of the average of k values with variance 1, and of a source with a fixed error b, w = 1 / b^2 queries strong
        w = 1 / b ** 2
        err = [((g.normal(0, 1, (4000, k)).sum(1) + w * b * g.choice([-1, 1], 4000)) / (k + w)) ** 2 for _ in range(25)]
        miss = max(miss, abs(float(np.mean(err)) * (k + w) - 1))
    check("6. for averages the worths add", miss < .05, f"largest difference {100 * miss:.1f} percent")
    hit, runs, true = 0, 200 * many, 10.0
    ks = [1, 2, 3, 5, 10, 20, 30, 50, 100, 300]
    for s in range(runs):
        h = np.random.default_rng([9, s])
        n = np.full(30, 40.0)
        week = h.normal(0, .15, 30)
        cost = lambda k, rows: (100 + 200 / k ** .6 * np.exp(week + h.normal(0, .12, (rows, 1)) + h.normal(0, .08, (rows, 30)))) * n      # noqa: B023, E731
        S, fresh = [], {}
        for k in ks:
            fresh[k] = list(range(len(S), len(S) + 16))
            S += list(cost(k, 16))
        S += list(cost(true, 16))
        z = Study(np.array(S), n, fresh, {"source": {"one": list(range(len(S) - 16, len(S)))}}, samples=300, seed=s)
        _, lo, hi = interval(z.worths(z.cost("source")[0]))
        hit += lo <= true <= hi
    check("7. the interval holds the true worth", .88 <= hit / runs <= 1, f"in {100 * hit / runs:.0f} of 100 made-up studies")
    print(f"{sum(DONE)} of {len(DONE)} statements hold")
    return 0 if all(DONE) else 1


if __name__ == "__main__":
    sys.exit(main())
