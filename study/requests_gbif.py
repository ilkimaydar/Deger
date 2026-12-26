#!/usr/bin/env python3
"""Draws public download requests of GBIF at random by their numbers and reduces every one to a box. Dates, sizes and boxes are kept, never a name of a user.
usage: requests_gbif.py plan.json out/requests.json.xz        plan: starts, borders, windows [name, begin, end, how many], series, seed, files of the table, rate"""
import collections, gzip, hashlib, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from worth import gbif as B, net

T0 = time.time()
PLAN = json.load(open(sys.argv[1]))
API, S3 = net.Host(PLAN["rate"]), net.Host(50)
RAW = os.environ.get("RAW", "raw")
os.makedirs(RAW, exist_ok=True)
SMALL = 20                                                           # longer lists of taxa may miss keys that neither the table nor the older taxonomy knows


def say(*a):
    print(f"{time.time() - T0:7.1f} s ", *a, flush=True)


def fetch(url, path):
    s, b = S3.get(url, timeout=600)
    assert s == 200 and b, (url, s)
    open(path, "wb").write(b)
    return dict(url=url, bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


rng = np.random.default_rng(PLAN["seed"])
jobs = []                                                            # (window, key, series)
for name, begin, end, k in PLAN["windows"]:
    W = B.numbers_of_window(PLAN["starts"], PLAN["borders"], begin, end)
    say(name, "numbered downloads in the window:", sum(b - a for _, a, b in W))
    jobs += [(name, key, -1) for key in B.draw_numbers(W, k, rng)]
for name, begin, end, runs, length in PLAN.get("series", []):
    W = [(s, a, b - length) for s, a, b in B.numbers_of_window(PLAN["starts"], PLAN["borders"], begin, end) if b - a > 2 * length]
    for i, key in enumerate(B.draw_numbers(W, runs, rng)):
        n, s = key.split("-")
        jobs += [(name, f"{int(n) + z:07d}-{s}", i) for z in range(length)]
for name, keys in PLAN.get("keys", {}).items():                       # requests named by their numbers
    jobs += [(name, key, -1) for key in keys]
skip = set(PLAN.get("leave out", []))
jobs = [j for j in jobs if j[1] not in skip or j[0] in PLAN.get("keys", {})]
jobs = [jobs[i] for i in rng.permutation(len(jobs))]                 # a run that ends early still has a random part of everything
say(len(jobs), "requests to read, at most", PLAN["rate"], "a second")


def read(job):
    s, j = API.json("https://api.gbif.org/v1/occurrence/download/" + job[1])
    if s != 200 or not j:
        return job, None, f"status {s}"
    q = j.get("request") or {}
    p, tax = q.get("predicate"), q.get("checklistKey")
    head = [str(j.get("created"))[:16], int(j.get("totalRecords") or 0), "col" if tax == B.COL else "old"]
    if not p:
        return job, head, "sql" if q.get("sql") or str(q.get("type", "")).upper().startswith("SQL") else "no filter"
    return job, head, B.reduce_filter(p)


raw, limit = [], PLAN.get("seconds", 3000)
with ThreadPoolExecutor(8) as ex:
    for a in range(0, len(jobs), 400):
        if time.time() - T0 > limit:
            say("time is up")
            break
        raw += list(ex.map(read, jobs[a:a + 400]))
        if a % 2000 == 0:
            say(len(raw), "read; told to slow down", API.slowed, "times")
say(len(raw), "requests read,", API.calls, "calls")

# names of the taxa: from the records of the table, then from the older taxonomy, then one question each to the species service
info = dict(files=[], calls=API.calls, slowed=API.slowed)
paths = []
for u in PLAN["files"]:
    p = os.path.join(RAW, "t_" + u.rsplit("/", 1)[1] + ".parquet")
    if not os.path.exists(p):
        info["files"].append(fetch(u, p))
    paths.append(p)
R = B.read_records(paths)
tree = B.Tree(R["paths"])
say("table:", R["n"], "records,", len(R["paths"]), "different taxa,", len(R["keys"]), "keys")
need = collections.defaultdict(collections.Counter)
for _, h, p in raw:
    if h and isinstance(p, dict):
        v = B.taxon_values(p)
        for x in v:
            need["old" if h[2] == "old" and x.isdigit() else "col"][x] += 1 if len(v) <= SMALL else 0
known = {("col", k): p for k, p in R["keys"].items()}
if need["old"]:
    f = os.path.join(RAW, "simple.txt.gz")
    if not os.path.exists(f):
        info["files"].append(fetch(PLAN["older_taxonomy"], f))
    row = B.backbone_names(lambda: gzip.open(f, "rt", encoding="utf-8"), need["old"])
    for k, names in row.items():
        p = tree.place(names)
        if p:
            known["old", k] = p
    say("older taxonomy:", len(need["old"]), "numbers asked for,", len(row), "found,", sum(("old", k) in known for k in need["old"]), "placed in the tree")
    del row
missing = [k for k, c in need["col"].most_common() if ("col", k) not in known and c > 0][:PLAN.get("most_questions", 12000)]
say("keys of the present taxonomy:", len(need["col"]), "| not in the table and asked for:", len(missing))


def ask(k):
    s, j = API.json("https://api.gbif.org/v2/species/match?" + PLAN["species_question"].format(key=k))
    c = {str(x.get("rank")).lower(): x.get("name") for x in (j or {}).get("classification") or []}
    return k, tree.place([c.get(r) for r in B.RANKS]) if c else None


with ThreadPoolExecutor(8) as ex:
    for k, p in ex.map(ask, missing):
        if p:
            known["col", k] = p
say("placed by the species service:", sum(("col", k) in known for k in missing))

out, why = [], collections.defaultdict(collections.Counter)
limits = {w[0]: (w[1], w[2]) for w in PLAN["windows"] + PLAN.get("series", [])}
for (name, key, run), h, p in raw:
    if h and name in limits and not limits[name][0] <= h[0][:10] < limits[name][1]:
        why[name]["outside of the window"] += 1                      # the number of the first download of a day is known to a few numbers only
        continue
    if isinstance(p, str):
        why[name][p] += 1
        continue
    note = {}
    look = lambda v, t=h[2]: known.get(("old" if t == "old" and v.isdigit() else "col", v))
    try:
        b = B.filter_box(p, look, R["countries"], note)
    except B.Absent as e:
        why[name][f"{e} without a place"] += 1
        continue
    except Exception as e:                                           # a value that is no number or no date
        why[name]["not understood: " + type(e).__name__] += 1
        continue
    if not b or B.is_empty(b):
        why[name]["no limit on the six attributes" if not b else "empty"] += 1
        continue
    why[name]["used"] += 1
    out.append([name, key, run, h[0], h[1], b, [note.get("area", 0), note.get("list", 1), note.get("other", 0), note.get("not_placed", 0), int(h[2] == "old")]])
out.sort(key=lambda z: (z[0], z[2], z[3], z[1]))
info.update(outcome={k: dict(v.most_common()) for k, v in why.items()}, records=R["n"], calls=API.calls, slowed=API.slowed, seconds=round(time.time() - T0), used=len(out), read=len(raw))
say(json.dumps(info["outcome"]))
os.makedirs(os.path.dirname(sys.argv[2]), exist_ok=True)
B.save_requests(sys.argv[2], out, "[window, number and start, run in a row (-1: random), created, records delivered, box, [areas, longest list, conditions on other attributes, taxa not placed, names of the older taxonomy]]; taxon as names from the kingdom down")
info["sha256"] = hashlib.sha256(open(sys.argv[2], "rb").read()).hexdigest()
json.dump(info, open(os.path.join(os.path.dirname(sys.argv[2]), "result.json"), "w"), indent=0)
say("done:", len(out), "requests, sha256", info["sha256"])
