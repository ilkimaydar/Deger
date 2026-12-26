"""The program for the added counts on the small made-up world: the nine recipes come out as before, the varying ones and the class of small answers are there, and the second count agrees."""
import json, os, tempfile
import numpy as np
import test_chain as C
import world as Z


def test_reader():
    server, mirror = Z.serve()
    tmp = tempfile.mkdtemp()
    env = dict(os.environ, WORTH_MIRROR=mirror, PYTHONPATH=C.HERE + os.pathsep + os.environ.get("PYTHONPATH", ""), RAW=os.path.join(tmp, "raw"), no_proxy="127.0.0.1", NO_PROXY="127.0.0.1", SECOND_ENGINE=os.path.join(tmp, "libsecond.so"))
    os.makedirs(env["RAW"])
    F = Z.Handler.files
    F["posts/a"], F["posts/b"], F["log/train.jsonl"] = Z.posts(9000, 3), Z.posts(9000, 4), Z.sql_queries(2500, 5)
    plan = dict(C.BASE, files=["https://posts/a", "https://posts/b"], log="https://log/train.jsonl", records=15000, blocks=100, pools=dict(logged=[[2016, 2018], False]), asked=dict(asked=[[2019, 2020], False, "logged"]), series=[], templates=dict(manual=[["posttypeid"]]))
    plan.update({"fresh pools": dict(logged=["asked"]), "older pools": {}, "series logs": None, "threads": 2, "ways": "AB"})
    json.dump(plan, open(tmp + "/a.json", "w"))
    C.run("study.py", "stack", "sources", tmp + "/a.json", tmp + "/a", env=env)
    names = [["recipe", "windows on records; 1 to 4 attributes", [0.01], 0], ["recipe", "fixed volume; groups at random", [1e-4], 1], ["fresh", "logged", 10, 0], ["default order", "", "", 0]]
    json.dump(dict(plan, second=dict(run=tmp + "/b", names=names), **{"small answer": 0.1}), open(tmp + "/b.json", "w"))
    C.run("study_reader.py", "stack", "sources+second", tmp + "/b.json", tmp + "/b", "logged", env=env)
    (A, X), (B, Y) = [(json.load(open(f"{tmp}/{d}/rows.json")), np.load(f"{tmp}/{d}/sums.npz")) for d in "ab"]
    key = lambda r: json.dumps([r["name"], r["way"]])
    at = {key(r): i for i, r in enumerate(B["rows"])}
    assert all(np.array_equal(X["asked|read"][i], Y["asked|read"][at[key(r)]]) for i, r in enumerate(A["rows"]))
    new = {r["name"][1].split("; ")[1] for r in B["rows"] if "; " in str(r["name"][1])}
    n, c = np.array(B["periods"]["asked"]), np.array(B["classes"]["asked"]["small answer"])
    assert new == {"1 to 4 attributes", "groups at random"} and 0 < c.sum() < n.sum() and "asked|read, small answer" in Y.files and B["complete"]
    T = json.load(open(tmp + "/b/second.json"))
    assert len(T) == 4 and all(r["blocks"][0] == r["blocks"][1] and r["asked, blocks"][2] == 0 for r in T)
    server.shutdown()
    return tmp


if __name__ == "__main__":
    print("PASS test_reader", test_reader(), flush=True)
