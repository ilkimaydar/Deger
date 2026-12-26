"""First log and table: requests for downloads that users sent to the Global Biodiversity Information Facility (GBIF), and records of its monthly snapshot.
A request is read by its public number; only its date, size and filter are kept, reduced to a box. No name of a user is asked for or stored, and conditions on attributes
that are not in ATTRIBUTES (among them names of collectors) are dropped at once."""
import bisect, json, lzma, re
import numpy as np

RANKS = ("kingdom", "phylum", "class", "order", "family", "genus", "species")
ATTRIBUTES = ("lon", "lat", "date", "month", "uncertainty", "taxon")
LEAST, MISSING = (-180.0, -90.0, -621000.0, 1.0, 0.0, 0.0), (-999.0, -999.0, -1e7, 0.0, -1.0, -1.0)
UNITS, EXTRA, GROUPS = (("taxon",), ("lon", "lat"), ("date",)), ("month", "uncertainty"), (("taxon",), ("lon", "lat"), ("date",), ("month",), ("uncertainty",))
DAY0 = np.datetime64("1700-01-01", "D")
TOP = "\U0010ffff"                                                   # behind every name
INF = float("inf")
COL = "7ddf754f-d193-4cc9-b351-99906754a03b"                         # Catalogue of Life, the taxonomy of the snapshot
_NAMED = dict(YEAR="date", EVENT_DATE="date", MONTH="month", COORDINATE_UNCERTAINTY_IN_METERS="uncertainty", DECIMAL_LATITUDE="lat", DECIMAL_LONGITUDE="lon")
_TAXON = {"TAXON_KEY", "ACCEPTED_TAXON_KEY", "KINGDOM_KEY", "PHYLUM_KEY", "CLASS_KEY", "ORDER_KEY", "FAMILY_KEY", "GENUS_KEY", "SPECIES_KEY"}


# ------------------------------------------------------------------------------------------------ records
def f32(lo, hi):
    """float32 limits that hold the float64 interval"""
    a, b = lo.astype(np.float32), hi.astype(np.float32)
    return np.where(a > lo, np.nextafter(a, np.float32(-np.inf)), a), np.where(b < hi, np.nextafter(b, np.float32(np.inf)), b)


def days(y, m, d):
    """first and last day, counted from 1700, of a date known to the day, the month or the year; NaN without a year"""
    a, b = np.full(len(y), np.nan), np.full(len(y), np.nan)
    hy = ~np.isnan(y) & (y >= 1) & (y <= 9999)
    hm = hy & (m >= 1) & (m <= 12)
    hd = hm & (d >= 1) & (d <= 31)
    Y = (np.where(hy, y, 1970) - 1970).astype("int64").astype("datetime64[Y]")
    M = Y.astype("datetime64[M]") + np.where(hm, m - 1, 0).astype("int64").astype("timedelta64[M]")
    D = M.astype("datetime64[D]") + np.where(hd, d - 1, 0).astype("int64").astype("timedelta64[D]")
    one = np.timedelta64(1, "D")
    last = np.where(hd, D, np.where(hm, (M + np.timedelta64(1, "M")).astype("datetime64[D]") - one, (Y + np.timedelta64(1, "Y")).astype("datetime64[D]") - one))
    a[hy], b[hy] = (D[hy] - DAY0).astype("int64"), (last[hy] - DAY0).astype("int64")
    return a, b


def _codes(col):
    """text column -> (number of the text per row, -1 = missing; list of texts)"""
    import pyarrow as pa, pyarrow.compute as pc
    col = col.combine_chunks()
    col = col.chunk(0) if isinstance(col, pa.ChunkedArray) and col.num_chunks == 1 else pa.concat_arrays(col.chunks) if isinstance(col, pa.ChunkedArray) else col
    if not pa.types.is_dictionary(col.type):
        col = pc.dictionary_encode(col if pa.types.is_string(col.type) or pa.types.is_large_string(col.type) else pc.cast(col, pa.string()))
    i, v = pc.fill_null(col.indices, -1).to_numpy(zero_copy_only=False).astype(np.int64), col.dictionary.to_pylist()
    for k, x in enumerate(v):
        if x is None or x == "":
            i[i == k] = -1
    return i, v


def _paths(cols, n):
    """rank columns -> (number of the path per row, list of paths). A path stops at the deepest known rank; unknown ranks above it are empty."""
    key = np.zeros(n, np.int64)
    for i, v in cols:
        key = np.unique(key * (len(v) + 1) + (i + 1), return_inverse=True)[1].astype(np.int64)
    first = np.zeros(int(key.max()) + 1 if n else 0, np.int64)
    first[key[::-1]] = np.arange(n - 1, -1, -1)
    out = []
    for i in first.tolist():
        p = [v[c[i]] if c[i] >= 0 else "" for c, v in cols]
        while p and p[-1] == "":
            p.pop()
        out.append(tuple(p))
    return key, out


def read_records(sources, limit=None, boxes=True):
    """records of snapshot files (paths or open files). Returns lo, hi (float32, the first five attributes; None with boxes=False), code (number of the path of every record), paths,
    keys {taxon key: path}, countries {code: [lon0, lat0, lon1, lat1]}"""
    import pyarrow as pa, pyarrow.compute as pc, pyarrow.parquet as pq
    L, H, C, paths, number, keys, countries, n = [], [], [], [], {}, {}, {}, 0
    for f in sources:
        pf = pq.ParquetFile(f)
        name = {x.lower(): x for x in pf.schema_arrow.names}
        text = [name[c] for c in RANKS + ("taxonkey", "countrycode")]
        num = [name[c] for c in ("decimallongitude", "decimallatitude", "coordinateuncertaintyinmeters", "year", "month", "day")] if boxes else []
        t = pf.read(columns=text + num)
        if limit is not None and n + t.num_rows > limit:
            t = t.slice(0, limit - n)
        m = t.num_rows
        code, P = _paths([_codes(t[name[c]]) for c in RANKS], m)
        local = np.array([number.setdefault(p, len(number)) for p in P], np.int64)
        C.append(local[code].astype(np.int32))
        kc, kv = _codes(t[name["taxonkey"]])
        for c, i in zip(*[z.tolist() for z in np.unique(kc, return_index=True)]):
            if c >= 0 and P[code[i]]:
                keys.setdefault(str(kv[c]), P[code[i]])
        if boxes:
            x, y, u, yy, mm, dd = (t[c].combine_chunks().cast(pa.float64()).to_numpy(zero_copy_only=False).astype(np.float64) for c in num)
            r = np.where(u > 0, u, 0.0)
            ok = (np.abs(x) <= 180) & (np.abs(y) <= 90)
            dy = r / 110574.0
            top = np.abs(y) + dy
            dx = r / (111320.0 * np.maximum(np.cos(np.radians(np.minimum(top, 90.0))), 1e-9))
            wide = (top >= 90) & (r > 0) | (x - dx < -180) | (x + dx > 180)   # a pole or the date line inside: the whole circle of latitude
            a, b = np.empty((5, m)), np.empty((5, m))
            a[0], b[0] = np.where(wide, -180.0, x - dx), np.where(wide, 180.0, x + dx)
            a[1], b[1] = np.maximum(y - dy, -90.0), np.minimum(y + dy, 90.0)
            a[:2, ~ok] = b[:2, ~ok] = np.nan
            a[2], b[2] = days(yy, mm, dd)
            hm, hy = (mm >= 1) & (mm <= 12), ~np.isnan(a[2])
            a[3], b[3] = np.where(hm, mm, np.where(hy, 1.0, np.nan)), np.where(hm, mm, np.where(hy, 12.0, np.nan))
            a[4] = b[4] = np.where(u >= 0, u, np.nan)
            lo, hi = np.empty((5, m), np.float32), np.empty((5, m), np.float32)
            for j in range(5):
                miss = np.isnan(a[j]) | np.isnan(b[j])
                lo[j], hi[j] = f32(np.where(miss, 0.0, a[j]), np.where(miss, 0.0, b[j]))
                lo[j, miss] = hi[j, miss] = MISSING[j]
            L.append(lo), H.append(hi)
            cc, cv = _codes(t[name["countrycode"]])
            for c in np.unique(cc[ok & (cc >= 0)]).tolist():
                s = ok & (cc == c)
                z, w = [float(lo[0, s].min()), float(lo[1, s].min()), float(hi[0, s].max()), float(hi[1, s].max())], countries.get(cv[c])
                countries[cv[c]] = z if w is None else [min(z[0], w[0]), min(z[1], w[1]), max(z[2], w[2]), max(z[3], w[3])]
        n += m
        if limit is not None and n >= limit:
            break
    return dict(lo=np.concatenate(L, 1) if boxes else None, hi=np.concatenate(H, 1) if boxes else None, code=np.concatenate(C), paths=list(number), keys=keys, countries=countries, n=n)


class Tree:
    """taxa in alphabetical order from the top of the tree: every taxon with all below it is an interval of numbers"""

    def __init__(self, paths):
        self.nodes = sorted({p[:k] for p in paths for k in range(1, len(p) + 1)})
        self.number = {p: i for i, p in enumerate(self.nodes)}
        self._name = None

    def interval(self, first, last):
        """numbers from the first record of the subtree `first` to the last record of the subtree `last`"""
        return bisect.bisect_left(self.nodes, first), bisect.bisect_right(self.nodes, last + (TOP,)) - 1

    def by_name(self, depth, name):
        """path of the only taxon with this name at this rank (1 kingdom to 7 species), or None"""
        if self._name is None:
            self._name = {}
            for p in self.nodes:
                k = (len(p), p[-1])
                self._name[k] = None if k in self._name else p
        return self._name.get((depth, name))

    def place(self, names):
        """path of a taxon given by its names at the seven ranks (None or '' = unknown) in another taxonomy: below the deepest ancestor that the tree knows by name"""
        names = [x or "" for x in names]
        while names and not names[-1]:
            names.pop()
        for d in range(len(names), 0, -1):
            p = self.by_name(d, names[d - 1]) if names[d - 1] else None
            if p:
                return p + tuple(names[d:])
        return None


# ------------------------------------------------------------------------------------------------ requests
def reduce_filter(p):
    """the filter without anything that is not needed for a box: conditions on other attributes become {'type': 'other'}"""
    t = str(p.get("type", "")).lower()
    if t in ("and", "or"):
        return dict(type=t, predicates=[reduce_filter(x) for x in p.get("predicates", [])])
    if t == "not":
        return dict(type="other")
    if t == "within":
        xy = [(float(a), float(b)) for a, b in _WKT.findall(str(p.get("geometry", "")))]
        return dict(type="area", box=[min(x for x, _ in xy), min(y for _, y in xy), max(x for x, _ in xy), max(y for _, y in xy)]) if xy else dict(type="other")
    if t == "geodistance":
        m = re.match(r"\s*([\d.]+)\s*([a-z]*)", str(p.get("distance")).lower())
        if not m:
            return dict(type="other")
        r, la, lo = float(m.group(1)) * dict(km=1000.0, m=1.0, mi=1609.344).get(m.group(2) or "m", 1.0), float(p["latitude"]), float(p["longitude"])
        dy = r / 110574.0
        dx = r / (111320.0 * max(float(np.cos(np.radians(min(abs(la) + dy, 90.0)))), 1e-6))
        return dict(type="area", box=[lo - dx, la - dy, lo + dx, la + dy])
    key = str(p.get("key", p.get("parameter", ""))).upper()
    if key not in _TAXON and key not in _NAMED and key not in ("COUNTRY", "COUNTRY_CODE", "HAS_COORDINATE"):
        return dict(type="other")
    if t == "range":
        return dict(type="and", predicates=[dict(type={"gte": "greaterthanorequals", "gt": "greaterthan", "lte": "lessthanorequals", "lt": "lessthan"}.get(k.lower(), k.lower()), key=key, value=str(v)) for k, v in (p.get("value") or {}).items() if v is not None])
    if t == "in":
        return dict(type="in", key=key, values=[str(v) for v in p.get("values", [])])
    if t in ("equals", "like", "greaterthan", "greaterthanorequals", "lessthan", "lessthanorequals"):
        return dict(type=t, key=key, value=str(p.get("value")))
    return dict(type="other")


_WKT = re.compile(r"(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s+(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)")


def taxon_values(p, acc=None):
    """all taxon keys that a reduced filter names"""
    acc = set() if acc is None else acc
    if p.get("key") in _TAXON:
        acc.update(p.get("values") or [p.get("value")])
    for q in p.get("predicates", []):
        taxon_values(q, acc)
    return acc


class Absent(Exception):
    """the request names only taxa or countries that cannot be placed"""


def filter_box(p, taxon, countries, note=None):
    """smallest box of a reduced filter: {attribute: (low, high)}; for the taxon a pair of paths, from the first record below the first to the last record below the second.
    AND is the intersection, OR and lists are the hull. taxon: key -> path or None; note: dictionary that counts what the box cannot say."""
    note = {} if note is None else note

    def both(a, b):
        out = dict(a)
        for k, (x, y) in b.items():
            if k not in out:
                out[k] = (x, y)
            elif k == "taxon":
                out[k] = (max(x, out[k][0]), min(y, out[k][1], key=lambda z: z + (TOP,)))
            else:
                out[k] = (max(x, out[k][0]), min(y, out[k][1]))
        return out

    def hull(L):
        keys = set.intersection(*[set(z) for z in L]) if L else set()
        return {k: (min(z[k][0] for z in L), max((z[k][1] for z in L), key=(lambda z: z + (TOP,)) if k == "taxon" else None)) for k in sorted(keys)}

    def day(s):
        m = re.match(r"\s*(\d{4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?", s)
        if not m:
            return None
        a, b = days(*[np.array([float(x) if x else np.nan]) for x in m.groups()])
        return float(a[0]), float(b[0])

    def leaf(key, op, v):
        if key in _TAXON:
            z = taxon(v)
            if not z:
                raise Absent("taxon")
            return {"taxon": (z, z)}
        if key in ("COUNTRY", "COUNTRY_CODE"):
            c = countries.get(v.upper())
            if c is None:
                raise Absent("country")
            return {"lon": (c[0], c[2]), "lat": (c[1], c[3])}
        if key == "HAS_COORDINATE":
            return {}
        name = _NAMED[key]
        iv = [None if x.strip() in ("", "*") else day(x) if name == "date" else (float(x), float(x)) for x in (re.split(r"[,/]", v) if re.search(r"[,/]", v) else [v])]
        if len(iv) == 2:                                             # "a,b" is a closed range, "*" is open
            return {name: (iv[0][0] if iv[0] else -INF, iv[1][1] if iv[1] else INF)}
        if iv[0] is None:
            return {}
        a, b = iv[0]
        return {name: {"greaterthanorequals": (a, INF), "greaterthan": (b, INF), "lessthanorequals": (-INF, b), "lessthan": (-INF, a)}.get(op, (a, b))}

    def walk(p):
        t = p["type"]
        if t == "and":
            out = {}
            for q in p["predicates"]:
                out = both(out, walk(q))
            return out
        if t == "or":
            return some([lambda q=q: walk(q) for q in p["predicates"]])
        if t == "in":
            return some([lambda v=v: leaf(p["key"], "equals", v) for v in p["values"]])
        if t == "area":
            note["area"] = note.get("area", 0) + 1
            return {"lon": (p["box"][0], p["box"][2]), "lat": (p["box"][1], p["box"][3])}
        if t == "other":
            note["other"] = note.get("other", 0) + 1
            return {}
        return leaf(p["key"], t, p["value"])

    def some(F):
        """hull of the branches that can be placed; at least half of them must be"""
        L, bad = [], None
        for f in F:
            try:
                L.append(f())
            except Absent as e:
                bad = e
                note["not_placed"] = note.get("not_placed", 0) + 1
        if len(F) > 1:
            note["list"] = max(note.get("list", 0), len(F))
        if not L or 2 * len(L) < len(F):
            raise bad or Absent("empty list")
        return hull(L)
    box = {k: v for k, v in walk(p).items() if k == "taxon" or v[0] > -INF or v[1] < INF}
    return {k: v for k, v in box.items() if not (k == "lon" and v[0] <= -180 and v[1] >= 180) and not (k == "lat" and v[0] <= -90 and v[1] >= 90)}


def is_empty(box):
    return any(a > (b + (TOP,) if k == "taxon" else b) for k, (a, b) in box.items())


def save_requests(path, rows, about):
    """[window, number and start, run, created, records delivered, box, notes] as compressed text; open ends are null, a single taxon stands once, limits have five decimals"""
    short = lambda k, v: ([list(v[0])] if v[0] == v[1] else [list(v[0]), list(v[1])]) if k == "taxon" else [None if abs(x) == INF else round(x, 5) for x in v]
    text = json.dumps(dict(fields=about, requests=[[*r[:5], {k: short(k, v) for k, v in r[5].items()}, r[6]] for r in rows]), separators=(",", ":"), ensure_ascii=False)
    with open(path, "wb") as f:
        f.write(lzma.compress(text.encode(), preset=9))


def load_requests(path):
    rows = json.loads(lzma.open(path).read())["requests"]
    for r in rows:
        r[5] = {k: (tuple(v[0]), tuple(v[-1])) if k == "taxon" else (-INF if v[0] is None else v[0], INF if v[1] is None else v[1]) for k, v in r[5].items()}
    return rows


def to_arrays(boxes, tree):
    """boxes -> workload (p, q) in the order of ATTRIBUTES, float32 rounded outward; an open lower end starts at the smallest valid value, so that missing values never qualify"""
    p, q = np.full((len(boxes), 6), -np.inf), np.full((len(boxes), 6), np.inf)
    for i, b in enumerate(boxes):
        for k, (x, y) in b.items():
            j = ATTRIBUTES.index(k)
            if k == "taxon":
                x, y = tree.interval(tuple(x), tuple(y))
            p[i, j], q[i, j] = max(x, LEAST[j]), y
    a, b = f32(np.where(np.isfinite(p), p, 0), np.where(np.isfinite(q), q, 0))
    return np.where(np.isfinite(p), a, -np.inf).astype(np.float32), np.where(np.isfinite(q), b, np.inf).astype(np.float32)


# ------------------------------------------------------------------------------------------------ names of taxa outside of the table
def backbone_names(open_text, wanted):
    """names at the seven ranks for numbers of the older GBIF taxonomy (file simple.txt, tab-separated, 30 columns: 0 number, 10 to 16 the numbers of kingdom to species, 19 name).
    The text is read twice: for the rows of the wanted numbers, then for the names of all numbers in these rows"""
    wanted, row, name = set(wanted), {}, {}
    with open_text() as f:
        for line in f:
            if line[:line.index("\t")] in wanted:
                c = line.split("\t", 17)
                row[c[0]] = c[10:17]
    ids = {i for r in row.values() for i in r}
    with open_text() as f:
        for line in f:
            if line[:line.index("\t")] in ids:
                c = line.split("\t", 20)
                name[c[0]] = c[19]
    return {k: [name.get(i) for i in r] for k, r in row.items()}


def numbers_of_window(starts, borders, begin, end):
    """intervals of download numbers per start of the service between two dates; starts: [start, largest number, date], borders: {date: [[start, number, date], ...]}"""
    out = []
    lo, hi = {s: n for s, n, _ in borders[begin]}, {s: n for s, n, _ in borders[end]}
    when = lambda s: "20%s-%s-%s" % (s[:2], s[2:4], s[4:6])
    for s, n, last in starts:
        if last and last[:10] >= begin and when(s) < end:
            a, b = lo.get(s, 1) if when(s) < begin else 1, hi.get(s, n) if last[:10] >= end else n
            if b > a:
                out.append((s, a, b))
    return out


def draw_numbers(windows, k, rng):
    """k different downloads at random from the windows"""
    size = np.array([b - a for _, a, b in windows])
    at, cum = np.sort(rng.permutation(int(size.sum()))[:k]) if size.sum() < 5_000_000 else None, np.r_[0, np.cumsum(size)]
    w = np.searchsorted(cum, at, "right") - 1
    keys = [f"{windows[i][1] + int(x - cum[i]):07d}-{windows[i][0]}" for i, x in zip(w.tolist(), at.tolist())]
    return [keys[i] for i in rng.permutation(len(keys))]
