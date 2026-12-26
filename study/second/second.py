"""Second count of a layout: cuts by second.cpp, boxes of the blocks and hits by plain numpy."""
import ctypes as C, os, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SO = os.environ.get("SECOND_ENGINE", os.path.join(HERE, "libsecond.so"))
if not os.path.exists(SO):
    subprocess.run(["g++", "-O3", "-march=native", "-shared", "-fPIC", "-std=c++17", "-o", SO, os.path.join(HERE, "second.cpp")], check=True)
_L = C.CDLL(SO)
_L.tree.restype = C.c_int64
_p = lambda a: a.ctypes.data_as(C.c_void_p)


def greedy(lo, hi, q, weight, least, sorted_by):
    """order of the records and first position of every block; sorted_by(attribute, by the upper end?) gives the records in this order"""
    d, n = lo.shape
    p, u = np.ascontiguousarray(q[0], np.float32), np.ascontiguousarray(q[1], np.float32)
    keys = [(j, e) for j in range(d) for e in (1, 0) if np.isfinite(p[:, j] if e else u[:, j]).any()]
    S = np.ascontiguousarray(np.stack([sorted_by(j, e) for j, e in keys]))
    order, start, info = np.empty(n, np.int32), np.empty(n // least + 2, np.int64), np.empty(4)
    w = np.ascontiguousarray(weight, np.float64)
    m = _L.tree(C.c_int64(n), d, _p(lo), _p(hi), C.c_int64(len(p)), _p(p), _p(u), _p(w), C.c_int64(least), len(keys), _p(np.array([j for j, _ in keys], np.int32)), _p(np.array([e for _, e in keys], np.int32)), _p(S), _p(np.arange(n, dtype=np.int32)), _p(order), _p(start), _p(info))
    return order, start[:m + 1].copy()


def hits(lo, hi, order, start, q):
    """table query x block: does the query read the block? With numpy only"""
    A = np.stack([np.minimum.reduceat(x[order], start[:-1]) for x in lo], 1)
    B = np.stack([np.maximum.reduceat(x[order], start[:-1]) for x in hi], 1)
    return np.stack([((A <= b) & (B >= a)).all(1) for a, b in zip(*q)])
