"""Binding of the counting engine (engine.cpp). The library is compiled at the first import and kept beside the source, or where WORTH_ENGINE says."""
import ctypes, os, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SO = os.environ.get("WORTH_ENGINE", os.path.join(HERE, "libengine.so"))
if not os.path.exists(SO):
    subprocess.run(["g++", "-O3", "-march=native", "-shared", "-fPIC", "-std=c++17", "-o", SO, os.path.join(HERE, "engine.cpp")], check=True)
_E = ctypes.CDLL(SO)
_I64, _F64 = ctypes.c_int64, ctypes.c_double


def _p(a):
    return None if a is None else a.ctypes.data_as(ctypes.c_void_p)


def _cols(X):
    return (ctypes.c_void_p * len(X))(*[x.ctypes.data for x in X])


def queries(q):
    """a workload as two float32 arrays k x d: lower and upper limits, infinite where nothing is limited"""
    return np.ascontiguousarray(q[0], np.float32), np.ascontiguousarray(q[1], np.float32)


def hilbert(X, bits):
    """place of every record on a Hilbert curve; X: list of uint16 columns, bits per column"""
    k = np.empty(len(X[0]), np.uint64)
    _E.hilbert(_I64(len(k)), len(X), bits, _cols(X), _p(k))
    return k


def weave(X, pattern):
    """number made of chosen bits; pattern: column numbers, most significant bit first"""
    k, t = np.empty(len(X[0]), np.uint64), np.array(pattern[:64], np.int32)
    _E.weave(_I64(len(k)), _cols(X), len(t), _p(t), _p(k))
    return k


def bucket(v, edges):
    out = np.empty(len(v), np.uint16)
    _E.bucket(_I64(len(v)), _p(v), _I64(len(edges)), _p(edges), _p(out))
    return out


def boxes(lo, hi, m, of):
    d, n = lo.shape
    a, b = np.empty((m, d), np.float32), np.empty((m, d), np.float32)
    _E.boxes(_I64(n), d, _p(lo), _p(hi), _I64(m), _p(of), _p(a), _p(b))
    return a, b


def cost(size, blo, bhi, q, hits=False):
    """blocks read, records in them and runs of neighboring blocks for every query; with hits also the table query x block"""
    p, u = queries(q)
    k, m, d = len(p), len(size), blo.shape[1]
    B, R, S = np.empty(k, np.int32), np.empty(k, np.int64), np.empty(k, np.int32)
    H = np.empty((k, m), np.uint8) if hits else None
    _E.cost(d, _I64(m), _p(size), _p(blo), _p(bhi), _I64(k), _p(p), _p(u), _p(B), _p(R), _p(S), _p(H))
    return (B, R, S, H) if hits else (B, R, S)


def answers(lo, hi, q):
    p, u = queries(q)
    c = np.empty(len(p), np.int64)
    _E.answers(_I64(lo.shape[1]), lo.shape[0], _p(lo), _p(hi), _I64(len(p)), _p(p), _p(u), _p(c))
    return c


def widths(rank, centers, mask, want):
    """half widths in ranks of windows that hold `want` records; rank: d x n uint32, centers: k x d ranks, mask: bit set of the limited attributes"""
    w = np.empty(len(mask), np.uint32)
    _E.widths(_I64(rank.shape[1]), rank.shape[0], _p(rank), _I64(len(mask)), _p(centers), _p(mask), _p(want), _p(w))
    return w


def kd(ranks, m):
    of = np.empty(ranks.shape[1], np.int32)
    _E.kd(_I64(ranks.shape[1]), ranks.shape[0], _p(ranks), _I64(m), _p(of))
    return of


_E.greedy.restype = _I64


def greedy(lo, hi, cl, ch, edge, q, weight, target, tol, first, tries=8, order=None):
    """greedy cuts at the ends of the queries with `target` blocks; returns the block of every record, the sizes, the blocks with `order` inside the parts (or None) and facts"""
    p, u = queries(q)
    d, n = lo.shape
    w = np.ascontiguousarray(weight, np.int64)
    assert w.min() >= 0 and float(w.sum()) * n < 4e18
    cap = 4 * target + 1000
    of, of2, size, info = np.empty(n, np.int32), None if order is None else np.empty(n, np.int32), np.empty(cap, np.int64), np.empty(5, np.int64)
    m = _E.greedy(_I64(n), d, _p(lo), _p(hi), _p(cl), _p(ch), _I64(edge.shape[1]), _p(edge), _I64(len(p)), _p(p), _p(u), _p(w), _I64(target), _F64(tol), _I64(first), tries, _p(order), _I64(cap), _p(of), _p(size), _p(of2), _p(info))
    if m < 0:
        raise ValueError("too many limits" if m == -1 else "too many blocks")
    return of, size[:m].copy(), of2, dict(zip(("least", "trees", "cuts", "blind", "parts"), info.tolist()))
