"""The whole chain on a small made-up world: requests are drawn by number, reduced to boxes, layouts are learned, costs counted and worths read off."""
import json, lzma, os, subprocess, sys, tempfile
import numpy as np
from worth import gbif
import world as Z

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = dict(seed=11, seeds=2, made=60, fresh=dict(others=[[1, 6], [3, 6], [10, 6], [30, 4], [100, 4]]), shares=[1e-3, 1e-2], old=[30], widths=[0.01, 0.1])
BASE.update({"log seeds": 2, "old draws": 3, "in a row": [20], "mix recipe": "windows on records", "mix setting": [0.03], "mix k": [3, 10], "mix draws": dict(logged=3), "largest share": 0.5, "mix weight": 20, "second mix": ["random pairs", ["records"], 10], "rivals up to": 10, "scale draws": 2, "scale blocks": 4, "scale records": 8000, "users": [["windows anywhere", [0.1]], ["windows on records", [0.03]]], "users asked": 300, "users fresh": [1, 10, 60], "users draws": 3, "example": dict(k=30, draws=3)})


def run(*a, env):
    r = subprocess.run([sys.executable, "-B", *a], cwd=HERE, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2500:] + r.stderr[-2500:]
    return r.stdout


def test_chain():
    server, mirror = Z.serve()
    tmp = tempfile.mkdtemp()
    env = dict(os.environ, WORTH_MIRROR=mirror, PYTHONPATH=HERE + os.pathsep + os.environ.get("PYTHONPATH", ""), RAW=os.path.join(tmp, "raw"), no_proxy="127.0.0.1", NO_PROXY="127.0.0.1")
    os.makedirs(env["RAW"])
    F = Z.Handler.files
    F["records/one"], F["records/two"], F["names/simple.txt.gz"] = Z.records(9000, 1), Z.records(9000, 2), Z.older_taxonomy()
    F["posts/a"], F["posts/b"], F["log/train.jsonl"] = Z.posts(9000, 3), Z.posts(9000, 4), Z.sql_queries(2500, 5)
    dates = {d: [[s, next(n for n in range(1, top + 1) if Z.created(n, s).isoformat()[:10] >= d), d] for s, top, _ in Z.STARTS if Z.created(1, s).isoformat()[:10] <= d <= Z.created(top, s).isoformat()[:10]] for d in ("2024-06-01", "2025-06-01", "2026-06-01")}
    starts = [[s, n, Z.created(n, s).isoformat()[:19]] for s, n, _ in Z.STARTS]
    files = ["https://records/one", "https://records/two"]
    plan = dict(seed=5, rate=2000, starts=starts, borders=dates, files=files, older_taxonomy="https://names/simple.txt.gz", species_question="usageKey={key}", windows=[["old", "2024-06-01", "2025-06-01", 900], ["new", "2025-06-01", "2026-06-01", 1200]], series=[["row", "2024-06-01", "2025-06-01", 2, 40]])
    json.dump(plan, open(tmp + "/plan1.json", "w"))
    run("requests_gbif.py", tmp + "/plan1.json", tmp + "/requests/requests.json.xz", env=env)
    text = lzma.open(tmp + "/requests/requests.json.xz", "rt").read()
    J, info = gbif.load_requests(tmp + "/requests/requests.json.xz"), json.load(open(tmp + "/requests/result.json"))
    assert "Some Person" not in text and "nobody" not in text and info["read"] == 2180 and len(J) > 1800, info
    for r in J[::40]:                                                # every box holds what the filter names
        n, s = r[1].split("-")
        q = Z.request(int(n), s)["request"]["predicate"]["predicates"]
        want = [t for t in Z.TAXA if any(p["key"] == "TAXON_KEY" and (Z.KEY[t] in str(p) or Z.OLD[t] in str(p)) for p in q if "key" in p)]
        a = r[5].get("taxon")
        assert bool(want) == (a is not None) and all(tuple(a[0]) <= t <= tuple(a[1]) + ("~",) for t in want) and (len(want) != 1 or tuple(a[0]) == want[0]), (r, want)
        assert r[3] == Z.created(int(n), s).isoformat()[:16] and ("lon" in r[5]) == any(p["type"] == "within" for p in q)
    study = dict(BASE, files=files, requests=[tmp + "/requests/requests.json.xz"], records=16000, blocks=120, pools=dict(logged=["old"]), asked=dict(asked=["new", "2025-06-01", 53, "logged"]), series=["row"], templates=dict(manual=[["taxon"], ["lon", "lat"]]))
    study.update({"fresh pools": dict(logged=["asked"]), "older pools": dict(logged=["asked"]), "series logs": ["asked"]})
    json.dump(dict(queries=dict(gbif=[dict(taxon=Z.TAXA[7][6]), dict(taxon="nobody"), dict(lon=[0, 10], date=["2001-01-01", None]), dict(lat=[5, 1]), {}], stack=[dict(score=[5, None]), dict(creationdate=["2010-01-01", "2010-12-31"], posttypeid=[1, 1])])), open(tmp + "/written.json", "w"))
    study["written"] = BASE["written"] = tmp + "/written.json"
    json.dump(dict(study, threads=1), open(tmp + "/plan2.json", "w"))
    json.dump(dict(study, threads=3), open(tmp + "/plan3.json", "w"))
    run("study.py", "gbif", "sources+mixes+scale+likeness+example", tmp + "/plan2.json", tmp + "/g1", env=env)
    run("study.py", "gbif", "recipes", tmp + "/plan3.json", tmp + "/u1", env=env)
    run("study.py", "gbif", "sources+mixes+scale", tmp + "/plan3.json", tmp + "/g2", env=env)
    A, B = np.load(tmp + "/g1/sums.npz"), np.load(tmp + "/g2/sums.npz")
    assert sorted(A) == sorted(B) and all(np.array_equal(A[k], B[k], equal_nan=True) for k in A)                                       # the number of threads changes nothing
    R = json.load(open(tmp + "/g1/rows.json"))
    names = [r["name"] for r in R["rows"] if r["way"] == "B" and r["name"][0] in ("fresh", "mix", "recipe", "real sets, real limits")][::9] + [["default order", "", "", 0]]
    json.dump(dict(study, threads=2, second=dict(run=tmp + "/g1", names=names)), open(tmp + "/plan5.json", "w"))
    run("study.py", "gbif", "second", tmp + "/plan5.json", tmp + "/g3", env=dict(env, SECOND_ENGINE=os.path.join(tmp, "libsecond.so")))
    second = json.load(open(tmp + "/g3/second.json"))
    assert len(second) == len(names) > 5 and all(r["blocks"][0] == r["blocks"][1] and r["asked, blocks"][2] == 0 and r["asked, read"][2] < 1e-3 * r["asked, read"][0] for r in second)
    assert R["facts"][-1]["written"] == dict(used=2, left_out={"no such taxon": 1, "not a range": 1, "no limit": 1})
    n, S = np.array(R["periods"]["asked"]), A["asked|read"]
    floor = np.array(R["answers"]["asked"]["all"])                   # no layout reads less than the answers
    assert floor.sum() > 0 and (np.where(np.isnan(S), np.inf, S) >= floor * (1 - 1e-6)).all() and R["answers"]["asked"]["median"] > 0
    cost = lambda f: float(np.mean([S[i].sum() / n.sum() for i, r in enumerate(R["rows"]) if f(r)]))
    fresh = [cost(lambda r: r["name"][:1] == ["fresh"] and r["name"][2] == k and r["way"] == "B") for k in (1, 10, 100)]
    default = cost(lambda r: r["name"][0] == "default order")
    assert R["complete"] and len(R["rows"]) == len(S) and fresh[2] < fresh[1] < 1.02 * fresh[0] and fresh[2] < 0.9 * default, (fresh, default)
    assert all(abs(r["blocks"] / 120 - 1) <= 0.05 for r in R["rows"] if "times" not in r["name"][0])
    plan = dict(BASE, files=["https://posts/a", "https://posts/b"], log="https://log/train.jsonl", records=15000, blocks=100, pools=dict(logged=[[2016, 2018], False], old=[[2010, 2013], False], all=[[2016, 2018], True]), asked=dict(asked=[[2019, 2020], False, "logged"], both=[[2019, 2020], True, "all"]))
    plan.update({"fresh pools": dict(logged=["asked"], all=["both"]), "older pools": dict(old=["asked"]), "series logs": None, "threads": 2})
    json.dump(plan, open(tmp + "/plan4.json", "w"))
    run("study.py", "stack", "sources+mixes", tmp + "/plan4.json", tmp + "/s1", env=env)
    R, S = json.load(open(tmp + "/s1/rows.json")), np.load(tmp + "/s1/sums.npz")
    assert R["complete"] and set(R["periods"]) == {"asked", "both"} and sum(R["periods"]["both"]) > sum(R["periods"]["asked"]) and S["both|read"].shape == (len(R["rows"]), 24)
    for i, pool in enumerate(("logged", "all")):                     # the same work in two parts gives the same rows
        run("study.py", "stack", "sources+mixes", tmp + "/plan4.json", f"{tmp}/p{i}", pool, env=env)
    P = [(json.load(open(f"{tmp}/p{i}/rows.json"))["rows"], np.load(f"{tmp}/p{i}/sums.npz")) for i in (0, 1)]
    both = {json.dumps([r["name"], r["way"]]): [z[k][i] for k in sorted(S)] for q, z in P for i, r in enumerate(q)}
    assert all(np.array_equal(both.pop(json.dumps([r["name"], r["way"]])), [S[k][i] for k in sorted(S)], equal_nan=True) for i, r in enumerate(R["rows"])) and not both
    design = {"samples": 200, "H1 limit": 50, "H3 pool": "logged", "H3 k": 30, "H3 limit": 1.05, "H4 few": 10, "mix recipe": "windows on records", "mix setting": [0.03], "second mix": ["random pairs", ["records"], 10], "main log": dict(gbif="asked", stack="asked"), "logs": dict(gbif=dict(asked="logged"), stack=dict(asked="logged", both="all"))}
    json.dump(design, open(tmp + "/design.json", "w"))
    run("evaluate.py", tmp + "/design.json", tmp + "/e", f"gbif={tmp}/g1", f"stack={tmp}/p1,{tmp}/p0", f"recipes={tmp}/u1", env=env)
    E = json.load(open(tmp + "/e/results.json"))
    L, H = E["prices"]["gbif, asked"]["ways"]["B"], E["tests"]["gbif, asked"]
    assert np.isclose(L["raw"][0], fresh[0], rtol=1e-3) and L["sources"]["default order"]["worth"][0] == 0.5 and L["sources"]["real sets, real limits"]["worth"][0] > L["sources"]["best recipe"]["worth"][0]
    assert all(x["worth"][1] <= x["worth"][0] + 1e-6 or x["worth"][0] == 0.5 for x in L["sources"].values()) and set(H) >= {"H1", "H2", "H4b"} and "H4a" in E["tests"] and len(E["tests"]["Holm"]) >= 9 and H["H1"]["final"] in (H["H1"]["outcome"], "open") and H["H1"]["p_holm"] >= H["H1"]["p"]
    X = json.load(open(tmp + "/g1/example.json"))
    assert set(E["prices"]["gbif, asked"]["second mix"]["cases"]) == {"3", "10"} and set(X["layouts"]) == {"made-up queries", "logged queries", "no query"} and all(len(x["box_of_the_blocks"]) == x["blocks"][x["shown"]] for x in X["layouts"].values())
    U, K = E["prices"]["recipes as users"], E["prices"]["gbif, likeness"]
    assert set(U) == {"windows anywhere", "windows on records"} and K["sources"] >= 35 and all(-1 <= v <= 1 for v in K["spearman"].values()) and "read" in E["prices"]["gbif, fewer records"] and "gbif, 4 times the blocks" in E["prices"]
    server.shutdown()
    return tmp


if __name__ == "__main__":
    print("PASS test_chain", test_chain(), flush=True)
