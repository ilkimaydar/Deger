"""The counting engine in numpy: places on a curve, smallest boxes of blocks, blocks that a query reads, and the greedy cuts at the ends of sample queries.
The experiments used the same functions in C++ (study/worth/engine.cpp), for tables of ten million records. Only whole numbers decide, so both give the same layouts; tests/test_engine.py compares them."""
import numpy as np

INF = np.inf


def queries(q):
    """a workload as two float32 arrays k x d: lower and upper limits, infinite where nothing is limited"""
    return np.ascontiguousarray(q[0], np.float32), np.ascontiguousarray(q[1], np.float32)


def hilbert(X, bits):
    """place of every record on a Hilbert curve (transform of J. Skilling); X: list of uint16 columns, bits per column"""
    X = [np.asarray(x).astype(np.uint32) >> np.uint32(16 - bits) for x in X]
    d, Q = len(X), 1 << (bits - 1)
    while Q > 1:
        P = np.uint32(Q - 1)
        for j in range(d):
            on = (X[j] & np.uint32(Q)) != 0
            if j == 0:
                X[0] = np.where(on, X[0] ^ P, X[0])
            else:
                t = (X[0] ^ X[j]) & P
                X[0], X[j] = np.where(on, X[0] ^ P, X[0] ^ t), np.where(on, X[j], X[j] ^ t)
        Q >>= 1
    for j in range(1, d):
        X[j] = X[j] ^ X[j - 1]
    t, Q = np.zeros(len(X[0]), np.uint32), 1 << (bits - 1)
    while Q > 1:
        t ^= np.where((X[d - 1] & np.uint32(Q)) != 0, np.uint32(Q - 1), np.uint32(0))
        Q >>= 1
    key = np.zeros(len(X[0]), np.uint64)
    X = [(x ^ t).astype(np.uint64) for x in X]
    for q in range(bits - 1, -1, -1):
        for x in X:
            key = key << np.uint64(1) | (x >> np.uint64(q) & np.uint64(1))
    return key


def weave(X, pattern):
    """number made of chosen bits; pattern: column numbers, most significant bit first; the t-th entry of a column takes its t-th highest bit"""
    key, used = np.zeros(len(X[0]), np.uint64), {}
    for j in pattern[:64]:
        s = 15 - used.get(j, 0)
        used[j] = used.get(j, 0) + 1
        if s >= 0:
            key = key << np.uint64(1) | (X[j].astype(np.uint64) >> np.uint64(s) & np.uint64(1))
    return key


def bucket(v, edges):
    return np.searchsorted(edges, v, "right").astype(np.uint16)


def boxes(lo, hi, m, of):
    """smallest box of every block, as two arrays m x d"""
    o = np.argsort(of, kind="stable")
    size = np.bincount(of, minlength=m)
    use = np.flatnonzero(size)
    at = np.r_[0, np.cumsum(size)[:-1]][use]
    a, b = np.full((m, len(lo)), INF, np.float32), np.full((m, len(lo)), -INF, np.float32)
    for j in range(len(lo)):
        a[use, j], b[use, j] = np.minimum.reduceat(lo[j][o], at), np.maximum.reduceat(hi[j][o], at)
    return a, b


def cost(size, blo, bhi, q, hits=False):
    """blocks read, records in them and runs of neighboring blocks for every query; with hits also the table query x block"""
    p, u = queries(q)
    k, m = len(p), len(size)
    B, R, S = np.empty(k, np.int32), np.empty(k, np.int64), np.empty(k, np.int32)
    keep = []
    for s in range(0, k, 512):
        a, b = p[s:s + 512], u[s:s + 512]
        H = np.ones((len(a), m), bool)
        for j in range(p.shape[1]):
            t = np.flatnonzero((a[:, j] != -INF) | (b[:, j] != INF))
            if len(t):
                H[t] &= (blo[:, j] <= b[t, j, None]) & (bhi[:, j] >= a[t, j, None])
        B[s:s + 512], R[s:s + 512], S[s:s + 512] = H.sum(1), H @ size, (H & ~np.pad(H, ((0, 0), (1, 0)))[:, :-1]).sum(1)
        if hits:
            keep.append(H.astype(np.uint8))
    return (B, R, S, np.concatenate(keep)) if hits else (B, R, S)


def answers(lo, hi, q):
    """number of records that meet each query"""
    p, u = queries(q)
    c = np.empty(len(p), np.int64)
    for t in range(len(p)):
        ok = np.ones(lo.shape[1], bool)
        for j in np.flatnonzero((p[t] != -INF) | (u[t] != INF)):
            ok &= (lo[j] <= u[t, j]) & (hi[j] >= p[t, j])
        c[t] = ok.sum()
    return c


def widths(rank, centers, mask, want):
    """half widths in ranks of windows that hold `want` records; rank: d x n uint32, centers: k x d ranks, mask: bit set of the limited attributes"""
    w = np.empty(len(mask), np.uint32)
    for t in range(len(mask)):
        far = np.zeros(rank.shape[1], np.int64)
        for j in range(rank.shape[0]):
            if int(mask[t]) >> j & 1:
                np.maximum(far, np.abs(rank[j].astype(np.int64) - int(centers[t, j])), out=far)
        e = min(max(int(want[t]), 1), rank.shape[1]) - 1
        w[t] = np.partition(far, e)[e]
    return w


def kd(ranks, m):
    """k-d tree with m leaves of equal size: cuts at the medians (in proportion to the leaves of both halves) of the attributes in turn. ranks: distinct within an attribute"""
    of = np.empty(ranks.shape[1], np.int32)
    todo = [(np.arange(ranks.shape[1]), m, 0, 0)]
    while todo:
        i, b, first, t = todo.pop()
        if b == 1:
            of[i] = first
            continue
        left = b // 2
        c = len(i) * left // b
        o = np.argsort(ranks[t % len(ranks)][i], kind="stable")
        todo += [(i[o[:c]], left, first, t + 1), (i[o[c:]], b - left, first + left, t + 1)]
    return of


def pieces(m, least):
    """blocks of a part of m records: m / (4/3 least), rounded"""
    return max(1, (6 * m + 4 * least) // (8 * least))


class _Cuts:
    """The greedy cuts for one least size. For the cuts a record is known by two numbers per limited attribute: u = how many of the sorted lower limits are <= hi, v = how many of the sorted upper limits are < lo."""

    def __init__(self, lo, hi, p, q, w):
        self.n, self.w = lo.shape[1], w
        self.U, self.V, self.ip, self.iq, self.np, self.nq = [], [], [], [], [], []
        for j in range(len(lo)):
            a, b = p[:, j], q[:, j]
            if not ((a != -INF) | (b != INF)).any():
                continue
            P, Q = np.unique(a[a != -INF]), np.unique(b[b != INF])
            if len(P) > 65000 or len(Q) > 65000:
                raise ValueError("too many limits")
            self.U.append(np.searchsorted(P, hi[j], "right"))
            self.V.append(np.searchsorted(Q, lo[j], "left"))
            self.ip.append(np.where(a == -INF, -1, np.searchsorted(P, a)))
            self.iq.append(np.where(b == INF, len(Q), np.searchsorted(Q, b)))
            self.np.append(len(P))
            self.nq.append(len(Q))

    def best(self, i, act, least):
        """the cut that saves most reading: (saved, attribute, at a lower limit, number of the limit)"""
        out, m, w = (0, None, None, None), len(i), self.w[act]
        whole = int(w.sum())
        for j, (P, Q) in enumerate(zip(self.np, self.nq)):
            a, b = self.ip[j][act], self.iq[j][act]
            on = (a >= 0) | (b < Q)
            if not w[on].any():
                continue
            WP, WQ = np.zeros(P + 1, np.int64), np.zeros(Q + 1, np.int64)      # weight of the lower limits (first: none), of the upper limits (last: none)
            np.add.at(WP, a[on] + 1, w[on])
            np.add.at(WQ, b[on], w[on])
            free, now = whole - int(w[on].sum()), m * whole
            u, v = self.U[j][i], self.V[j][i]
            SP, SQ = np.r_[0, np.cumsum(WP)], np.r_[np.cumsum(WQ[::-1])[::-1], 0]
            low, top = np.full(P + 2, Q + 1), np.full(Q + 1, -1)
            np.minimum.at(low, u, v)                                         # smallest v among the records with this u
            np.maximum.at(top, v, u)
            # cut below lower limit c: left are the records with u <= c
            if P:
                cu = np.bincount(u, minlength=P + 1)
                left = np.cumsum(cu)[:P]
                most = np.maximum.accumulate(np.where(cu > 0, np.arange(P + 1), -1))[:P]
                right = np.minimum.accumulate(low[::-1])[::-1]
                ok = (WP[1:] > 0) & (left >= least) & (m - left >= least)
                if ok.any():
                    save = np.where(ok, now - (left * (free + SP[most + 1]) + (m - left) * (free + SQ[right[1:P + 1]])), -1)
                    c = int(save.argmax())
                    if save[c] > out[0]:
                        out = (int(save[c]), j, True, c)
            # cut above upper limit c: left are the records with v <= c
            if Q:
                cv = np.bincount(v, minlength=Q + 1)
                left = np.cumsum(cv)[:Q]
                most = np.maximum.accumulate(top)[:Q]
                then = np.minimum.accumulate(np.where(np.r_[cv, 0] > 0, np.arange(Q + 2), Q + 1)[::-1])[::-1]
                ok = (WQ[:Q] > 0) & (left >= least) & (m - left >= least)
                if ok.any():
                    save = np.where(ok, now - (left * (free + SP[most + 1]) + (m - left) * (free + SQ[then[1:Q + 1]])), -1)
                    c = int(save.argmax())
                    if save[c] > out[0]:
                        out = (int(save[c]), j, False, c)
        return out

    def parts(self, least):
        """the parts in their order, records in the order of the table; number of cuts; records in parts without a useful cut"""
        out, cuts, blind, todo = [], 0, 0, [(np.arange(self.n), np.arange(len(self.w)))]
        while todo:
            i, act = todo.pop()
            if len(i) < 2 * least:
                out.append(i)
                continue
            save, j, lower, at = self.best(i, act, least) if len(act) else (0, None, None, None)
            if j is None:
                blind += len(i)
                out.append(i)
                continue
            cuts += 1
            left = (self.U if lower else self.V)[j][i] <= at
            halves = []
            for r in (i[left], i[~left]):
                keep = np.ones(len(act), bool)
                for a in range(len(self.U)):
                    keep &= (self.ip[a][act] < self.U[a][r].max()) & (self.iq[a][act] >= self.V[a][r].min())
                halves.append((r, act[keep]))
            todo += halves[::-1]                                             # the left half comes first
        return out, cuts, blind


def greedy(lo, hi, cl, ch, edge, q, weight, target, tol, first, tries=8, order=None):
    """greedy cuts at the ends of the queries with `target` blocks; returns the block of every record, the sizes, the blocks with `order` inside the parts (or None) and facts.
    The least size of a part starts at `first` and is corrected until the number of blocks fits (at most `tries` trees; the closest one is kept). cl, ch, edge serve the engine in C++ alone."""
    p, u = queries(q)
    T = _Cuts(lo, hi, p, u, np.asarray(weight, np.int64))
    least, kept, a0, m0, a1, m1, built = max(1, first), None, 0, 0, 0, 0, 0
    while built < tries:
        parts, cuts, blind = T.parts(least)
        built += 1
        m = sum(pieces(len(r), least) for r in parts)
        off = abs(m - target)
        if kept is None or off < kept[0]:
            kept = (off, least, parts, cuts, blind)
        if off <= tol * target:
            break
        if m > target:                                                       # too many blocks: a larger least size, too few: a smaller one
            a0, m0 = least, m
        else:
            a1, m1 = least, m
        if a0 and a1:
            now = 0 if a1 - a0 < 2 else min(max(a0 + (a1 - a0) * (m0 - target) // (m0 - m1), a0 + 1), a1 - 1)
        else:
            now = (2 * least * m + target) // (2 * target)
            if now == least:
                now = least + 1 if m > target else least - 1
        if now < 1:
            break
        least = now
    _, least, parts, cuts, blind = kept

    def fill(parts):
        of, size = np.empty(lo.shape[1], np.int32), []
        for r in parts:
            b = pieces(len(r), least)
            ends = [len(r) * v // b for v in range(b + 1)]
            for v in range(b):
                of[r[ends[v]:ends[v + 1]]] = len(size)
                size.append(ends[v + 1] - ends[v])
        return of, np.array(size, np.int64)
    of, size = fill(parts)
    of2 = None
    if order is not None:
        part = np.empty(lo.shape[1], np.int64)
        for a, r in enumerate(parts):
            part[r] = a
        o = np.asarray(order)
        o = o[np.argsort(part[o], kind="stable")]
        of2 = fill(np.split(o, np.cumsum([len(r) for r in parts])[:-1]))[0]
    return of, size, of2, dict(least=least, trees=built, cuts=cuts, blind=blind, parts=len(parts))
