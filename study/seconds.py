#!/usr/bin/env python3
"""Time that queries wait for their blocks on a public object store. Every block stands for a piece of `piece` bytes of a public file; neighboring blocks of one file are read with one request.
The content of the pieces does not matter, only their number, place and length. usage: seconds.py gbif plan.json out        (alone on the machine)"""
import http.client, json, os, queue, sys, threading, time
import numpy as np
from worth import data, workloads as W

T0 = time.time()


def say(*a):
    print(f"{time.time() - T0:7.1f} s ", *a, flush=True)


def pieces(hit, size, per_file):
    """(file, first byte, last byte) of the pieces that a query needs, neighbors joined within a file"""
    out, v = [], np.flatnonzero(hit)
    for run in np.split(v, np.flatnonzero((np.diff(v) != 1) | (v[1:] % per_file == 0)) + 1) if len(v) else []:
        a, b = int(run[0]), int(run[-1])
        out.append((a // per_file, a % per_file * size, (b % per_file + 1) * size - 1))
    return out


class Reader:
    """a fixed number of open connections to one host"""

    def __init__(self, host, n):
        self.host, self.work, self.done, self.errors = host, queue.Queue(), queue.Queue(), 0
        for _ in range(n):
            threading.Thread(target=self.loop, daemon=True).start()

    def loop(self):
        c = None
        while True:
            path, a, b = self.work.get()
            for attempt in range(5):
                try:
                    c = c or http.client.HTTPSConnection(self.host, timeout=60)
                    c.request("GET", path, headers={"Range": f"bytes={a}-{b}"})
                    r = c.getresponse()
                    n = len(r.read())
                    if r.status == 206 and n == b - a + 1:
                        self.done.put(n)
                        break
                    raise OSError(r.status)
                except (OSError, http.client.HTTPException):
                    self.errors += 1
                    c = None
                    time.sleep(0.2 * 2 ** attempt)
            else:
                self.done.put(0)

    def read(self, P, files):
        t = time.perf_counter()
        for f, a, b in P:
            self.work.put((files[f], a, b))
        n = sum(self.done.get() for _ in P)
        return time.perf_counter() - t, n


if __name__ == "__main__":
    LOG, PLAN, OUT = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
    os.makedirs(OUT, exist_ok=True)
    S = PLAN["seconds"]                                              # piece, connections, queries, hosts, files, layouts, limit
    D = data.load(LOG, PLAN, os.cpu_count(), say)
    T, A = D.table, next(iter(D.asked.values()))
    pool = next(iter(D.fresh))
    import zlib
    rng = lambda *name: np.random.default_rng([PLAN["seed"], zlib.crc32("|".join(map(str, name)).encode())])
    L = {"default order": T.cut()}
    r, s = PLAN["mix recipe"], tuple(PLAN["mix setting"])
    L["made-up queries"] = T.learn(W.RECIPES[r][0](T, rng("recipe", r, s, 0), PLAN["made"], *s))
    P = D.pools[pool]
    for k in S["fresh"]:
        L[f"{k} logged queries"] = T.learn(W.pick(P, np.sort(rng("fresh", pool, k, 0).permutation(len(P[0]))[:k])))
    for name in S.get("orders", []):
        L[name] = T.cut(T.order(T.orders()[name]))
    pick = np.sort(rng("timed").permutation(len(A.q[0]))[:S["queries"]])
    q = W.pick(A.q, pick)
    hits, facts = {}, {}
    for n, x in L.items():
        b, _, runs, h = x.cost(q, hits=True)
        hits[n], facts[n] = h, dict(blocks=b.tolist(), runs=runs.tolist(), mean_blocks=float(b.mean()), mean_runs=float(runs.mean()))
    say({n: (round(f["mean_blocks"], 1), round(f["mean_runs"], 1)) for n, f in facts.items()})
    per_file = S["file bytes"] // S["piece"]
    assert per_file * len(S["files"]) >= max(x.m for x in L.values()), "too few files"
    out = dict(plan=S, layouts=facts, picked=pick.tolist(), times=[], warm={})
    for host in S["hosts"]:
        R = Reader(host, S["connections"])
        warm = [R.read([(i % len(S["files"]), i * 1000, i * 1000 + 99) for i in range(64)], S["files"])[0] for _ in range(3)]
        jobs = [(n, i) for n in L for i in range(len(pick)) if facts[n]["blocks"][i] > 0]
        jobs = [jobs[i] for i in rng("order of the reads", host).permutation(len(jobs))]
        t1, done = time.time(), 0
        for n, i in jobs:
            if time.time() - t1 > S["limit"]:
                break
            z = pieces(hits[n][i], S["piece"], per_file)
            sec, got = R.read(z, S["files"])
            out["times"].append([S["hosts"].index(host), n, int(i), round(sec, 4), len(z), got])
            done += 1
        out["warm"][host] = dict(seconds_for_64_small_reads=warm, reads=done, of=len(jobs), errors=R.errors, wall=round(time.time() - t1, 1))
        say(host, out["warm"][host])
        json.dump(out, open(os.path.join(OUT, "seconds.json"), "w"))
