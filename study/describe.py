#!/usr/bin/env python3
"""What the logged queries look like: which attributes they limit, how, and how often the same box comes back.
usage: describe.py logs.csv requests.json.xz [requests.json.xz] [train.jsonl]        frozen lists of requests, and the collection of queries on posts"""
import collections, csv, datetime as dt, json, sys
import numpy as np
from worth import data, gbif, stack

out, INF = [["log", "window", "measure", "value"]], float("inf")
share = lambda n, of: round(100 * n / max(of, 1), 1)


def put(log, window, **kw):
    for k, v in kw.items():
        out.append([log, window, k.replace("_", " "), v])


def common(log, window, boxes, groups):
    """number of queries, of different boxes, and which groups of attributes they limit (percent)"""
    n = len(boxes)
    C = collections.Counter(json.dumps(b, sort_keys=True) for b in boxes)
    S = collections.Counter(tuple(g for g, names in groups.items() if any(a in b for a in names)) for b in boxes)
    put(log, window, queries=n, different_boxes=len(C), **{"percent in the ten most frequent boxes": share(sum(v for _, v in C.most_common(10)), n)})
    for g in groups:
        put(log, window, **{"percent that limit " + g: share(sum(v for s, v in S.items() if g in s), n)})
    for i in (1, 2, 3):
        put(log, window, **{f"percent that limit {('one', 'two', 'three or more')[i - 1]} of them": share(sum(v for s, v in S.items() if (len(s) == i if i < 3 else len(s) >= 3)), n)})
    for s, v in S.most_common(6):
        put(log, window, **{"percent with exactly " + (" + ".join(s) or "none of them"): share(v, n)})


def requests(rows):
    G = {"taxon": ("taxon",), "place": ("lon", "lat"), "date": ("date",), "month": ("month",), "uncertainty": ("uncertainty",)}
    for w in dict.fromkeys(r[0] for r in rows):
        R = [r for r in rows if r[0] == w]
        if len(R) < 100:
            continue
        common("gbif", w, [r[5] for r in R], G)
        n = len(R)
        put("gbif", w, **{"percent whose box holds the whole filter": share(sum(r[6][0] == 0 and r[6][1] <= 1 and r[6][2] == 0 for r in R), n), "percent with names of the older taxonomy": share(sum(r[6][4] for r in R), n)})
        D = collections.Counter("several taxa" if r[5]["taxon"][0] != r[5]["taxon"][1] else gbif.RANKS[len(r[5]["taxon"][0]) - 1] for r in R if "taxon" in r[5])
        for k in (*gbif.RANKS[::-1], "several taxa"):
            put("gbif", w, **{"of those with a taxon, percent: " + k: share(D[k], sum(D.values()))})
        day = lambda v: dt.date(1700, 1, 1) + dt.timedelta(days=int(v))
        V = [(r[5]["date"], dt.date.fromisoformat(r[3][:10])) for r in R if "date" in r[5]]
        new_year = sum(a > -INF and (day(a).month, day(a).day) == (1, 1) for (a, _), _ in V)
        to_now = sum(b == INF or day(min(b, 146000)) >= dt.date(t.year, 1, 1) for (_, b), t in V)
        put("gbif", w, **{"of those with a date, percent that begin on 1 January": share(new_year, len(V)), "of those with a date, percent without a first day": share(sum(a == -INF for (a, _), _ in V), len(V)), "of those with a date, percent that reach the year of the request": share(to_now, len(V))})
        P = [r[5] for r in R if "lon" in r[5] and "lat" in r[5]]
        wide = [(b["lon"][1] - b["lon"][0]) * (b["lat"][1] - b["lat"][0]) / (360 * 180) for b in P if all(abs(x) < INF for x in (*b["lon"], *b["lat"]))]
        put("gbif", w, **{"of those with a place, median percent of the map": round(100 * float(np.median(wide)), 3)})


rows = [r for f in sys.argv[2:] if f.endswith(".xz") for r in gbif.load_requests(f)]
requests(rows)
for f in sys.argv[2:]:
    if f.endswith(".jsonl"):
        Q = data.read_queries(f)
        G = {a: (a,) for a in stack.NAMES}
        for name, (a, b), values in (("asked", (2019, 2020), False), ("logged", (2016, 2018), False), ("six or more years", (2010, 2013), False), ("asked with values", (2019, 2020), True), ("logged with values", (2016, 2018), True)):
            common("stack", name, [{k: [str(x) for x in np.ravel(np.array(v, object))] for k, v in q.items()} for t, q, wait in Q if a <= t.year <= b and (values or not wait)], G)
csv.writer(open(sys.argv[1], "w", newline="")).writerows(out)
print(len(out) - 1, "rows")
