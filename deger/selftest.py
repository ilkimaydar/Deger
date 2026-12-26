"""python -m deger.selftest: ten seconds, no file needed"""
import sys

import numpy as np

from . import __version__, engine as E, price, questions, recipe, sales, windows
from .core import Data
from .measure import falling, worth


def main():
    done = []

    def check(name, good):
        done.append(bool(good))
        print(f"{'PASS' if good else 'FAIL'}  {name}", flush=True)
    table, log = sales(6000, seed=3), questions(800, seed=3)
    D = Data(table, blocks=30)
    T, q = D.table, D.queries(log[400:460])
    for how, L in (("cut after 50 logged queries", T.learn(D.queries(log[:50]))), ("on a Hilbert curve", T.cut())):
        of = np.repeat(np.arange(L.m), L.size)
        blk, rec, _ = L.cost(q)
        want = []
        hit = [np.flatnonzero(np.all((T.lo <= b[:, None]) & (T.hi >= a[:, None]), 0)) for a, b in zip(*q)]
        check(f"layout {how}: {L.m} blocks hold all {len(of):,} records, and no query reads less than its answer", L.size.sum() == T.n and all(r >= len(h) for r, h in zip(rec, hit)))
        for a, b in zip(*q):
            want.append(sum(s for lo, hi, s in zip(L.lo, L.hi, L.size) if all(x <= v and y >= u for x, y, u, v in zip(lo, hi, a, b))))
        check(f"layout {how}: records read equal plain loops", np.array_equal(rec, want))
    c = np.array([9.0, 5, 1])
    check("the falling curve and the worth, by hand", falling([9, 5, 7, 2]).tolist() == [9, 6, 6, 2] and abs(worth([1, 10, 100], c, 7) - 10 ** .5) < 1e-9 and worth([1, 10, 100], c, 9) == .5 and worth([1, 10, 100], c, .5) == 200)
    r = price(table, log, {"windows anywhere": windows(table, 500, seed=1), "forty logged queries": log[10:50]}, blocks=30, recipes=False, draws=10)
    print("\n".join("      " + x for x in str(r).split("\n")))
    check("more logged queries, less reading", r.curve[0] > r.curve[-1] and r.asked < r.curve[-1])
    check("forty logged queries are worth about forty, windows anywhere much less", 12 < r["forty logged queries"].worth < 120 and r["windows anywhere"].worth < 5)
    made = recipe(table, together=[("store", "customer")])
    share = [np.mean([c in q for q in made]) for c in table]
    check("a workload to begin with: every column in about half of a thousand queries, no query without a limit, grouped columns together", min(map(len, made)) > 0 and all(.45 < x < .62 for x in share) and all(("store" in q) == ("customer" in q) for q in made))
    bad = 0
    for f in (lambda: price(table, log[:20]), lambda: price({"a": ["x", "y"]}, log), lambda: D.queries([{"color": (1, 2)}]), lambda: D.queries([{"day": (5, 1)}]), lambda: price(table, log, layouts={"mine": np.arange(6000)}, blocks=30, recipes=False), lambda: Data(table, blocks=5000), lambda: price(table, log, recipes=["windows"]), lambda: recipe(table, together=[("day", "color")])):
        try:
            f()
        except ValueError:
            bad += 1
    check("eight kinds of wrong input are refused in words", bad == 8)
    check("places on a Hilbert curve: neighbors lie side by side", _neighbors())
    print(f"{sum(done)} of {len(done)} checks passed, deger {__version__}")
    return 0 if all(done) else 1


def _neighbors():
    x, y = (a.ravel().astype(np.uint16) << 12 for a in np.meshgrid(np.arange(16), np.arange(16)))
    o = np.argsort(E.hilbert([x, y], 4))
    return (np.abs(np.diff((x >> 12)[o].astype(int))) + np.abs(np.diff((y >> 12)[o].astype(int))) == 1).all()


if __name__ == "__main__":
    sys.exit(main())
