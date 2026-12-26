"""A small made-up world behind a web server that answers in place of the public hosts: records, taxa, numbered download requests, posts and queries on posts."""
import datetime as dt, gzip, http.server, io, json, re, threading, urllib.parse
import numpy as np

RANKS = ("kingdom", "phylum", "class", "order", "family", "genus", "species")
STARTS = [["240101000000000", 6000, None], ["250101000000000", 6000, None], ["260101000000000", 5000, None]]


def taxa():
    out = []
    for k in range(2):
        for f in range(6):
            for g in range(5):
                for s in range(6):
                    out.append((f"K{k}", f"P{k}{f % 2}", f"C{k}{f % 3}", f"O{k}{f}", f"F{k}{f}", f"G{k}{f}{g}", f"G{k}{f}{g} s{s}"))
    return out


TAXA = taxa()                                                        # 360 species; those with s5 stand in no record
KEY = {t: f"X{i:03d}" for i, t in enumerate(TAXA)}                   # keys of the present taxonomy
OLD = {t: str(5000 + i) for i, t in enumerate(TAXA)}                 # numbers of the older one


def records(n, seed):
    import pyarrow as pa, pyarrow.parquet as pq
    g = np.random.default_rng(seed)
    there = [t for t in TAXA if not t[6].endswith("s5")]
    w = 1 / (1 + np.arange(len(there))) ** 0.7
    i = np.searchsorted(np.cumsum(w / w.sum()), g.random(n))
    x, y = np.round(g.normal(i % 7 * 40 - 120, 12).clip(-180, 180), 3), np.round(g.normal(i % 5 * 20 - 30, 9).clip(-90, 90), 3)
    year = 2026 - np.floor(60 * g.random(n) ** 2).astype(int)
    none = g.random(n) < 0.03
    col = {r: [there[a][k] for a in i] for k, r in enumerate(RANKS)}
    col.update(taxonkey=[KEY[there[a]] for a in i], countrycode=[["AA", "BB", "CC"][int(a) % 3] for a in i], decimallongitude=pa.array(x, mask=none), decimallatitude=pa.array(y, mask=none), coordinateuncertaintyinmeters=pa.array(g.choice([10.0, 1000.0, 30000.0], n), mask=g.random(n) < 0.5),
               year=pa.array(year, pa.int32()), month=pa.array(g.integers(1, 13, n), pa.int32()), day=pa.array(g.integers(1, 29, n), pa.int32()))
    f = io.BytesIO()
    pq.write_table(pa.table(col), f)
    return f.getvalue()


def created(n, s):
    top = dict((a, b) for a, b, _ in STARTS)[s]
    return dt.datetime(2000 + int(s[:2]), 1, 1) + dt.timedelta(days=365 * n / top) - dt.timedelta(seconds=1)


def request(n, s):
    """facts of download n of start s, or None: users ask mostly for a few taxa, some for places, dates or things that have no box"""
    g = np.random.default_rng([int(s[:6]), n])
    if g.random() < 0.02:
        return None
    if g.random() < 0.04:
        return dict(key=f"{n:07d}-{s}", created=created(n, s).isoformat() + ".000+00:00", totalRecords=1, request=dict(type="SQL_TSV_ZIP", sql="SELECT 1"))
    t = TAXA[int(len(TAXA) * g.random() ** 3)]
    new = s != STARTS[0][0]
    parts, kind = [dict(type="equals", key="HAS_COORDINATE", value="true")], g.random()
    if kind < 0.85:
        v = (KEY if new else OLD)
        parts.append(dict(type="in", key="TAXON_KEY", values=[v[t], v[TAXA[(TAXA.index(t) + 1) % 360]]]) if g.random() < 0.2 else dict(type="equals", key="TAXON_KEY", value=v[t]))
    if kind > 0.6:
        a, b = round(float(g.choice([-120, -80, 0, 40])), 1), round(float(g.choice([-30, 10, 30])), 1)
        parts.append(dict(type="within", geometry=f"POLYGON(({a} {b},{a + 25} {b},{a + 25} {b + 20},{a} {b + 20},{a} {b}))"))
    if g.random() < 0.25:
        parts.append(dict(type="greaterThanOrEquals", key="YEAR", value=str(int(g.choice([1990, 2000, 2010, 2020])))))
    if g.random() < 0.1:
        parts.append(dict(type="equals", key="RECORDED_BY", value="Some Person"))
    q = dict(predicate=dict(type="and", predicates=parts), format="SIMPLE_CSV", creator="nobody")
    if new:
        q["checklistKey"] = "7ddf754f-d193-4cc9-b351-99906754a03b"
    return dict(key=f"{n:07d}-{s}", created=created(n, s).isoformat() + ".000+00:00", totalRecords=int(g.integers(0, 1000)), request=q)


def older_taxonomy():
    ids, rows = {}, []
    for t in TAXA:
        for d in range(1, 8):
            if t[:d] not in ids:
                ids[t[:d]] = OLD[t] if d == 7 else str(len(ids) + 1)
                r = [ids[t[:e]] if e <= d else "\\N" for e in range(1, 8)]
                rows.append("\t".join([ids[t[:d]], "0", "\\N", "f", "ACCEPTED", RANKS[d - 1].upper(), "{}", "x", "SOURCE", "1"] + r + ["1", t[d - 1] + " L.", t[d - 1]] + ["\\N"] * 10))
    return gzip.compress(("\n".join(rows) + "\n").encode())


def posts(n, seed):
    import pyarrow as pa, pyarrow.parquet as pq
    g = np.random.default_rng(seed)
    k = np.where(g.random(n) < 0.4, 1, 2)
    t = (np.datetime64("2009-01-01", "ms") + (g.random(n) * 365 * 11 * 86400000).astype("timedelta64[ms]"))
    ts, zero = pa.timestamp("ms", tz="UTC"), np.zeros(n, "datetime64[ms]")
    f = io.BytesIO()
    pq.write_table(pa.table(dict(Id=np.arange(n), PostTypeId=pa.array(k, pa.int8()), CreationDate=pa.array(t, ts), Score=pa.array(np.floor(g.exponential(3, n) ** 1.5 - 1).astype(int), pa.int32()), AnswerCount=pa.array(np.where(k == 1, g.poisson(1.5, n), 0), pa.uint16()),
                                 ViewCount=pa.array(np.where(k == 1, np.floor(np.exp(g.normal(6, 1.5, n))), 0).astype(int), pa.uint32()), CommentCount=pa.array(g.poisson(1, n), pa.uint8()), FavoriteCount=pa.array(np.zeros(n, int), pa.uint8()), LastActivityDate=pa.array(t, ts),
                                 LastEditDate=pa.array(zero, ts), ClosedDate=pa.array(zero, ts))), f, row_group_size=n // 3 + 1)
    return f.getvalue()


def sql_queries(n, seed):
    g, out = np.random.default_rng(seed), []
    for i in range(n):
        when = dt.datetime(2010, 1, 1) + dt.timedelta(days=365.2 * 11 * i / n)
        c = []
        if g.random() < 0.75:
            c.append(f"p.PostTypeId = {g.choice([1, 2])}")
        if g.random() < 0.4:
            c.append(f"p.CreationDate >= '{when.year - int(g.integers(0, 3))}-01-01'")
        if g.random() < 0.3:
            c.append(f"p.Score > {g.choice([0, 5, 10, 50])}" if g.random() < 0.8 else "p.Score > ##Min##")
        if g.random() < 0.15:
            c.append("p.AnswerCount = 0")
        out.append(json.dumps(dict(QuerySetId=str(i), CreationDate=when.isoformat(sep=" ")[:19], QueryBody="SELECT p.Id FROM Posts p" + (" WHERE " + " AND ".join(c) if c else ""))))
    return ("\n".join(out) + "\n").encode()


class Handler(http.server.BaseHTTPRequestHandler):
    files, asked = {}, []

    def log_message(self, *a):
        pass

    def answer(self, code, body=b"", part=None):
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        self.asked.append(self.path)
        m = re.search(r"/v1/occurrence/download/(\d+)-(\d+)$", u.path)
        if m:
            r = request(int(m[1]), m[2]) if int(m[1]) <= dict((a, b) for a, b, _ in STARTS).get(m[2], 0) else None
            return self.answer(200, json.dumps(r).encode()) if r else self.answer(404)
        if u.path.endswith("/species/match"):
            k = urllib.parse.parse_qs(u.query)["usageKey"][0]
            t = next((t for t, x in KEY.items() if x == k), None)
            return self.answer(200, json.dumps(dict(classification=[dict(rank=r.upper(), name=x) for r, x in zip(RANKS, t)] if t else [])).encode())
        b = self.files.get(u.path.lstrip("/"))
        if b is None:
            return self.answer(404)
        r = re.match(r"bytes=(\d+)-(\d+)", self.headers.get("Range", ""))
        return self.answer(206, b[int(r[1]):int(r[2]) + 1]) if r else self.answer(200, b)


def serve():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_port}"
