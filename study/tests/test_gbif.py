"""Rules for requests and records of the first log, on hand-made cases with known answers."""
import datetime as dt, io, json
import numpy as np
from worth import gbif as B

A = ("Animalia", "Chordata", "Aves", "Passeriformes", "Paridae", "Parus")
PATHS = [A + ("Parus major",), A + ("Parus minor",), A[:5] + ("Cyanistes", "Cyanistes caeruleus"), A[:3], ("Animalia", "Arthropoda", "Insecta", "Odonata"), ("Plantae", "Tracheophyta", "Liliopsida", "Poales", "Poaceae", "Poa", "Poa annua"), ("Plantae",)]
KEYS = {"M": PATHS[0], "N": PATHS[1], "PARUS": A, "AVES": A[:3], "OD": PATHS[4], "POA": PATHS[5], "PL": PATHS[6]}
LAND = {"DE": [5.0, 47.0, 15.0, 55.0], "FR": [-5.0, 41.0, 10.0, 51.0]}
TREE = B.Tree(PATHS)


def box(p, note=None):
    return B.filter_box(B.reduce_filter(p), KEYS.get, LAND, note)


def test_tree():
    n = TREE.number
    a, b = TREE.interval(A[:3], A[:3])
    inside = [p for p in TREE.nodes if p[:3] == A[:3]]
    assert b - a + 1 == len(inside) and all(a <= n[p] <= b for p in inside)
    a, b = TREE.interval(PATHS[0], PATHS[0])
    assert a == b == n[PATHS[0]]
    assert TREE.place(["Animalia", "Chordata", "Aves", None, None, "Parus", "Parus cinereus"]) == A + ("Parus cinereus",)
    assert TREE.place(["Animalia", "X", "Aves", "Y", "Nofamily", "Nogenus", "Nogenus alba"]) == A[:3] + ("Y", "Nofamily", "Nogenus", "Nogenus alba")
    assert TREE.place([None] * 7) is None


def test_filters():
    assert box(dict(type="equals", key="TAXON_KEY", value="M")) == {"taxon": (PATHS[0], PATHS[0])}
    note = {}
    z = box(dict(type="and", predicates=[dict(type="equals", key="TAXON_KEY", value="AVES"), dict(type="equals", key="COUNTRY", value="DE"), dict(type="greaterThanOrEquals", key="YEAR", value="2000"), dict(type="equals", key="RECORDED_BY", value="somebody"), dict(type="equals", key="HAS_COORDINATE", value="true"), dict(type="not", predicate=dict(type="equals", key="YEAR", value="2005"))]), note)
    day = lambda y, m, d: float((np.datetime64(dt.date(y, m, d)) - B.DAY0).astype(int))
    assert z == {"taxon": (A[:3], A[:3]), "lon": (5.0, 15.0), "lat": (47.0, 55.0), "date": (day(2000, 1, 1), B.INF)} and note["other"] == 2
    assert box(dict(type="lessThan", key="YEAR", value="1900")) == {"date": (-B.INF, day(1900, 1, 1))} or box(dict(type="lessThan", key="YEAR", value="1900"))["date"][1] == day(1900, 1, 1)
    assert box(dict(type="equals", key="YEAR", value="1990,2000"))["date"] == (day(1990, 1, 1), day(2000, 12, 31))
    assert box(dict(type="range", key="EVENT_DATE", value=dict(gte="2010-02", lte="2010-03-05")))["date"] == (day(2010, 2, 1), day(2010, 3, 5))
    assert box({"type": "within", "geometry": "POLYGON((1 2, 3 2, 3 5.5, 1 5.5, 1 2))"}) == {"lon": (1.0, 3.0), "lat": (2.0, 5.5)}
    assert box(dict(type="or", predicates=[dict(type="equals", key="COUNTRY", value="DE"), dict(type="equals", key="COUNTRY", value="FR")])) == {"lon": (-5.0, 15.0), "lat": (41.0, 55.0)}
    assert box(dict(type="or", predicates=[dict(type="equals", key="COUNTRY", value="DE"), dict(type="equals", key="TAXON_KEY", value="M")])) == {}
    assert box(dict(type="in", key="TAXON_KEY", values=["M", "N", "POA"])) == {"taxon": (PATHS[0], PATHS[5])}
    assert box(dict(type="in", key="TAXON_KEY", values=["OD", "PARUS"])) == {"taxon": (PATHS[4], A)}                      # Arthropoda stands before Chordata
    assert box(dict(type="and", predicates=[dict(type="in", key="TAXON_KEY", values=["AVES", "PL"]), dict(type="equals", key="TAXON_KEY", value="PARUS")])) == {"taxon": (A, A)}
    for bad in (dict(type="equals", key="TAXON_KEY", value="unknown"), dict(type="in", key="TAXON_KEY", values=["M", "x", "y"]), dict(type="equals", key="COUNTRY", value="ZZ")):
        try:
            box(bad)
            assert False
        except B.Absent:
            pass
    assert box(dict(type="in", key="TAXON_KEY", values=["M", "x"]), note) and note["not_placed"] == 1
    assert "somebody" not in json.dumps(B.reduce_filter(dict(type="and", predicates=[dict(type="equals", key="RECORDED_BY", value="somebody"), dict(type="in", key="IDENTIFIED_BY", values=["somebody"]), dict(type="like", key="CATALOG_NUMBER", value="somebody*")])))
    assert B.is_empty({"lon": (3.0, 2.0)}) and not B.is_empty({"lon": (2.0, 2.0)}) and B.is_empty({"taxon": (PATHS[5], PATHS[0])}) and not B.is_empty({"taxon": (PATHS[0], A)})


def test_hull_and_intersection_of_taxa_against_sets():
    g, all_ = np.random.default_rng(3), TREE.nodes
    inside = lambda z: {p for p in all_ if z[0] <= p and p <= z[1] + (B.TOP,)}
    sub = lambda p: {q for q in all_ if q[:len(p)] == p}
    for _ in range(300):
        i, j = (all_[int(k)] for k in g.integers(0, len(all_), 2))
        K = {"a": i, "b": j}
        o = B.filter_box(dict(type="in", key="TAXON_KEY", values=["a", "b"]), K.get, {})["taxon"]
        assert sub(i) | sub(j) <= inside(o)
        n = B.filter_box(dict(type="and", predicates=[dict(type="equals", key="TAXON_KEY", value=v) for v in "ab"]), K.get, {})
        assert (set() if B.is_empty(n) else inside(n["taxon"])) == sub(i) & sub(j)
        assert TREE.interval(*o) == (min(TREE.number[p] for p in inside(o)), max(TREE.number[p] for p in inside(o)))


def test_records():
    import pyarrow as pa, pyarrow.parquet as pq
    n = 7
    t = pa.table(dict(kingdom=["Animalia"] * 5 + ["Plantae", None], phylum=["Chordata"] * 4 + [None, None, None], **{"class": ["Aves"] * 4 + [None] * 3}, order=["Passeriformes"] * 3 + [None] * 4, family=["Paridae"] * 3 + [None] * 4, genus=["Parus"] * 3 + [None] * 4,
                      species=["Parus major", "Parus major", "Parus minor"] + [None] * 4, taxonkey=["M", "M", "N", "AVES", "AN", "PL", None], countrycode=["DE", "DE", "FR", "FR", None, "DE", "DE"],
                      decimallongitude=[10.0, 11.0, 2.0, 179.999, None, 8.0, 7.0], decimallatitude=[50.0, 51.0, 48.0, 10.0, None, 89.9999, 49.0], coordinateuncertaintyinmeters=[1000.0, None, 0.0, 1000.0, 5.0, 1000.0, None],
                      year=pa.array([2000, 2001, 1999, None, 1900, 2020, 2020], pa.int32()), month=pa.array([2, 13, None, 5, 1, 12, 2], pa.int32()), day=pa.array([29, 1, None, 5, 40, 31, 30], pa.int32())))
    f = io.BytesIO()
    pq.write_table(t, f)
    R = B.read_records([f])
    lo, hi = R["lo"], R["hi"]
    assert R["n"] == n and R["paths"][R["code"][0]] == A + ("Parus major",) and R["paths"][R["code"][3]] == A[:3] and R["paths"][R["code"][6]] == () and R["keys"]["AN"] == ("Animalia",)
    dy, dx = 1000 / 110574, 1000 / (111320 * np.cos(np.radians(50 + 1000 / 110574)))
    assert lo[1, 0] <= 50 - dy < lo[1, 0] + 1e-4 and hi[1, 0] >= 50 + dy > hi[1, 0] - 1e-4 and lo[0, 0] <= 10 - dx and hi[0, 0] >= 10 + dx and hi[0, 0] - lo[0, 0] < 2 * dx + 1e-4
    assert lo[0, 1] == hi[0, 1] == 11 and (lo[0, 3], hi[0, 3]) == (-180, 180) and (lo[0, 5], hi[0, 5], hi[1, 5]) == (-180, 180, 90) and lo[0, 4] == hi[0, 4] == -999
    d = lambda y, m, k: (np.datetime64(dt.date(y, m, k)) - B.DAY0).astype(int)
    assert lo[2].tolist() == [d(2000, 2, 29), d(2001, 1, 1), d(1999, 1, 1), -1e7, d(1900, 1, 1), d(2020, 12, 31), d(2020, 2, 1) + 29]
    assert hi[2].tolist() == [d(2000, 2, 29), d(2001, 12, 31), d(1999, 12, 31), -1e7, d(1900, 1, 31), d(2020, 12, 31), d(2020, 2, 1) + 29]
    assert (lo[3, 0], hi[3, 0], lo[3, 1], hi[3, 1], lo[3, 3], hi[3, 3]) == (2, 2, 1, 12, 5, 5) and lo[4].tolist() == [1000, -1, 0, 1000, 5, 1000, -1]
    assert R["countries"]["FR"][:2] == [-180.0, float(lo[1, 3])] and set(R["countries"]) == {"DE", "FR"}
    p, q = B.to_arrays([{"taxon": (A[:3], A[:3]), "date": (-B.INF, 5.0)}, {"lon": (1.1, 2.2)}], B.Tree(R["paths"]))
    assert p.shape == (2, 6) and p[0, 2] == -621000 and q[0, 2] == 5 and np.isinf(p[1, [1, 2, 3, 4, 5]]).all() and p[1, 0] <= 1.1 and q[1, 0] >= 2.2


def test_numbers():
    starts = [["240101000000000", 1000, "2024-06-30T10:00"], ["240701000000000", 500, "2025-02-01T00:00"], ["250202000000000", 90, "2025-12-31T00:00"]]
    borders = {"2024-03-01": [["240101000000000", 400, "x"]], "2025-01-01": [["240701000000000", 450, "x"]]}
    W = B.numbers_of_window(starts, borders, "2024-03-01", "2025-01-01")
    assert W == [("240101000000000", 400, 1000), ("240701000000000", 1, 450)]
    k = B.draw_numbers(W, 200, np.random.default_rng(1))
    assert len(set(k)) == 200 and all((s == "240101000000000" and 400 <= int(n) < 1000) or (s == "240701000000000" and 1 <= int(n) < 450) for n, s in (x.split("-") for x in k)) and k == B.draw_numbers(W, 200, np.random.default_rng(1))


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("PASS", k, flush=True)
