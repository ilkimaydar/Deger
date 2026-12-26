"""price() against its definition in plain loops, and everything that a user can give it.   python -m pytest tests"""
import math

import numpy as np
import pytest

import deger
from deger import Data, price, questions, read_queries, read_table, sales, windows
from deger import engine as E
from deger.__main__ import main


def matches(columns, q):
    n = len(next(iter(columns.values())))
    out = []
    for i in range(n):
        ok = True
        for c, (a, b) in q.items():
            v = columns[c][i]
            ok &= not math.isnan(v) and (a is None or v >= a) and (b is None or v <= b)
        out.append(ok)
    return out


def test_queries_mean_what_they_say():
    """a record without a value meets no limit, both ends count, and large numbers such as seconds since 1970 stay exact enough"""
    g = np.random.default_rng(1)
    T = {"time": 1.7e9 + g.integers(0, 10 ** 6, 400) * 1.0, "x": np.where(g.random(400) < .1, np.nan, g.integers(0, 9, 400) * 1.0), "y": g.normal(0, 1e-3, 400)}
    D = Data(T, blocks=20)
    Q = [{"x": (3, 5)}, {"x": (None, 4)}, {"x": (4, None)}, {"x": 7}, {"time": (1.7e9 + 5e5, None), "y": (0, None)}, {"y": (T["y"][3], T["y"][3])}, {"x": (None, None)}, {"x": (20, 30)}]
    got = E.answers(D.table.lo, D.table.hi, D.queries(Q))
    want = [sum(matches(T, {c: (v if isinstance(v, tuple) else (v, v)) for c, v in q.items()})) for q in Q]
    want[6] = 400                                                            # nothing is limited
    assert got[[0, 1, 2, 3, 5, 6, 7]].tolist() == [want[i] for i in (0, 1, 2, 3, 5, 6, 7)] and 0 <= got[4] - want[4] <= 2
    words = D.words(D.queries(Q[:1]))[0]
    assert words == {"x": (3.0, 5.0)}


def test_price_equals_plain_loops():
    T, L = sales(900, seed=5), questions(160, seed=5)
    mine = windows(T, 60, .3, seed=2)
    r = price(T, L, {"mine": mine}, blocks=12, recipes=False, draws=3, groups=8, seed=4)
    D = Data(T, blocks=12, seed=4)
    later = D.queries(L[80:])

    def read(q):
        A = D.table.learn(q)
        return np.mean([sum(s for a, b, s in zip(A.lo, A.hi, A.size) if all(x <= v and y >= u for x, y, u, v in zip(a, b, p_, q_))) for p_, q_ in zip(*later)])
    first = D.queries(L[:80])
    curve = []
    for k in r.ks:
        c = []
        for t in range(3):
            i = np.sort(np.random.default_rng([4, 3, k, t]).permutation(80)[:k])
            c.append(read((first[0][i], first[1][i])))
        curve.append(np.mean(c))
    fall = list(curve)                                                       # the falling curve: means over the longest stretches that do not fall
    n = len(fall)
    fit = [min(max(np.mean(curve[a:b + 1]) for b in range(i, n)) for a in range(i + 1)) for i in range(n)]
    assert np.allclose(r.curve, fit) and r.ks == [k for k in deger.core.KS if k <= 44]
    c = read(D.queries(mine))
    assert abs(r["mine"].read - c) < 1e-9
    if c >= fit[0]:
        want = .5
    elif c < fit[-1]:
        want = 2 * r.ks[-1]
    else:
        j = next(i for i, y in enumerate(fit) if y <= c)
        want = r.ks[j - 1] * (r.ks[j] / r.ks[j - 1]) ** ((fit[j - 1] - c) / (fit[j - 1] - fit[j]))
    assert abs(r["mine"].worth - want) < 1e-6 * want and r["mine"].low <= r["mine"].worth <= r["mine"].high
    best = min(np.mean([sum(s for a, b, s in zip(A.lo, A.hi, A.size) if all(x <= v and y >= u for x, y, u, v in zip(a, b, p_, q_))) for p_, q_ in zip(*later)]) for A in (D.table.cut(D.table.order(o)) for o in D.general().values()))
    assert abs(r["no query: best general order"].read - best) < 1e-9
    assert abs(r.asked - np.mean([sum(matches(T, {c: v if isinstance(v, tuple) else (v, v) for c, v in q.items()})) for q in L[80:]])) < 1e-9


def test_logged_queries_price_themselves():
    """k logged queries are worth about k: the middle of twenty random samples"""
    T, L = sales(4000, seed=6), questions(900, seed=6)
    g = np.random.default_rng(1)
    made = {f"sample {i}": [L[j] for j in g.permutation(450)[:20]] for i in range(20)}
    r = price(T, L, made, blocks=40, recipes=False, draws=20, seed=2)
    assert 10 < np.median([r[n].worth for n in made]) < 40


def test_no_worth_where_logged_queries_do_harm():
    """the queries to learn from limit one column and the later ones another: the more of the former, the more a later query reads, and no number of them is a fair price"""
    g = np.random.default_rng(3)
    T = {"a": g.random(4000), "b": g.random(4000)}

    def ask(c, n):
        return [{c: (x, x + .05)} for x in g.random(n) * .95]
    made = {"made up": ask("b", 100)}
    r = price(T, ask("a", 200) + ask("b", 100), made, learn=200, blocks=40, recipes=False, draws=4)
    assert r.measured[-1] > r.measured[0] and all(math.isnan(x) for p in r.prices for x in (p.worth, p.low, p.high))
    assert str(r).count("no worth") == len(r.prices) + 1 and "do harm" in str(r) and f"{r.measured[0]:,.0f} after one" in str(r)
    r = price(T, ask("b", 300), made, learn=200, blocks=40, recipes=False, draws=4)
    assert r.measured[-1] < r.measured[0] and not any(math.isnan(x) for p in r.prices for x in (p.worth, p.low, p.high)) and "no worth" not in str(r)
    # the example of the front page, and the same with a limit that so few records meet that logged queries do harm
    day = np.datetime64("2026-01-01") + np.random.default_rng(0).integers(0, 300, 5000)
    for limit, harm in ((100, False), (200, True)):
        log = [{"day": (d - np.timedelta64(7, "D"), d)} if i % 3 else {"price": (limit, None)} for i, d in enumerate(day[::25])]
        p = price({"day": day, "price": np.random.default_rng(1).gamma(2, 30, 5000)}, log, blocks=50, recipes=False)["no query: best general order"]
        assert math.isnan(p.worth) == harm == ("no worth" in repr(p))


def test_own_layout_and_sample():
    T, L = sales(6000, seed=7), questions(400, seed=7)
    by_day = np.empty(6000, int)
    by_day[np.argsort(T["day"], kind="stable")] = np.arange(6000) * 30 // 6000
    r = price(T, L, layouts={"stored by day": by_day}, blocks=30, recipes=False, draws=4)
    D = Data(T, blocks=30)
    lo, hi = (np.array([[f(T[c][by_day == v]) for c in T] for v in range(30)]) for f in (np.min, np.max))
    want = np.mean([sum(200 for a, b in zip(lo, hi) if all(b[list(T).index(c)] >= (x if x is not None else -1) and a[list(T).index(c)] <= (y if y is not None else 1e99) for c, (x, y) in q.items())) for q in L[200:]])
    assert abs(r["stored by day"].read - want) < 1e-6 and D.records == 6000
    half = price(T, L, layouts={"stored by day": by_day}, blocks=30, recipes=False, draws=4, sample=3000)
    assert half.records == 6000 and .6 < half["stored by day"].read / want < 1.2


def test_recipes():
    T = sales(3000, seed=8)
    for n, settings in deger.RECIPES.items():
        q = deger.recipe(T, n, settings[0], k=20, seed=3, vary=False)
        assert len(q) == 20 and all(set(x) == set(T) and all(a <= b for a, b in x.values()) for x in q), n
    r = price(T, questions(200, seed=8), blocks=20, recipes=["windows on records", "random pairs"], vary=False, draws=3, seeds=1, made=50)
    assert {p.name for p in r.prices} == {"recipe: windows on records", "recipe: random pairs", "best recipe", "no query: best general order"}
    assert r["best recipe"].read == min(r["recipe: windows on records"].read, r["recipe: random pairs"].read)


def test_made_up_sets():
    """every group of columns stands in a query with probability one half, at least one; the windows keep the width of the recipe; grouped columns come together"""
    T = sales(3000, seed=8)
    q = deger.recipe(T, "windows anywhere", .1, k=6000, seed=4)
    n = np.bincount([len(x) for x in q], minlength=6)
    want = 6000 * np.array([0, 5, 10, 10, 5, 1]) / 31
    assert len(q) == 6000 and n[0] == 0 and (abs(n - want) < 5 * np.sqrt(want + 1)).all()
    for c in T:
        w = np.array([b - a for x in q if c in x for a, b in [x[c]]])
        assert abs(len(w) - 6000 * 16 / 31) < 200 and w.max() <= .1001 * np.ptp(T[c]) + 1e-3 and (w > .099 * np.ptp(T[c])).mean() > .8
    q = deger.recipe(T, "windows on records", .1, k=3000, seed=4, together=[("store", "customer")])
    assert all(("store" in x) == ("customer" in x) for x in q) and abs(sum("store" in x for x in q) - 3000 * 8 / 15) < 150
    assert q == deger.recipe(T, "windows on records", .1, k=3000, seed=4, together=("store", "customer"))
    r = price(T, questions(200, seed=8), blocks=20, recipes=["windows on records"], draws=3, seeds=1, made=50)
    assert {p.name for p in r.prices} == {"recipe: windows on records", "recipe: windows on records, some columns", "best recipe", "no query: best general order"}
    assert r["best recipe"].read == min(p.read for p in r.prices if p.name.startswith("recipe: "))
    assert r["recipe: windows on records"].read == price(T, questions(200, seed=8), blocks=20, recipes=["windows on records"], vary=False, draws=3, seeds=1, made=50)["recipe: windows on records"].read
    r = price({"store": T["store"]}, [{"store": q["store"]} for q in questions(300, seed=8) if "store" in q], blocks=20, recipes=["windows on records"], draws=3, seeds=1, made=50)
    assert {p.name for p in r.prices} == {"recipe: windows on records", "best recipe", "no query: best general order"}


def test_made_up_sets_are_those_of_the_experiments():
    """taxon, place and date in groups: the same queries as from the rule of the experiments, number for number"""
    from deger import core, table, varied, workloads
    g = np.random.default_rng(2)
    D = deger.Data({c: g.gamma(2, 9, 4000) for c in ("taxon", "lon", "lat", "date")}, blocks=20)
    T, f = D.table, workloads.RECIPES["windows anywhere"][0]
    U = table.Table(D.names, T.lo[:, np.argsort(T.origin)], T.hi[:, np.argsort(T.origin)], [0.0] * 4, [("taxon",), ("lon", "lat"), ("date",)], (), 20, 2)
    here = varied.vary(f, core._sets(core._groups(D.names, [("lon", "lat")])))(T, np.random.default_rng(5), 1000, .05)
    there = varied.vary(f, varied.any_groups)(U, np.random.default_rng(5), 1000, .05)
    assert all(np.array_equal(a, b) for a, b in zip(here, there)) and np.isfinite(here[0][:, 1]).sum() == np.isfinite(here[0][:, 2]).sum()


def test_a_workload_without_a_log(tmp_path, capsys):
    """recipe(table) and --make: the same queries, dates as dates, and they come back from the file"""
    T = sales(3000, seed=8)
    T = {"day": np.datetime64("2026-01-01") + T["day"].astype(int), "store": T["store"]}
    q = deger.recipe(T)
    assert len(q) == 1000 and all(isinstance(x, np.datetime64) for one in q if "day" in one for x in one["day"])
    with open(tmp_path / "t.csv", "w") as f:
        f.write("day,store,name\n" + "\n".join(f"{a},{b},x" for a, b in zip(*T.values())))
    assert main([str(tmp_path / "t.csv"), "--make", str(tmp_path / "m.csv")]) == 0 and "day, store" in capsys.readouterr().out
    back, D = deger.read_queries(str(tmp_path / "m.csv")), deger.Data(T)
    assert all(np.allclose(a, b, atol=2, equal_nan=True) for a, b in zip(D.queries(back), D.queries(q)))
    assert main([str(tmp_path / "t.csv"), "--make", str(tmp_path / "s.csv"), "--columns", "store"]) == 0 and {c for x in deger.read_queries(str(tmp_path / "s.csv")) for c in x} == {"store"}
    assert main([str(tmp_path / "t.csv"), "l.csv", "--make", "m.csv"]) == 1 and main([str(tmp_path / "t.csv"), "--make", str(tmp_path / "m.csv"), "--together", "day,shop"]) == 1


def test_wrong_input():
    T, L = sales(500, seed=9), questions(100, seed=9)
    for f in (lambda: price(T, L[:10]), lambda: price({"a": ["x"] * 500}, L), lambda: price({**T, "z": np.arange(3)}, L), lambda: price(T, [{"nothing": (1, 2)}] * 100), lambda: price(T, [{}] * 100), lambda: price(T, L, blocks=400), lambda: price(T, L, {"mine": []}, blocks=20),
              lambda: price(T, L, {"logged": L}, blocks=20), lambda: price(T, L, recipes=["no such"], blocks=20), lambda: price(T, L, layouts={"a": [1, 2]}, blocks=20), lambda: Data({"a": (np.ones(9), np.zeros(9))}), lambda: Data({"a": np.full(9, np.nan)}), lambda: Data({"a": [1, np.inf] * 40}, blocks=4), lambda: deger.recipe(T, "no such", 1)):
        with pytest.raises(ValueError):
            f()


def test_files_and_command_line(tmp_path, capsys):
    (tmp_path / "t.csv").write_text("day,store,name\n" + "".join(f"2026-01-{1 + i % 28:02d},{i % 13},n{i}\n" for i in range(800)))
    (tmp_path / "l.csv").write_text("day_from,day_to,store_from,store_to\n" + "".join(f"2026-01-{1 + i % 20:02d},2026-01-{5 + i % 20:02d},{'' if i % 3 else i % 13},\n" for i in range(120)))
    t, q = read_table(tmp_path / "t.csv"), read_queries(tmp_path / "l.csv")
    assert set(t) == {"day", "store"} and q[1] == {"day": (np.datetime64("2026-01-02"), np.datetime64("2026-01-06"))}
    r = price(t, q, blocks=16, recipes=False, draws=3)
    day = (t["day"].astype("datetime64[D]") - np.datetime64("2026-01-01")).astype(int)
    want = np.mean([sum(i % 20 <= d <= i % 20 + 4 and (i % 3 > 0 or s >= i % 13) for d, s in zip(day, t["store"])) for i in range(60, 120)])
    assert abs(r.asked - want) < 1e-9
    assert main([str(tmp_path / "t.csv"), str(tmp_path / "l.csv"), "--blocks", "16", "--no-recipes"]) == 0 and "worth in logged queries" in capsys.readouterr().out
    assert main([str(tmp_path / "t.csv"), str(tmp_path / "missing.csv")]) == 1 and main([]) == 1
    (tmp_path / "bad.csv").write_text("day_from,day_to\nyesterday,\n")
    assert main([str(tmp_path / "t.csv"), str(tmp_path / "bad.csv")]) == 1 and "line 2" in capsys.readouterr().err
    assert main(["--example", str(tmp_path / "ex")]) == 0 and len(read_queries(tmp_path / "ex" / "log.csv")) == 2000


STORED = ([1046.348, 959.39, 959.39, 959.39], 9.568, "Hilbert curve over day+customer")      # from the first build of this package


def test_stored_numbers():
    """a changed constant or random number shows here"""
    r = price(sales(3000, seed=1), questions(400, seed=1), {"mine": windows(sales(3000, seed=1), 200, seed=1)}, blocks=24, recipes=["Gaussian clusters"], draws=5, seeds=2, made=100, seed=1)
    assert [round(x, 3) for x in r.curve[:4]] == STORED[0] and round(r["recipe: Gaussian clusters"].worth, 3) == STORED[1] and r["no query: best general order"].setting == STORED[2]
