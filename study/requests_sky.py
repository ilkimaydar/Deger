#!/usr/bin/env python3
"""Draws random ten-second slices from the public log of SkyServer and reduces every statement on the photometric table to a box. Kept: minute, tool, box, number of further conditions. Never asked for: addresses, persons, computers.
usage: requests_sky.py plan.json out/queries.json.xz        plan: seed, windows [name, begin, end, slices], pause"""
import collections, csv, datetime as dt, hashlib, io, json, os, sys, time, urllib.parse, urllib.request
import numpy as np
from worth import net, sky, sky_data

PLAN, T0 = json.load(open(sys.argv[1])), time.time()
PAGE = "https://skyserver.sdss.org/log/en/traffic/x_sql.asp"
csv.field_size_limit(10 ** 8)


def ask(sql):
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(net._where(PAGE), headers=net.AGENT, data=urllib.parse.urlencode({"cmd": sql, "format": "csv"}).encode()), timeout=120) as r:
                R = list(csv.DictReader(io.StringIO(r.read().decode("utf-8", "replace"))))
            if not R or "statement" in R[0]:
                return R
        except Exception as e:
            print("   again:", type(e).__name__, flush=True)
        time.sleep(5 * (k + 1))
    return None


g, rows, why = np.random.default_rng(PLAN["seed"]), [], collections.defaultdict(collections.Counter)
jobs = []
for name, begin, end, k in PLAN["windows"]:
    a, b = dt.datetime.fromisoformat(begin), dt.datetime.fromisoformat(end)
    jobs += [(name, a + dt.timedelta(seconds=10 * int(x))) for x in np.sort(g.permutation(int((b - a).total_seconds()) // 10)[:k])]
jobs = [jobs[i] for i in g.permutation(len(jobs))]
for n, (name, t) in enumerate(jobs):
    R = ask(f"select theTime, access, error, statement from SqlLog where yy={t.year} and mm={t.month} and dd={t.day} and hh={t.hour} and mi={t.minute} and ss between {t.second} and {t.second + 9}")
    if R is None:
        why[name]["slices without an answer"] += 1
        continue
    why[name]["slices"] += 1
    for r in R:
        why[name]["statements"] += 1
        kind, box, other = sky.read(r["statement"] or "")
        if r["error"] not in ("0", ""):
            kind = "with an error"
        why[name][kind] += 1
        if kind == "box":
            rows.append([name, t.replace(second=0).isoformat()[:16], r["access"], {c: [None if not np.isfinite(x) else round(x, 6) for x in v] for c, v in sorted(box.items())}, other])
    if n % 200 == 0:
        print(f"{time.time() - T0:7.0f} s  {n + 1} of {len(jobs)} slices, {len(rows)} boxes", flush=True)
    time.sleep(PLAN["pause"])
rows.sort(key=lambda r: (r[0], r[1], json.dumps(r[3], sort_keys=True), str(r[2])))
os.makedirs(os.path.dirname(sys.argv[2]), exist_ok=True)
sky_data.save_queries(sys.argv[2], rows, "[window, minute, tool, box, further conditions]")
info = dict(outcome={k: dict(v.most_common()) for k, v in why.items()}, boxes=len(rows), sha256=hashlib.sha256(open(sys.argv[2], "rb").read()).hexdigest(), seconds=round(time.time() - T0))
json.dump(info, open(os.path.join(os.path.dirname(sys.argv[2]), "result.json"), "w"))
print(json.dumps(info))
