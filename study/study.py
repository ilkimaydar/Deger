#!/usr/bin/env python3
"""Builds the layouts of the study and counts what they cost on the asked queries.
usage: study.py gbif|stack PART plan.json out [pool]        PART: sources, mixes, scale, likeness, example (joined by +), recipes, second (alone)
pool: a part of the work, only for this pool of logged queries; what needs no log and the older queries run with the first pool
Every layout is one row: sums over the asked queries of every period, and medians. Main measure "read": records in the blocks that a query reads, in blocks of mean size; beside it the
number of blocks and of runs of neighboring blocks. evaluate.py turns the rows into worths."""
import json, os, resource, sys, time, zlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from worth import data, engine as E, likeness as L, table as TB, workloads as W

T0 = time.time()
LOG, PARTS, PLAN, OUT = sys.argv[1], sys.argv[2].split("+"), json.load(open(sys.argv[3])), sys.argv[4]
os.makedirs(OUT, exist_ok=True)
CPU = PLAN.get("threads") or os.cpu_count()


def say(*a):
    print(f"{time.time() - T0:7.1f} s ", *a, flush=True)


def answer_sums():
    """records that the asked queries ask for, in blocks of mean size, per period: what no layout can avoid"""
    out = {}
    for log, A in ASKED.items():
        n = np.concatenate(list(POOL.map(lambda s: E.answers(T.lo, T.hi, W.pick(A.q, slice(s, s + 64))), range(0, len(A.q[0]), 64)))) * T.blocks / T.n
        out[log] = dict(all=np.bincount(A.period, n, A.periods).tolist(), median=float(np.median(n)), **{c: np.bincount(A.period[on], n[on], A.periods).tolist() for c, on in A.classes.items()})
    return out


def rng(*name):
    """every workload has its own random numbers, so the order of the work changes nothing"""
    return np.random.default_rng([PLAN["seed"], zlib.crc32("|".join(map(str, name)).encode())])


D = data.load(LOG, PLAN, CPU, say)                                   # table, asked queries with periods and classes, pools of logged queries
T, ASKED, POOLS = D.table, D.asked, D.pools
FIRST = len(sys.argv) < 6 or sys.argv[5] == next(iter(D.fresh))
if len(sys.argv) > 5:
    D.fresh = {sys.argv[5]: D.fresh[sys.argv[5]]}
POOL = ThreadPoolExecutor(CPU)
ROWS, SUMS = [], {}


def sums(name, S):
    """store sums per period; one table per asked log and measure"""
    SUMS.setdefault(name, []).append(S)


def note(name, way, layout, logs=None):
    """count one layout on every asked log; for ways A and C only the main measure is kept"""
    row = dict(name=name, way=way, **{k: (round(v, 5) if isinstance(v, float) else v) for k, v in layout.info.items()}, median={})
    got = []
    for log, A in ASKED.items():
        S = {m: np.full(A.periods, np.nan) for m in ["read", "blocks", "runs"] + ["read, " + c for c in A.classes]}
        if logs is None or log in logs:
            blk, rec, run = layout.cost(A.q)
            unit = T.blocks / T.n
            row["median"][log] = float(np.median(rec) * unit)
            S["read"] = np.bincount(A.period, rec, A.periods) * unit
            if way in ("B", "none"):                                 # classes of queries: not for the mixtures, to keep the output small
                few = str(name[0]).startswith(("mix", "second mix", "widened", "moved"))
                S["blocks"], S["runs"] = np.bincount(A.period, blk, A.periods), np.bincount(A.period, run, A.periods)
                S.update({"read, " + c: np.bincount(A.period[on], rec[on], A.periods) * unit for c, on in A.classes.items() if not few})
        got.append((log, S))
    return row, got


def keep(z):
    row, got = z
    ROWS.append(row)
    for log, S in got:
        for m, v in S.items():
            sums(f"{log}|{m}", v)


def save(done):
    np.savez_compressed(os.path.join(OUT, "sums.npz"), **{k: np.array(v, np.float32) for k, v in SUMS.items()})
    R = dict(log=LOG, parts=PARTS, seed=PLAN["seed"], rows=ROWS, facts=D.facts, blocks=T.blocks, records=T.n, periods={k: np.bincount(A.period, minlength=A.periods).tolist() for k, A in ASKED.items()},
             classes={k: {c: np.bincount(A.period[on], minlength=A.periods).tolist() for c, on in A.classes.items()} for k, A in ASKED.items()}, answers=ANSWERS, seconds=round(time.time() - T0, 1), peak_GB=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20, 1), complete=done, numpy=np.__version__)
    json.dump(R, open(os.path.join(OUT, "rows.json"), "w"))


# ------------------------------------------------------------------------------------------------ sources
def recipe_jobs(k=None, seeds=None):
    for r, (f, S) in W.RECIPES.items():
        for s in S:
            for e in range(seeds or PLAN["seeds"]):
                yield ("recipe", r, s, e), (lambda f=f, s=s, n=("recipe", r, s, e): f(T, rng(*n), k or PLAN["made"], *s)), None


def drawn(pool, k, r, tag):
    """k different queries of a pool at random"""
    P = POOLS[pool]
    g = rng(tag, pool, k, r)
    return W.pick(P, np.sort(g.permutation(len(P[0]))[:k]))


def fresh_jobs(pool, logs):
    for k, reps in PLAN["fresh"][pool if pool in PLAN["fresh"] else "others"]:
        if k <= PLAN["largest share"] * len(POOLS[pool][0]):
            for r in range(reps):
                yield ("fresh", pool, k, r), (lambda k=k, r=r: drawn(pool, k, r, "fresh")), logs


def log_jobs(pool, logs):
    """what statistics of the logged queries are worth"""
    P, n = POOLS[pool], PLAN["made"]
    for e in range(PLAN["log seeds"]):
        for s in PLAN["shares"]:
            yield ("real sets, made-up limits", pool, s, e), (lambda s=s, z=("rs", pool, s, e): W.real_sets(T, rng(*z), n, P, s)), logs
        yield ("real sets, real widths", pool, "", e), (lambda z=("rw", pool, e): W.moved(T, rng(*z), n, P)), logs
        yield ("made-up sets, real limits", pool, "", e), (lambda z=("rl", pool, e): W.real_limits(T, rng(*z), n, P)), logs
        yield ("every group, real limits", pool, "", e), (lambda z=("eg", pool, e): W.real_limits(T, rng(*z), n, P, D.groups)), logs
        yield ("real sets, real limits", pool, "", e), (lambda z=("rr", pool, e): W.both_apart(T, rng(*z), n, P, D.groups)), logs
    for e in range(PLAN["seeds"]):
        for s in PLAN["shares"]:
            yield ("made-up sets, made-up limits", "", s, e), (lambda s=s, z=("nn", s, e): W.neither(T, rng(*z), n, s)), None


def other_jobs():
    for name, sets in D.templates.items():
        for s in PLAN["shares"]:
            for e in range(PLAN["seeds"]):
                yield ("templates", name, s, e), (lambda s=s, sets=sets, z=("tp", name, s, e): W.templates(T, rng(*z), PLAN["made"], sets, s)), None
    for name, q in D.fixed.items():
        yield ("language model", name, "", 0), (lambda q=q: q), None


def old_jobs():
    for pool, logs in D.older.items():
        n = len(POOLS[pool][0])
        for k in PLAN["old"]:
            if k <= n:
                for r in range(PLAN["old draws"]):
                    yield ("old", pool, k, r), (lambda k=k, r=r, pool=pool: drawn(pool, k, r, "old")), logs
    for pool, (Q, run) in D.series.items():
        for r in np.unique(run).tolist():
            for k in PLAN["in a row"]:
                i = np.flatnonzero(run == r)[:k]
                if len(i) == k:
                    yield ("in a row", pool, k, r), (lambda Q=Q, i=i: W.pick(Q, i)), D.series_logs


def mix_jobs():
    """real queries beside the recipe that the plan names, and the rivals for a short log; the real queries are those of the curve"""
    r, s = PLAN["mix recipe"], tuple(PLAN["mix setting"])
    f = W.RECIPES[r][0]
    for pool, logs in D.fresh.items():
        for k in PLAN["mix k"]:
            for i in range(PLAN["mix draws"].get(pool, 0)):
                real = drawn(pool, k, i, "fresh")
                made = lambda e: f(T, rng("recipe", r, s, e), PLAN["made"], *s)
                yield ("mix", pool, k, i), (lambda real=real, e=i % PLAN["seeds"]: W.mix(real, made(e), PLAN["mix weight"])), logs
                if PLAN.get("second mix"):                           # another recipe with another weight, without a hypothesis
                    r2, s2, w2 = PLAN["second mix"]
                    yield ("second mix", pool, k, i), (lambda real=real, e=i % PLAN["seeds"], r2=r2, s2=tuple(s2), w2=w2: W.mix(real, W.RECIPES[r2][0](T, rng("recipe", r2, s2, e), PLAN["made"], *s2), w2)), logs
                if k <= PLAN["rivals up to"]:
                    for by in PLAN["widths"]:
                        yield (f"widened by {by}", pool, k, i), (lambda real=real, by=by: W.widened(T, real, by)), logs
                    yield ("moved shapes", pool, k, i), (lambda real=real, z=("mv", pool, k, i): W.moved(T, rng(*z), PLAN["made"], real)), logs


def build(jobs, ways="B", blocks=None, table=None, tag=""):
    """layouts of all jobs; way A: the cheapest general order for the workload, B: cuts at the ends of the queries, C: both"""
    table = table or T
    if PLAN.get("only"):                                             # a short run: only the named layouts
        jobs = [z for z in jobs if json.loads(json.dumps(z[0])) in PLAN["only"]]
    jobs = sorted(jobs, key=lambda z: zlib.crc32(repr(z[0]).encode()))
    if "A" in ways and not hasattr(build, "orders"):
        rules = T.orders()
        build.orders = dict(zip(rules, POOL.map(lambda r: T.order(r), rules.values())))
        build.layouts = dict(zip(rules, POOL.map(lambda o: T.cut(o), build.orders.values())))
        for n, x in build.layouts.items():
            keep(note(("order", n, "", 0), "none", x))
        say(len(rules), "general orders")

    def one(z):
        name, make, logs = z
        q = make()
        q, w = (q, None) if isinstance(q[0], np.ndarray) else q
        out, order = [], None
        if "A" in ways:
            c = {n: float(np.average(x.cost(q)[1], weights=w)) for n, x in build.layouts.items()}
            best = min(c, key=c.get)
            order = build.orders[best]
            row, got = note(name, "A", build.layouts[best], logs)
            row["order"] = best
            out.append((row, got))
        x = table.learn(q, w, blocks=blocks, order=order)
        for way, y in zip("BC", x if isinstance(x, tuple) else (x,)):
            out.append(note((name[0] + tag,) + tuple(name[1:]), way, y, logs))
        return out
    n = 0
    for s in range(0, len(jobs), 4 * CPU):
        for z in POOL.map(one, jobs[s:s + 4 * CPU]):
            for r in z:
                keep(r)
        n += len(jobs[s:s + 4 * CPU])
        if s // (4 * CPU) % 4 == 3 or n == len(jobs):
            save(False)
            say(f"{n} of {len(jobs)} layouts{tag}; trees per layout {np.mean([r.get('trees', 1) for r in ROWS if r['way'] == 'B']):.2f}; farthest from the wanted number of blocks {max(abs(r['blocks'] / (blocks or T.blocks) - 1) for r in ROWS[-20:]):.3f}")


def plain(blocks=None, table=None, tag=""):
    t = table or T
    keep(note(("default order" + tag, "", "", 0), "none", t.cut(blocks=blocks)))
    keep(note(("median tree" + tag, "", "", 0), "none", t.median_tree(blocks)))


ANSWERS = answer_sums()
say("ready:", T.n, "records,", T.blocks, "blocks |", {k: len(A.q[0]) for k, A in ASKED.items()}, "asked |", {k: len(P[0]) for k, P in POOLS.items()}, "in the pools")
if "sources" in PARTS:
    if FIRST:
        plain()
    jobs = list(recipe_jobs()) + list(other_jobs()) + list(old_jobs()) if FIRST else []
    for pool, logs in D.fresh.items():
        jobs += list(fresh_jobs(pool, logs)) + list(log_jobs(pool, logs))
    jobs = list({z[0]: z for z in jobs}.values())
    say(len(jobs), "workloads")
    build(jobs, PLAN.get("ways", "ABC"))
if "mixes" in PARTS:
    build(list(mix_jobs()))
if "scale" in PARTS:
    r, s = PLAN["mix recipe"], tuple(PLAN["mix setting"])
    main = {p: l for p, l in list(D.fresh.items())[:1]}
    few = [z for p, l in main.items() for z in fresh_jobs(p, l) if z[0][3] < PLAN["scale draws"]] + [z for z in recipe_jobs() if z[0][1] == r and z[0][2] == s]
    b = PLAN["scale blocks"] * T.blocks
    plain(b, tag=f", {PLAN['scale blocks']} times the blocks")
    build(few, blocks=b, tag=f", {PLAN['scale blocks']} times the blocks")
    small = T.sample(PLAN["scale records"], rng("sample"))
    T_, T = T, small                                                 # the recipes are made for the small table again
    plain(tag=", fewer records")
    build([z for p, l in main.items() for z in fresh_jobs(p, l) if z[0][3] < PLAN["scale draws"]] + [z for z in recipe_jobs() if z[0][1] == r and z[0][2] == s], table=small, tag=", fewer records")
    T = T_
if "likeness" in PARTS:
    """three scores of likeness for the sources that contain nothing from the log, against the asked queries of the first log"""
    A = next(iter(ASKED.values())).q
    count = lambda q: np.concatenate(list(POOL.map(lambda s: E.answers(T.lo, T.hi, W.pick(q, slice(s, s + 32))), range(0, len(q[0]), 32))))
    asked, table = count(A), []
    jobs = [z for z in list(recipe_jobs(seeds=1)) + list(other_jobs()) + list(log_jobs(next(iter(D.fresh)), None)) if z[0][3] == 0]
    jobs = [z for z in jobs if z[0][0] in ("recipe", "templates", "language model", "made-up sets, made-up limits")]
    made = [(n, make()) for n, make, _ in jobs]
    sizes = [count(q) for _, q in made]
    say("answers counted for", len(made), "sources")
    for (n, q), a, c in zip(made, sizes, POOL.map(lambda z: L.confusion(T, z[1], A), made)):
        table.append(dict(name=n, frequencies=L.frequencies(T, q, A, D.groups), answer_sizes=L.answer_sizes(a, asked), confusion=c, median_answers=float(np.median(a))))
    json.dump(dict(rows=table, median_answers_of_the_log=float(np.median(asked)), mean_answers_of_the_log=float(asked.mean()), answers_of_the_log=np.quantile(asked, [.1, .25, .5, .75, .9]).tolist()), open(os.path.join(OUT, "likeness.json"), "w"))
    say("likeness done")
if "example" in PARTS:
    """for the figures: one request with the blocks that it reads in three layouts, and the limits of logged and of made-up queries"""
    pool, r, s = next(iter(D.fresh)), PLAN["mix recipe"], tuple(PLAN["mix setting"])
    E1 = PLAN["example"]
    q = POOLS[E1["pool"]] if E1.get("pool") else W.pick(next(iter(ASKED.values())).q, slice(0, 1))
    trees = {"made-up queries": [T.learn(W.RECIPES[r][0](T, rng("recipe", r, s, e), PLAN["made"], *s)) for e in range(PLAN["seeds"])],
             "logged queries": list(POOL.map(lambda i: T.learn(drawn(pool, E1["k"], i, "fresh")), range(E1["draws"]))), "no query": [T.cut()]}
    out = {}
    for name, L_ in trees.items():
        c = [x.cost(q, hits=True) for x in L_]
        read = [int(z[1][0]) * T.blocks / T.n for z in c]
        i = int(np.argsort(read, kind="stable")[len(read) // 2])         # the layout with the median cost
        h = np.flatnonzero(c[i][3][0])
        out[name] = dict(read=[round(x, 2) for x in read], blocks=[int(z[0][0]) for z in c], shown=i, box_of_the_blocks=[[L_[i].lo[v].tolist(), L_[i].hi[v].tolist()] for v in h.tolist()])
    lim = {"logged": drawn(pool, min(1000, len(POOLS[pool][0])), 0, "limits"), "made up": W.RECIPES[r][0](T, rng("recipe", r, s, 0), PLAN["made"], *s)}
    names = [T.names[j] for j in T.main]
    json.dump(dict(names=T.names, request=[[None if not np.isfinite(v) else float(v) for v in z[0]] for z in q], layouts=out, main=names, limits={k: [[None if not np.isfinite(v) else round(float(v), 4) for v in np.r_[a[T.main], b[T.main]]] for a, b in zip(*z)] for k, z in lim.items()}, span={n: T.span(j) for n, j in zip(names, T.main)}), open(os.path.join(OUT, "example.json"), "w"))
    say("example:", {k: (v["shown"], v["read"]) for k, v in out.items()})
if "recipes" in PARTS:
    """each recipe as if it were the users: what are the other recipes worth to them"""
    T = T.sample(min(T.n, PLAN["scale records"]), rng("sample"))
    ASKED = {}
    for r, s in PLAN["users"]:
        f, s = W.RECIPES[r][0], tuple(s)
        q = f(T, rng("users", r, s), PLAN["users asked"], *s)
        ASKED[r] = data.asked(q, np.arange(len(q[0])) % 50, 50, {})
    ANSWERS = answer_sums()
    plain(tag=", users are recipes")
    jobs = []
    for r, s in PLAN["users"]:
        f, s = W.RECIPES[r][0], tuple(s)
        for k in PLAN["users fresh"]:
            for i in range(PLAN["users draws"]):
                jobs.append((("fresh", r, k, i), (lambda f=f, s=s, k=k, z=("users fresh", r, s, k, i): f(T, rng(*z), k, *s)), [r]))
    build(jobs + list(recipe_jobs(seeds=1)), tag=", users are recipes")
if "second" in PARTS:
    """chosen rows of an earlier run once more: cuts by an independent program, blocks and hits by plain numpy"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "second"))
    import second
    S = PLAN["second"]
    old, Z = json.load(open(os.path.join(S["run"], "rows.json"))), np.load(os.path.join(S["run"], "sums.npz"))
    jobs = {json.dumps(n): make for n, make, _ in list(recipe_jobs()) + list(other_jobs()) + list(old_jobs()) + list(mix_jobs()) + [z for p, l in D.fresh.items() for z in list(fresh_jobs(p, l)) + list(log_jobs(p, l))]}
    orders, lock = {}, __import__("threading").Lock()

    def by(j, e):
        with lock:
            if (j, e) not in orders:
                orders[j, e] = np.argsort(T.hi[j] if e else T.lo[j], kind="stable").astype(np.int32)
            return orders[j, e]

    def again(name):
        i = next(i for i, r in enumerate(old["rows"]) if r["name"] == name and r["way"] in ("B", "none"))
        if name[0] == "default order":
            order, start = np.arange(T.n), np.array([T.n * v // T.blocks for v in range(T.blocks + 1)])
        else:
            q = jobs[json.dumps(name)]()
            q, w = (q, np.ones(len(q[0]))) if isinstance(q[0], np.ndarray) else q
            order, start = second.greedy(T.lo, T.hi, q, np.rint(np.asarray(w) * TB.UNIT), round(old["rows"][i]["least"] * T.n / T.blocks), by)
        out = dict(name=name, blocks=[len(start) - 1, old["rows"][i]["blocks"]])
        for log, A in ASKED.items():
            hit = second.hits(T.lo, T.hi, order, start, A.q)
            for m, v in (("blocks", hit.sum(1)), ("read", hit @ np.diff(start) * T.blocks / T.n)):
                a, b = np.bincount(A.period, v, A.periods), Z[f"{log}|{m}"][i]
                if not np.isnan(b).any():
                    out[f"{log}, {m}"] = [float(a.sum() / len(v)), float(b.sum() / len(v)), float(np.abs(a - b).max())]
        say(out)
        return out
    with ThreadPoolExecutor(S.get("threads", 4)) as ex:
        table = list(ex.map(again, S["names"]))
    json.dump(table, open(os.path.join(OUT, "second.json"), "w"))
    say("second count of", len(table), "layouts; largest difference of a sum", max(v[2] for r in table for k, v in r.items() if k not in ("name", "blocks")))
save(True)
say("done:", len(ROWS), "rows; peak memory", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20, 1), "GB")
