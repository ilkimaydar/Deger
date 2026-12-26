"""What is a made-up workload worth on your table?

The blocks of a table (row groups, micro-partitions, files) are arranged after a sample of queries, so that later queries read few of them. If the sample is made up, how many logged queries would have led to an
equally good arrangement? That number is its worth. price() counts it on your own columns and your own log: layouts are learned from the made-up queries and from 1, 2, 3, 5, 10 ... logged ones, and later logged queries
judge them all."""
import csv
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from . import engine as E
from . import measure
from . import table as TB
from . import varied
from . import workloads as W

KS = (1, 2, 3, 5, 10, 20, 30, 50, 100, 200, 300, 500, 1000, 2000, 5000)
MOST = 0.55                                                                  # a random sample takes at most this share of the logged queries that serve to learn


def _pair(name, v):
    """one column -> lower and upper values as float64; NaN where a record has no value"""
    two = isinstance(v, tuple) and len(v) == 2
    out = []
    for x in (v if two else (v,)):
        x = np.asarray(x)
        if x.dtype.kind == "M":
            x = np.where(np.isnat(x), np.nan, x.astype("datetime64[s]").astype(np.float64))
        try:
            x = x.astype(np.float64)
        except (TypeError, ValueError):
            raise ValueError(f"column {name!r} does not hold numbers. Give every value a number whose order means something, or leave the column out") from None
        if x.ndim != 1 or np.isinf(x).any():
            raise ValueError(f"column {name!r}: one finite number for each record, please")
        out.append(x)
    lo, hi = out if two else (out[0], out[0])
    if len(lo) != len(hi) or (np.isnan(lo) != np.isnan(hi)).any() or (lo > hi).any():
        raise ValueError(f"column {name!r}: every record needs a lower and an upper value, the lower one first")
    if np.isnan(lo).all():
        raise ValueError(f"column {name!r} is empty")
    return lo, hi


class Data:
    """Columns as a table of boxes. columns: name -> one number for each record, or a pair (lower, upper) for records with an extent; dates may be numpy datetime64. blocks: number of blocks of the layout.
    A table of more than `sample` records is replaced by a random sample with the same number of blocks; this changes the counts little and saves much time."""

    def __init__(self, columns, blocks=256, sample=100_000, seed=1, threads=None):
        names = list(columns.columns) if hasattr(columns, "columns") else list(columns)
        if not names or len(names) > 16:
            raise ValueError("between 1 and 16 columns, please: those that queries limit")
        data = [_pair(c, columns[c]) for c in names]
        n = {len(a) for a, _ in data}
        if len(n) > 1:
            raise ValueError("the columns differ in length")
        self.names, self.records = names, n.pop()
        self.dates = {c for c in names if np.asarray(columns[c][0] if isinstance(columns[c], tuple) else columns[c]).dtype.kind == "M"}
        if not 2 <= blocks <= self.records // 2:
            raise ValueError(f"{blocks} blocks for {self.records} records: choose between 2 blocks and half as many as there are records")
        g = np.random.default_rng([seed, 1])
        self.rows = np.sort(g.permutation(self.records)[:sample]) if self.records > sample else np.arange(self.records)
        if blocks > len(self.rows) // 8:
            raise ValueError(f"{blocks} blocks need a sample of at least {8 * blocks} records")
        self.zero = [float(np.nanmin(a)) for a, _ in data]                    # every column begins at zero, so that single precision suffices
        lo = np.stack([W.down(np.where(np.isnan(a), -1.0, a - z)[self.rows]) for (a, _), z in zip(data, self.zero)])
        hi = np.stack([W.up(np.where(np.isnan(b), -1.0, b - z)[self.rows]) for (_, b), z in zip(data, self.zero)])
        self.threads = threads or min(8, os.cpu_count() or 1)
        self.table = TB.Table(names, lo, hi, [0.0] * len(names), [(c,) for c in names], (), blocks, self.threads)
        self.scale = self.records / len(self.rows)

    def queries(self, Q):
        """queries -> two arrays of limits. Q: a list; every query is a dict: column -> (from, to), both ends included, None for an open end, or a single number"""
        p, q = W.empty(self.table, len(Q))
        for i, one in enumerate(Q):
            for c, v in one.items():
                if c not in self.names:
                    raise ValueError(f"query {i}: no column {c!r} in the table")
                a, b = v if isinstance(v, (tuple, list)) else (v, v)
                a, b = (None if x is None or x != x else float(x.astype("datetime64[s]").astype(np.int64)) if isinstance(x, np.datetime64) else float(x) for x in (a, b))
                if a is None and b is None:
                    continue
                if a is not None and b is not None and a > b:
                    raise ValueError(f"query {i}, column {c!r}: from {a} to {b} is empty; the smaller limit comes first")
                j = self.names.index(c)
                p[i, j] = max(0.0, float(W.down(a - self.zero[j]))) if a is not None else 0.0      # a record without a value meets no limit
                q[i, j] = np.inf if b is None else float(W.up(b - self.zero[j]))
        return p, q

    def words(self, w):
        """limits -> queries as dicts (the reverse of queries); limits of a column of dates come back as numpy datetime64"""
        def say(j, x, round_):
            if not np.isfinite(x):
                return None
            x = float(x) + self.zero[j]
            return np.datetime64(int(round_(x)), "s") if self.names[j] in self.dates else x
        return [{c: (say(j, a[j], np.floor), say(j, b[j], np.ceil)) for j, c in enumerate(self.names) if np.isfinite(a[j]) or np.isfinite(b[j])} for a, b in zip(*w)]

    def general(self):
        """layouts that need no query: name -> rule. Sorted by one column, on a Hilbert curve over all columns or over two, or on a Z-curve whose first bits belong to one column"""
        T, L = self.table, {}
        d = list(range(T.d))
        name = lambda c: "+".join(self.names[j] for j in c)                  # noqa: E731
        for j in d:
            L[f"sorted by {self.names[j]}"] = ("weave", [j] * 16)
        if len(d) > 1:
            L["Hilbert curve over " + name(d)] = ("hilbert", d)
            L["Z-curve over " + name(d)] = ("weave", d * 16)
            for j in d:
                for b in (3, 6):
                    L[f"Z-curve, first {b} bits of {self.names[j]}"] = ("weave", [j] * b + d * 16)
        if 2 < len(d) <= 8:
            for i in d:
                for j in d[i + 1:]:
                    L["Hilbert curve over " + name([i, j])] = ("hilbert", [i, j])
        return L


def recipe(data, name="windows anywhere", setting=0.05, k=1000, seed=1, vary=True, together=()):
    """k made-up queries by one of nine recipes of the literature, as a list of dicts. They know the table and nothing of its users.

    data      columns or a Data; name and setting: see RECIPES
    vary      True: every query limits a set of columns drawn by chance, each column with probability one half, at least one. False: every query limits all columns
    together  groups of columns that stand in a query together or not at all, such as [("longitude", "latitude")]

    Without name and setting you get the workload to begin with when there is no log: on the requests of a species archive it did best among the recipes in both years that we tried."""
    D = data if isinstance(data, Data) else Data(data)
    if name not in W.RECIPES:
        raise ValueError(f"no recipe {name!r}; choose one of: {', '.join(W.RECIPES)}")
    s = setting if isinstance(setting, (tuple, list)) else (setting,)
    f = W.RECIPES[name][0]
    if vary:
        f = varied.vary(f, _sets(_groups(D.names, together)))
    return D.words(f(D.table, np.random.default_rng([seed, 2]), k, *s))


def _groups(names, together=()):
    """the number of its group for every column: columns named together form one group, every other column is a group of its own"""
    together = list(together)
    if together and all(isinstance(c, str) for c in together):               # one group, given without the outer brackets
        together = [together]
    of = {c: (c,) for c in names}
    for i, group in enumerate(together):
        for c in group:
            if c not in of:
                raise ValueError(f"together: no column {c!r} in the table")
            if of[c] != (c,):
                raise ValueError(f"together: column {c!r} stands in two groups")
            of[c] = ("group", i)
    order = list(dict.fromkeys(of.values()))
    return [order.index(of[c]) for c in names]


def _sets(which):
    """made-up sets: every group of columns with probability one half, at least one. The rule of the experiments (varied.any_groups), with the groups of this table"""
    return lambda T, g, k: W.made_sets(g, k, max(which) + 1)[:, which]


RECIPES = {k: [s if len(s) > 1 else s[0] for s in v[1]] for k, v in W.RECIPES.items()}          # name -> settings: share of the domain, powers of ten for the sides, volume, or share of the records


def _number(x, most):
    if x != x:
        return "no worth"
    if x < 1:
        return "less than 1"
    if x > most:
        return f"more than {most:,}"
    return f"{x:.0f}" if x >= 20 else f"{x:.1f}"


class Price:
    """One line of a report: name, setting (of the recipe or general order that did best), read (records that a later query reads), worth, low, high (logged queries with 95 percent interval; NaN where no worth exists, see Report)"""

    def __init__(self, **k):
        self.__dict__.update(k)

    def __repr__(self):
        said = "no worth" if self.worth != self.worth else f"worth={self.worth:.3g}, low={self.low:.3g}, high={self.high:.3g}"
        return f"Price({self.name!r}, {said}, read={self.read:.0f})"


class Report:
    """ks and curve: records that a later query reads if so many logged queries were at hand; measured: the same before the curve is made falling; prices: list of Price; asked: records that a later query asks for.
    If the measured curve ends above its start, logged queries do harm: no number of them is a fair price, and no worth exists."""

    def __init__(self, **k):
        self.__dict__.update(k)

    def __getitem__(self, name):
        for p in self.prices:
            if p.name == name:
                return p
        raise KeyError(name)

    def __str__(self):
        most, harm = self.ks[-1], self.measured[-1] > self.measured[0]
        curve = self.measured if harm else self.curve
        out = [f"{self.records:,} records in {self.blocks} blocks; {self.learned_from:,} logged queries to learn from, the {self.judged_by:,} after them judge.",
               f"A later query asks for {self.asked:,.0f} records. So many it reads if the blocks were cut after" if self.asked >= 10 else f"A later query asks for {self.asked:.2g} records. So many it reads if the blocks were cut after", ""]
        show = [i for i, k in enumerate(self.ks) if k in (1, 3, 10, 30, 100, 300, 1000, 3000)]
        out.append(f"  {'logged queries':<16}" + "".join(f"{self.ks[i]:>9,}" for i in show))
        out.append(f"  {'records read':<16}" + "".join(f"{curve[i]:>9,.0f}" for i in show))
        names = [p.name + (f" ({p.setting})" if p.setting else "") for p in self.prices]
        wide = max(map(len, names)) + 2
        out += ["", f"  {'arranged after':<{wide}}{'records read':>12}   worth in logged queries"]
        for p, name in zip(self.prices, names):
            a, b, c = (_number(x, most) for x in (p.worth, p.low, p.high))
            out.append(f"  {name:<{wide}}{p.read:>12,.0f}   {a}" + ("" if a == b == c else f"  ({b} to {c})"))
        if harm:
            out += ["", f"More logged queries do harm here: a later query reads {self.measured[-1]:,.0f} records after {most:,} of them, {self.measured[0]:,.0f} after one.", "So no number of them is a fair price, and no worth exists. The records read still compare the workloads."]
        return "\n".join(out)


NONE = "no query: best general order"


def _say(setting):
    return " to ".join(f"10^{x}" for x in setting) if len(setting) == 2 else str(setting[0])


def _drawn(pool, k, seed):
    return lambda: W.pick(pool, np.sort(np.random.default_rng(seed).permutation(len(pool[0]))[:k]))


def _made(T, f, setting, k, seed):
    return lambda: f(T, np.random.default_rng(seed), k, *setting)


def price(columns, log, made_up=None, blocks=256, learn=0.5, recipes=True, vary=True, together=(), layouts=None, draws=12, seeds=3, made=1000, groups=20, sample=100_000, seed=1, threads=None, tell=None):
    """The worth of made-up workloads in logged queries.

    columns   name -> values (see Data), or a pandas DataFrame
    log       logged queries in the order of time, each a dict: column -> (from, to). The first part (`learn`: a share, or a number) serves to learn, the later part to judge
    made_up   name -> list of queries, or a function that takes a seed and returns such a list
    recipes   True: also price nine recipes of the literature with all their settings (35); a list of names: only these; False: none
    vary      True: price every recipe twice, with queries that limit all columns and with made-up sets, that is, queries that limit some of the columns, each with probability one half. False: only the
              former, in half the time
    together  groups of columns that stand in a made-up set together or not at all, such as [("longitude", "latitude")]
    layouts   name -> number of the block of every record: price an arrangement that you have already. It should have about `blocks` blocks
    draws     random samples of logged queries for each size; seeds: workloads for each recipe, made: queries in each of them
    groups    the later queries are cut into so many stretches of time, which are drawn again for the intervals
    tell      function that is told how far the work is

    The best recipe and the best general order are chosen with the later queries, so with hindsight: their worths are upper marks of what somebody can choose beforehand.
    If later queries read more after the largest sample of logged queries than after one, logged queries do harm: then no worth exists, and worth, low and high are NaN (printed: no worth)."""
    log = list(log)
    D = Data(columns, blocks, sample, seed, threads)
    T = D.table
    cut = int(learn) if learn >= 1 else round(learn * len(log))
    if cut < 4 or len(log) - cut < 2 * groups:
        raise ValueError(f"{len(log)} logged queries are too few: at least 4 to learn from and {2 * groups} to judge")
    first, later = D.queries(log[:cut]), D.queries(log[cut:])
    if not (W.limited(T, first).any() and W.limited(T, later).any()):
        raise ValueError("no logged query limits a column")
    ks = [k for k in KS if k <= MOST * cut or k == 1]
    period = np.arange(len(log) - cut) * groups // (len(log) - cut)
    jobs = [(("logged", k, r), _drawn(first, k, [seed, 3, k, r])) for k in ks for r in range(draws)]
    names, which = list(W.RECIPES) if recipes is True else list(recipes or ()), _groups(D.names, together)
    for n in names:
        if n not in W.RECIPES:
            raise ValueError(f"no recipe {n!r}; choose among: {', '.join(W.RECIPES)}")
        f, settings = W.RECIPES[n]
        jobs += [(("recipe: " + n, _say(s), e), _made(T, f, s, made, [seed, 4, list(W.RECIPES).index(n), i, e])) for i, s in enumerate(settings) for e in range(seeds)]
        if vary and max(which):                                               # with one group alone there is nothing to leave open
            jobs += [((f"recipe: {n}, some columns", _say(s), e), _made(T, varied.vary(f, _sets(which)), s, made, [seed, 5, list(W.RECIPES).index(n), i, e])) for i, s in enumerate(settings) for e in range(seeds)]
    for n, Q in (made_up or {}).items():
        if n == "logged" or n.startswith("recipe: ") or n in ("best recipe", NONE):
            raise ValueError(f"please give the workload {n!r} another name")
        jobs += [((n, "", e), lambda Q=Q, e=e: D.queries(list(Q(e)))) for e in range(seeds)] if callable(Q) else [((n, "", 0), lambda Q=Q: D.queries(list(Q)))]
    done, total = [0], len(jobs)

    def sums(layout):
        return np.bincount(period, layout.cost(later)[1], groups) * D.scale

    def one(job):
        name, make = job
        q = make()
        if not len(q[0]):
            raise ValueError(f"{name[0]}: no query")
        s = sums(T.learn(q))
        done[0] += 1
        if tell and (done[0] % 25 == 0 or done[0] == total):
            tell(f"{done[0]} of {total} layouts learned")
        return name, s
    if D.threads > 1:
        with ThreadPoolExecutor(D.threads) as pool:
            got = list(pool.map(one, jobs))
    else:
        got = [one(j) for j in jobs]
    S, fresh, sources = [], {}, {}

    def keep(v):
        S.append(v)
        return len(S) - 1
    for (n, setting, e), v in got:
        i = keep(v)
        (fresh.setdefault(setting, []) if n == "logged" else sources.setdefault(n, {}).setdefault(setting, [])).append(i)
    if names:
        sources["best recipe"] = {f"{n[8:]}, {t}": r for n, v in sources.items() if n.startswith("recipe: ") for t, r in v.items()}
    sources[NONE] = {n: [keep(sums(T.cut(T.order(rule))))] for n, rule in D.general().items()}
    for n, of in (layouts or {}).items():
        of = np.unique(np.asarray(of), return_inverse=True)[1].ravel()
        if len(of) != D.records:
            raise ValueError(f"layout {n!r}: one block number for each of the {D.records} records, please")
        if abs(of.max() + 1 - blocks) > 0.1 * blocks:
            raise ValueError(f"layout {n!r} has {of.max() + 1} blocks and the others get {blocks}: call price with blocks={of.max() + 1}, or the comparison is unfair")
        at = np.unique(of[D.rows][T.origin], return_inverse=True)[1].ravel()
        sources[n] = {"": [keep(sums(TB.Layout(T, at.astype(np.int32), np.bincount(at))))]}
    study = measure.Study(np.array(S), np.bincount(period, minlength=groups), fresh, sources, seed=seed)
    measured = [float(study.C[0, fresh[k]].mean()) for k in ks]               # the curve before it is made falling
    harm = measured[-1] > measured[0]                                        # then no number of logged queries is a fair price
    prices = []
    for n in sources:
        c, best = study.cost(n)
        w, lo, hi = [float("nan")] * 3 if harm else measure.interval(study.worths(c))
        prices.append(Price(name=n, setting=best, read=float(c[0]), worth=w, low=lo, high=hi))
    order = {"best recipe": 1, NONE: 2}
    prices.sort(key=lambda p: (3 if p.name.startswith("recipe: ") else order.get(p.name, 0), p.read))
    asked = float(E.answers(T.lo, T.hi, later).mean()) * D.scale
    return Report(ks=ks, curve=study.curve()[0].tolist(), measured=measured, prices=prices, asked=asked, records=D.records, blocks=blocks, learned_from=cut, judged_by=len(log) - cut, study=study)


def read_table(path, columns=None):
    """a CSV file with one row for each record -> name -> numbers (dates such as 2026-12-01 are read as days; empty fields have no value). columns: only these"""
    with open(path, encoding="utf-8-sig", newline="") as f:
        head, *rows = csv.reader(f)
    if not rows:
        raise ValueError(f"{path}: no record")
    out = {}
    for j, c in enumerate(head):
        if columns is None or c in columns:
            v = [r[j].strip() if j < len(r) else "" for r in rows]
            try:
                out[c] = np.array([float(x) if x else np.nan for x in v])
            except ValueError:
                try:
                    out[c] = np.array([x or "NaT" for x in v], "datetime64[s]")
                except ValueError:
                    if columns is not None:
                        raise ValueError(f"{path}, column {c!r}: neither numbers nor dates") from None
    if not out:
        raise ValueError(f"{path}: no column with numbers or dates")
    return out


def read_queries(path):
    """a CSV file with one row for each query, in the order of time, and the columns NAME_from and NAME_to (empty: open) -> list of dicts"""
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    names = {h.rsplit("_", 1)[0] for h in (rows[0] if rows else ()) if h and h.rsplit("_", 1)[-1] in ("from", "to")}
    if not names:
        raise ValueError(f"{path}: the columns are called NAME_from and NAME_to")

    def one(x):
        if x is None or not x.strip():
            return None
        try:
            return float(x)
        except ValueError:
            return np.datetime64(x.strip(), "s")
    out = []
    for n, r in enumerate(rows, 2):
        try:
            out.append({c: (one(r.get(c + "_from")), one(r.get(c + "_to"))) for c in names if one(r.get(c + "_from")) is not None or one(r.get(c + "_to")) is not None})
        except ValueError:
            raise ValueError(f"{path}, line {n}: a limit is neither a number nor a date") from None
    return out
