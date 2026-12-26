"""A table of boxes and its layouts: general orders, the k-d tree and blocks cut at the ends of sample queries, all with the same number of blocks."""
import itertools
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from . import engine as E

BUCKETS = 65535
UNIT = 1 << 20                                                       # weight of one query as a whole number


class Table:
    """n boxes in d named attributes, columns lo and hi (float32, d x n). A missing value lies below the smallest valid value `least` of its attribute.
    units: the main attributes in groups, the group that queries limit most often first, for example (("taxon",), ("lon", "lat"), ("date",)); extra: further attributes for the orders.
    The records are stored in the default order, a Hilbert curve over all main attributes."""

    def __init__(self, names, lo, hi, least, units, extra=(), blocks=2441, threads=8):
        self.names, self.d, self.n, self.blocks = list(names), len(names), lo.shape[1], blocks
        self.least = np.asarray(least, np.float32)
        self.units, self.extra = [tuple(self.names.index(c) for c in u) for u in units], [self.names.index(c) for c in extra]
        self.main = [j for u in self.units for j in u]
        self.pool = ThreadPoolExecutor(threads)
        lo, hi = np.ascontiguousarray(lo, np.float32), np.ascontiguousarray(hi, np.float32)
        middle = np.stack(list(self.pool.map(lambda j: ((lo[j].astype(np.float64) + hi[j]) / 2).astype(np.float32), range(self.d))))
        first = self._ranks(middle)[1]
        perm = np.argsort(E.hilbert([first[j] for j in self.main], min(16, 64 // len(self.main))), kind="stable")
        self.origin = perm                                           # position of every record in the table as it was given
        self.lo, self.hi, self.middle = (np.stack(list(self.pool.map(lambda j: A[j][perm], range(self.d)))) for A in (lo, hi, middle))
        del lo, hi, middle, first
        self.rank, self.r16, self.sorted = self._ranks(self.middle)
        # buckets for quick comparison with query limits
        cut = [np.unique(self.sorted[j][np.linspace(0, self.n - 1, min(BUCKETS, self.n)).astype(np.int64)]) for j in range(self.d)]
        self.edge = np.full((self.d, BUCKETS), np.inf, np.float32)
        for j, c in enumerate(cut):
            self.edge[j, :len(c)] = c
        self.cl = np.stack(list(self.pool.map(lambda j: E.bucket(self.lo[j], self.edge[j]), range(self.d))))
        self.ch = np.stack(list(self.pool.map(lambda j: E.bucket(self.hi[j], self.edge[j]), range(self.d))))
        self._valid, self._thin = {}, {}

    def _ranks(self, X):
        """rank of every value (the middle of its ties), its 16 highest bits, and the sorted values"""
        rank, r16, out = np.empty((self.d, self.n), np.uint32), np.empty((self.d, self.n), np.uint16), np.empty((self.d, self.n), np.float32)

        def one(j):
            o = np.argsort(X[j], kind="stable")
            v = X[j][o]
            new = np.r_[True, v[1:] != v[:-1]]
            st = np.flatnonzero(new)
            en = np.r_[st[1:], self.n]
            rank[j, o] = ((st + en - 1) // 2)[np.cumsum(new) - 1]
            r16[j], out[j] = (rank[j].astype(np.uint64) << 16) // self.n, v
        list(self.pool.map(one, range(self.d)))
        return rank, r16, out

    def sample(self, n, g):
        """a smaller table of random records, with the same number of blocks"""
        i = np.sort(g.permutation(self.n)[:n])
        return Table(self.names, self.lo[:, i], self.hi[:, i], self.least, [[self.names[j] for j in u] for u in self.units], [self.names[j] for j in self.extra], self.blocks, self.pool._max_workers)

    def col(self, name):
        return self.names.index(name)

    def valid(self, attributes):
        """records that have a value in all of these attributes"""
        key = tuple(sorted(attributes))
        if key not in self._valid:
            self._valid[key] = np.flatnonzero(np.all([self.lo[j] >= self.least[j] for j in key], axis=0)) if key else np.arange(self.n)
        return self._valid[key]

    def span(self, j):
        """smallest and largest valid value"""
        v = self.sorted[j]
        return float(v[np.searchsorted(v, self.least[j])]), float(v[-1])

    # ------------------------------------------------------------------------------------------------ layouts
    def orders(self):
        """sixty general orders: name -> rule. Three groups of main attributes (one of them a pair) or four single ones."""
        U, L, all_ = self.units, {}, self.main
        name = lambda c: "+".join(self.names[j] for j in c)
        if len(U) == 3:
            A, B, C = U
            x = self.extra
            for S in (B, A + B, B + C, A + C, A + B + C, A + B + C + tuple(x[:1]), A + B + C + tuple(x[:2])):
                L["hilbert " + name(S)] = ("hilbert", list(S))
            full = {A: list(A) * 16, B: list(B) * 12, C: list(C) * 16}
            for p in itertools.permutations(U):
                L["sort " + " > ".join(name(u) for u in p)] = ("weave", sum((full[u] for u in p), []))
            for a, b, c in itertools.product((0, 3, 6, 9, 12), (0, 3, 6), (0, 3, 6)):
                if a or b or c:
                    L[f"weave {a} {name(A)}, {b} {name(B)}, {c} {name(C)}"] = ("weave", list(A) * a + list(B) * b + list(C) * c + all_ * 16)
            for j in B + C:
                L["sort " + self.names[j] + " only"] = ("weave", [j] * 16)
        else:
            for r in (2, 3, 4):
                for S in itertools.combinations(all_, r):
                    L["hilbert " + name(S)] = ("hilbert", list(S))
            for p in itertools.permutations(all_):
                L["sort " + " > ".join(self.names[j] for j in p)] = ("weave", sum(([j] * 16 for j in p), []))
            for j in all_:
                L["sort " + self.names[j] + " only"] = ("weave", [j] * 16)
                for b in (3, 6):
                    L[f"weave {b} {self.names[j]}"] = ("weave", [j] * b + all_ * 16)
            for i, j in itertools.combinations(all_, 2):
                for b in (3, 6):
                    L[f"weave {b} {self.names[i]}, {b} {self.names[j]}"] = ("weave", [i, j] * b + all_ * 16)
            L["weave plain"] = ("weave", all_ * 16)
        return L

    def order(self, rule):
        """the records sorted by a general order"""
        kind, c = rule
        key = E.hilbert([self.r16[j] for j in c], min(16, 64 // len(c))) if kind == "hilbert" else E.weave(list(self.r16), c)
        return np.argsort(key, kind="stable").astype(np.int32)

    def cut(self, order=None, blocks=None):
        """layout of an order: blocks of equal size"""
        m = blocks or self.blocks
        place = np.arange(self.n, dtype=np.int64) if order is None else np.empty(self.n, np.int64)
        if order is not None:
            place[order] = np.arange(self.n)
        start = np.array([self.n * v // m for v in range(m + 1)])
        return Layout(self, (np.searchsorted(start, place, "right") - 1).astype(np.int32), np.diff(start))

    def median_tree(self, blocks=None):
        """k-d tree with cuts at the medians of the main attributes in turn"""
        r = np.empty((len(self.main), self.n), np.uint32)
        for a, j in enumerate(self.main):
            r[a, np.argsort(self.rank[j], kind="stable")] = np.arange(self.n)
        of = E.kd(np.ascontiguousarray(r), blocks or self.blocks)
        return Layout(self, of, np.bincount(of, minlength=blocks or self.blocks))

    def learn(self, q, weight=None, first=0.75, blocks=None, tolerance=0.02, order=None, tries=8):
        """layout cut at the ends of the queries. first: least size of a part, as a share of the mean block, to begin with. order: a second layout with this order inside the parts comes along"""
        m = blocks or self.blocks
        w = np.full(len(q[0]), UNIT, np.int64) if weight is None else np.rint(np.asarray(weight, float) * UNIT).astype(np.int64)
        of, size, of2, info = E.greedy(self.lo, self.hi, self.cl, self.ch, self.edge, q, w, m, tolerance, max(1, round(first * self.n / m)), tries, order)
        info.update(least=info["least"] * m / self.n, blind=info["blind"] / self.n, blocks=len(size))
        A = Layout(self, of, size, info)
        return A if order is None else (A, Layout(self, of2, size, info))


class Layout:
    """of: block of every record; size: records of every block"""

    def __init__(self, T, of, size, info=None):
        self.m, self.size, self.info = len(size), np.ascontiguousarray(size, np.int64), dict(info or {}, blocks=len(size))
        self.lo, self.hi = E.boxes(T.lo, T.hi, self.m, of)

    def cost(self, q, hits=False):
        return E.cost(self.size, self.lo, self.hi, q, hits)
