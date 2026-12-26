"""Puts the two studies together: table, asked queries with their periods and classes, pools of logged queries."""
import collections, datetime as dt, hashlib, json, os
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import numpy as np
from . import gbif, net, stack, table as TB, workloads as W


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def fetch(host, url, path, facts):
    if not os.path.exists(path):
        s, b = host.get(url, timeout=900)
        if s != 200 or not b:
            raise IOError(f"{url}: {s}")
        open(path, "wb").write(b)
    facts.append(dict(file=url, bytes=os.path.getsize(path), sha256=sha(path)))
    return path


def asked(q, period, periods, classes):
    return SimpleNamespace(q=q, period=np.asarray(period), periods=periods, classes=classes)


def same_box(A, B):
    """queries of A whose box also stands in B"""
    S = {a.tobytes() + b.tobytes() for a, b in zip(*B)}
    return np.array([a.tobytes() + b.tobytes() in S for a, b in zip(*A)], bool)


def written(T, path, name, day, taxon=None):
    """queries of a language model (file of ask_model.py) as a workload; day: date text -> (first, last) number of the attribute; taxon: name -> (low, high). Returns the workload and what was left out"""
    out, why = [], collections.Counter()
    for box in json.load(open(path))["queries"][name]:
        row = {}
        try:
            for c, v in box.items():
                if c == "taxon":
                    row[c] = taxon(v)
                elif any(isinstance(x, str) for x in v):
                    row[c] = (None if v[0] is None else day(v[0])[0], None if v[1] is None else day(v[1])[1])
                else:
                    row[c] = tuple(v)
                a, b = row[c]
                if a is None and b is None:
                    del row[c]
                elif a is not None and b is not None and a > b:
                    raise ValueError("low above high")
        except (KeyError, ValueError, TypeError) as e:
            why["no such taxon" if isinstance(e, KeyError) else "not a range"] += 1
            continue
        if row:
            out.append(row)
        else:
            why["no limit"] += 1
    p, q = W.empty(T, len(out))
    for i, row in enumerate(out):
        for c, (a, b) in row.items():
            j = T.col(c)
            p[i, j], q[i, j] = W.down(max(float(T.least[j]), -np.inf if a is None else float(a))), np.inf if b is None else W.up(float(b))
    return (p, q), dict(used=len(out), left_out=dict(why))


# ------------------------------------------------------------------------------------------------ GBIF
def load_gbif(plan, threads, say):
    facts, raw = [], os.environ.get("RAW", "raw")
    os.makedirs(raw, exist_ok=True)
    host = net.Host(50)
    with ThreadPoolExecutor(4) as ex:
        files = list(ex.map(lambda u: fetch(host, u, os.path.join(raw, "t_" + u.rsplit("/", 1)[1] + ".parquet"), facts), plan["files"]))
    R = gbif.read_records(files)
    rows = []
    for f in plan["requests"]:
        facts.append(dict(file=os.path.basename(f), sha256=sha(f)))
        rows += gbif.load_requests(f)
    more = {x for r in rows for x in r[5].get("taxon", ())}
    tree = gbif.Tree(R["paths"] + sorted(more))
    say("records", R["n"], "| taxa in the records", len(R["paths"]), "| in the requests only", len(more - set(R["paths"])), "| nodes of the tree", len(tree.nodes))
    number = np.array([tree.number[p] if p else gbif.MISSING[5] for p in R["paths"]], np.float32)
    lo, hi = (np.concatenate([R[k], number[R["code"]][None]]) for k in ("lo", "hi"))
    digest = hashlib.sha256(lo.tobytes() + hi.tobytes()).hexdigest()
    n = min(plan["records"], R["n"])
    if n < R["n"]:
        s = np.sort(np.random.default_rng(plan["seed"]).permutation(R["n"])[:n])
        lo, hi = lo[:, s], hi[:, s]
    paths = R["paths"]
    del R
    T = TB.Table(gbif.ATTRIBUTES, lo, hi, gbif.LEAST, gbif.UNITS, gbif.EXTRA, plan["blocks"], threads)
    del lo, hi
    by = collections.defaultdict(list)
    for r in rows:
        by[r[0]].append(r)
    Q = {k: gbif.to_arrays([r[5] for r in v], tree) for k, v in by.items()}
    pools = {pool: W.join(*[Q[w] for w in windows if w in Q]) for pool, windows in plan["pools"].items()}
    A = {}
    for log, (window, begin, weeks, pool) in plan["asked"].items():
        v, q = by[window], Q[window]
        week = [(dt.date.fromisoformat(r[3][:10]) - dt.date.fromisoformat(begin)).days // 7 for r in v]
        lim = W.limited(T, q)
        taxon, rest = lim[:, 5], lim[:, :5].any(1)
        new = {"box not logged": ~same_box(q, pools[pool])}
        A[log] = asked(q, np.minimum(week, weeks - 1), weeks, new if A else {**new, "taxon only": taxon & ~rest, "taxon and more": taxon & rest, "no taxon": ~taxon, "box says all": np.array([r[6][0] == 0 and r[6][1] <= 1 and r[6][2] == 0 for r in v])})          # more classes for the first log only
    series = {k: (Q[k], np.array([r[2] for r in by[k]])) for k in plan["series"] if k in Q}
    facts.append(dict(table_sha256=digest, records=T.n, nodes=len(tree.nodes), missing={c: round(float((T.lo[j] < T.least[j]).mean()), 4) for j, c in enumerate(T.names)}))
    fixed = {}
    if plan.get("written"):
        def place(x):
            p = next((p for p in (tree.by_name(d, x.strip()) for d in range(7, 0, -1)) if p), None)
            if p is None:
                raise KeyError(x)
            return tree.interval(p, p)

        def day(x):
            y = [float(z) for z in x.split("-")[:3]] + [np.nan, np.nan]
            a, b = gbif.days(*[np.array([z]) for z in y[:3]])
            return float(a[0]), float(b[0])
        fixed["an open model"], note = written(T, plan["written"], "gbif", day, place)
        facts.append(dict(written=note))
    return SimpleNamespace(table=T, asked=A, pools=pools, fresh=plan["fresh pools"], older=plan["older pools"], series=series, series_logs=plan["series logs"], groups=[[T.col(c) for c in g] for g in gbif.GROUPS],
                           templates=plan.get("templates", {}), fixed=fixed, facts=facts)


# ------------------------------------------------------------------------------------------------ Stack Exchange
def read_queries(path):
    """[(date, box, waits for a value)] of all queries that limit an attribute of a post"""
    import logging
    logging.getLogger("sqlglot").setLevel(logging.CRITICAL)
    out = []
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        when = dt.datetime.fromisoformat(r["CreationDate"])
        kind, box = stack.read(r["QueryBody"], when)
        if box is not None:
            out.append((when, box, kind != "box"))
    return sorted(out, key=lambda z: (z[0], json.dumps(z[1])))


def load_stack(plan, threads, say):
    facts, host, raw = [], net.Host(30), os.environ.get("RAW", "raw")
    os.makedirs(raw, exist_ok=True)
    log = fetch(host, plan["log"], os.path.join(raw, "sede_train.jsonl"), facts)
    if plan.get("log sha256") and facts[-1]["sha256"] != plan["log sha256"]:
        raise ValueError("the collection of queries has changed")
    rows = read_queries(log)
    say(len(rows), "queries limit an attribute of a post")
    opened = []

    def opener(url):
        size = int(host.head(url)["Content-Length"])

        def f():
            opened.append(net.RemoteFile(host, url, size))
            return opened[-1]
        return f
    X, total = stack.draw_posts([opener(u) for u in plan["files"]], plan["records"], plan["seed"])
    for u in plan["files"]:
        z = [f for f in opened if f.url == u]
        facts.append(dict(file=u, bytes=z[0].size, read=sum(f.read_bytes for f in z), sha256_of_what_was_read=z[-1].sha.hexdigest()))
    if plan.get("stretch"):                                          # rehearsal only: later posts, their dates moved onto the years of the queries
        a, b, c, d = [(dt.datetime.fromisoformat(x) - stack.DAY0).days for x in plan["stretch"]]
        for name in stack.DATES:
            j = stack.NAMES.index(name)
            ok = X[j] >= 0
            X[j, ok] = np.float32(c + (X[j, ok].astype(np.float64) - a) * (d - c) / (b - a))
    say(X.shape[1], "of", total, "posts")
    facts.append(dict(table_sha256=hashlib.sha256(X.tobytes()).hexdigest(), records=X.shape[1], posts=total))
    T = TB.Table(stack.NAMES, X, X, [stack.LEAST[c] for c in stack.NAMES], stack.UNITS, stack.EXTRA, plan["blocks"], threads)
    del X
    facts[-1]["missing"] = {c: round(float((T.lo[j] < T.least[j]).mean()), 4) for j, c in enumerate(T.names)}

    def part(years, with_values, tag):
        v = [r for r in rows if years[0] <= r[0].year <= years[1] and (with_values or not r[2])]
        return v, stack.to_arrays([r[1] for r in v], T, np.random.default_rng([plan["seed"], len(tag)]))
    A, pools = {}, {}
    for pool, (years, w) in plan["pools"].items():
        pools[pool] = part(years, w, pool)[1]
    for name, (years, w, pool) in plan["asked"].items():
        v, q = part(years, w, name)
        lim = W.limited(T, q)
        month = [(r[0].year - years[0]) * 12 + r[0].month - 1 for r in v]
        A[name] = asked(q, month, 12 * (years[1] - years[0] + 1), {"box not logged": ~same_box(q, pools[pool]), "one attribute": lim.sum(1) == 1, "two or more": lim.sum(1) > 1, "more than the kind of post": lim[:, 1:].any(1)})
    fixed = {}
    if plan.get("written"):
        def day(x):
            v = stack._day(x)
            if v is None:
                raise ValueError(x)
            return v, v + (1 if len(x.strip()) <= 10 else 0)
        fixed["an open model"], note = written(T, plan["written"], "stack", day)
        facts.append(dict(written=note))
    return SimpleNamespace(table=T, asked=A, pools=pools, fresh=plan["fresh pools"], older=plan["older pools"], series={}, series_logs=None, groups=[[j] for j in range(T.d)], templates=plan.get("templates", {}),
                           fixed=fixed, facts=facts)


def load(log, plan, threads, say):
    return dict(gbif=load_gbif, stack=load_stack)[log](plan, threads, say)
