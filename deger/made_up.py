"""Invented data for examples and tests: a table of sales and the queries that its users log. Nothing here comes from a real shop."""
import numpy as np


def sales(n, days=730, seed=0):
    """n invented sales: day, store (100 stores, some much larger than others), amount, customer (20,000 of them), weight in kilograms"""
    g = np.random.default_rng([seed, 11])
    size = 1 / np.arange(1, 101) ** .8
    store = g.permutation(100)[g.choice(100, n, p=size / size.sum())]
    return {"day": np.floor(days * g.random(n) ** .8), "store": store.astype(float), "amount": np.round(np.exp(g.normal(3.2, 1.0, n)), 2),
            "customer": np.floor(20000 * g.random(n) ** 1.5), "weight": np.round(g.gamma(2, 1.5, n), 1)}


def questions(k, days=730, seed=0):
    """k logged queries of invented users in the order of time: most ask for one store and some weeks, a quarter for one customer, some for a week of ten neighboring stores. Nobody limits amount or weight"""
    g = np.random.default_rng([seed, 12])
    favorite = g.permutation(100)[:25]                                       # some stores are asked for again and again
    out = []
    for t in range(k):
        now = days * (.7 + .3 * t / k)                                       # most look at what is recent
        kind, back = g.random(), min(now - 1, g.exponential(60))
        if kind < .55:
            s = float(favorite[min(24, int(g.exponential(6)))]) if g.random() < .7 else float(g.integers(0, 100))
            out.append({"store": (s, s), "day": (float(round(now - back - g.integers(7, 60))), float(round(now - back)))})
        elif kind < .8:
            c = float(np.floor(20000 * g.random() ** 1.5))
            out.append({"customer": (c, c)})
        else:
            a, d = float(g.integers(0, 10) * 10), float(round(now - back))
            out.append({"day": (d - 6, d), "store": (a, a + 9)})
    return out


def windows(columns, k, width=.1, seed=0):
    """the usual made-up workload: k windows with sides of a fixed share of every column, anywhere"""
    g = np.random.default_rng([seed, 13])
    lo, hi = (np.array([f(v) for v in columns.values()]) for f in (np.nanmin, np.nanmax))
    a = lo + g.random((k, len(lo))) * (hi - lo) * (1 - width)
    return [{c: (round(float(x), 2), round(float(x + w), 2)) for c, x, w in zip(columns, row, (hi - lo) * width)} for row in a]
