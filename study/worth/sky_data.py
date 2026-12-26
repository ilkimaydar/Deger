"""The third log: queries on the photometric table of the Sloan survey from the public log of SkyServer, and a random sample of that table from the same server. No column with an address or a person is ever asked for."""
import collections, datetime as dt, hashlib, io, json, lzma, os
from types import SimpleNamespace
import numpy as np
from . import net, table as TB, workloads as W

SERVER = "https://skyserver.sdss.org/dr18/SkyServerWS/SearchTools/SqlSearch?"
ASKED = ("ra", "dec", "run", "field", "camcol", "type", "clean", "u", "g", "r", "i", "z", "extinction_r")
SHORT = {"ra": "cast(ra as decimal(9,5))", "dec": "cast(dec as decimal(8,5))", **{b: f"cast({b} as decimal(9,3))" for b in "ugriz"}, "extinction_r": "cast(extinction_r as decimal(9,3))"}
NAMES = ("ra", "dec", "run", "field", "camcol", "type", "clean", "u", "g", "r", "i", "z", "u-g", "g-r", "r-i", "i-z", "dered_r")
LEAST = (0.0, -90.0, 0.0, 0.0, 0.0, 0.0, 0.0) + (-40.0,) * 10      # missing magnitudes are -9999
UNITS, EXTRA = (("ra", "dec"), ("run",), ("field",)), ("camcol", "r")
LOW, HIGH = 8 * 4 ** 20, 16 * 4 ** 20                                # numbers of the sky's cells (HTM, level 20)
INF = float("inf")


def slice_sql(s, slices, keep):
    """one part of the sky; of its primary records those whose mixed number falls into `keep` of 65,536: the survey's own way to a random sample"""
    a, b = LOW + (HIGH - LOW) * s // slices, LOW + (HIGH - LOW) * (s + 1) // slices - 1
    return f"select {', '.join(SHORT.get(c, c) for c in ASKED)} from PhotoPrimary where htmid between {a} and {b} and (htmid * 37 & 0x000000000000FFFF) between {keep[0]} and {keep[1]}"


def columns(X):
    """d x n table of NAMES from the asked columns"""
    c = {n: X[:, i] for i, n in enumerate(ASKED)}
    ok = lambda *b: np.all([c[x] > -40 for x in b], 0)
    out = [c[n] for n in NAMES[:12]]
    out += [np.where(ok(a, b), c[a] - c[b], -9999.0) for a, b in (("u", "g"), ("g", "r"), ("r", "i"), ("i", "z"))]
    out.append(np.where(ok("r"), c["r"] - c["extinction_r"], -9999.0))
    return np.stack(out).astype(np.float32)


def fetch_table(plan, host, raw, say):
    import urllib.parse
    parts, size, sha = [], 0, hashlib.sha256()
    for s in range(plan["slices"]):
        path = os.path.join(raw, f"sky_{plan['keep'][0]}_{s:04d}.npy")
        if not os.path.exists(path):
            code, b = host.get(SERVER + urllib.parse.urlencode({"cmd": slice_sql(s, plan["slices"], plan["keep"]), "format": "csv"}), timeout=300)
            if code != 200 or not b.startswith(b"#Table1"):
                raise IOError(f"part {s}: {code}, {b[:200]}")
            text = b.split(b"\n", 2)
            assert text[1].count(b",") == len(ASKED) - 1, text[1][:200]
            X = np.loadtxt(io.BytesIO(text[2]), delimiter=",", ndmin=2, dtype=np.float64) if text[2].strip() else np.empty((0, len(ASKED)))
            np.save(path, X)
            size += len(b)
        X = np.load(path)
        assert X.shape[1] == len(ASKED) and len(X) < 499_000, (s, X.shape)
        sha.update(X.tobytes())
        parts.append(columns(X))
        if s % 50 == 49:
            say(f"part {s + 1} of {plan['slices']}, {sum(p.shape[1] for p in parts)} records")
    return np.concatenate(parts, 1), dict(server=SERVER, parts=plan["slices"], kept=plan["keep"], bytes=size, sha256=sha.hexdigest())


def save_queries(path, rows, about):
    text = json.dumps(dict(fields=about, queries=rows), separators=(",", ":"))
    with open(path, "wb") as f:
        f.write(lzma.compress(text.encode(), preset=9))


def load_queries(path):
    """[window, time, tool, box, other conditions]"""
    return json.loads(lzma.open(path).read())["queries"]


def key(box):
    return json.dumps({c: [None if x is None else round(float(x), 5) for x in v] for c, v in box.items()}, sort_keys=True)


def machines(rows, known, share):
    """{box: count per window} of the boxes that stay out of the main line: the known examples, and every box that alone makes up more than `share` of the boxes of a window"""
    count = {w: collections.Counter(key(r[3]) for r in rows if r[0] == w) for w in sorted({r[0] for r in rows})}
    out = {key(b) for b in known} | {b for c in count.values() for b, n in c.items() if n > share * sum(c.values())}
    return {b: {w: c[b] for w, c in count.items()} for b in sorted(out)}


def to_arrays(boxes, T):
    p, q = W.empty(T, len(boxes))
    for i, box in enumerate(boxes):
        for c, (a, b) in box.items():
            j = T.col(c)
            p[i, j] = W.down(max(float(T.least[j]), -INF if a is None else float(a)))
            q[i, j] = np.float32(INF) if b is None else W.up(float(b))
    return p, q


def load(plan, threads, say):
    raw = os.environ.get("RAW", "raw")
    os.makedirs(raw, exist_ok=True)
    X, facts = fetch_table(plan, net.Host(plan.get("table rate", 1.0)), raw, say)
    facts = [facts]
    if X.shape[1] > plan["records"]:
        X = X[:, np.sort(np.random.default_rng(plan["seed"]).permutation(X.shape[1])[:plan["records"]])]
    X = np.ascontiguousarray(X)
    facts.append(dict(table_sha256=hashlib.sha256(X.tobytes()).hexdigest(), records=X.shape[1]))
    T = TB.Table(NAMES, X, X, LEAST, UNITS, EXTRA, plan["blocks"], threads)
    del X
    say(T.n, "records;", {c: round(float((T.lo[j] < T.least[j]).mean()), 4) for j, c in enumerate(T.names)}, "missing")
    rows = []
    for f in plan["queries"]:
        facts.append(dict(file=os.path.basename(f), sha256=hashlib.sha256(open(f, "rb").read()).hexdigest()))
        rows += load_queries(f)
    out = machines(rows, plan["examples"], plan["often"])
    facts.append(dict(boxes={w: sum(r[0] == w for r in rows) for w in sorted({r[0] for r in rows})}, left_out=out))
    say("left out of the main line:", json.dumps(out))
    used = []
    for w, t, tool, box, other in rows:
        b = {c: v for c, v in box.items() if c in NAMES}
        if b:
            used.append((w, dt.datetime.fromisoformat(t), b, key(box) in out))
    say(len(rows), "boxes in the lists,", len(used), "with an attribute of the table,", sum(r[3] for r in used), "of them left out of the main line")

    def part(window, with_examples):
        v = sorted((r for r in used if r[0] == window and (with_examples or not r[3])), key=lambda r: (r[1], json.dumps(r[2], sort_keys=True)))
        return v, to_arrays([r[2] for r in v], T)
    pools = {name: part(w, e)[1] for name, (w, e) in plan["pools"].items()}
    A = {}
    for name, (w, begin, weeks, e, pool) in plan["asked"].items():
        v, q = part(w, e)
        week = np.minimum([(r[1] - dt.datetime.fromisoformat(begin)).days // 7 for r in v], weeks - 1)
        S = {a.tobytes() + b.tobytes() for a, b in zip(*pools[pool])}
        new = np.array([a.tobytes() + b.tobytes() not in S for a, b in zip(*q)], bool)
        A[name] = SimpleNamespace(q=q, period=week, periods=weeks, classes={"box not logged": new, "place only": np.array([set(r[2]) <= {"ra", "dec"} for r in v], bool)})
    return SimpleNamespace(table=T, asked=A, pools=pools, fresh=plan["fresh pools"], older={}, series={}, series_logs=None, groups=[[T.col(c) for c in u] for u in UNITS], templates=plan.get("templates", {}), fixed={}, facts=facts)
