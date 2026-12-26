"""The third log on a made-up sky: a small server answers the questions to the log and to the table; slices are drawn, statements reduced, the table is put together, layouts are learned and priced."""
import csv, datetime as dt, http.server, io, json, os, re, tempfile, threading, urllib.parse
import numpy as np
import test_chain as C
from worth import sky_data as K

G = np.random.default_rng(1)
N = 30000
SKY = np.stack([G.random(N) * 360, np.degrees(np.arcsin(G.random(N) * 1.4 - 0.4)), G.integers(94, 900, N), G.integers(11, 300, N), G.integers(1, 7, N), G.choice([3, 6], N), G.integers(0, 2, N), *(np.round(G.normal(21 - i, 1.5, N), 3) for i in range(5)), G.random(N) * 0.2], 1)
SKY[G.random(N) < 0.01, 7] = -9999
HTM = np.sort(G.integers(K.LOW, K.HIGH, N))
ASKED = []


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, text):
        b = text.encode()
        self.send_response(200), self.send_header("Content-Length", str(len(b))), self.end_headers(), self.wfile.write(b)

    def do_GET(self):
        sql = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)["cmd"][0]
        a, b, lo, hi = map(int, re.search(r"between (\d+) and (\d+) and .* between (\d+) and (\d+)$", sql).groups())
        on = (HTM >= a) & (HTM <= b) & ((HTM * 37 & 0xFFFF) >= lo) & ((HTM * 37 & 0xFFFF) <= hi)
        self.send("#Table1\n" + ",".join(K.ASKED) + "\n" + "".join(",".join(f"{x:.6g}" for x in r) + "\n" for r in SKY[on]))

    def do_POST(self):
        sql = urllib.parse.parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())["cmd"][0]
        ASKED.append(sql)
        y, m, d, h, mi, s = map(int, re.search(r"yy=(\d+) and mm=(\d+) and dd=(\d+) and hh=(\d+) and mi=(\d+) and ss between (\d+)", sql).groups())
        g, f = np.random.default_rng([y, m, d, h, mi, s]), io.StringIO()
        w = csv.writer(f)
        w.writerow(["theTime", "access", "error", "statement"])
        for _ in range(int(g.integers(0, 9))):
            r = SKY[g.integers(0, N)]
            kind = g.random()
            q = "SELECT TOP 10 p.objid FROM fGetNearbyObjEq(258.25,64.05,3) n, PhotoPrimary p WHERE n.objID=p.objID" if kind < 0.3 else f"select p.ra from PhotoObjAll as p where p.ra between {r[0] - 1:.4f} and {r[0] + 1:.4f} and (p.dec between {r[1] - 1:.4f} and {r[1] + 1:.4f})" if kind < 0.8 else f"select run from PhotoObj where run = {int(r[2])} and field = {int(r[3])}" if kind < 0.9 else "select * from SpecObj"
            w.writerow([f"{m}/{d}/{y} {h}:{mi}:{s}", "SkyserverWS.SearchTools.SqlSearch", int(g.random() < 0.05), q])
        self.send(f.getvalue())


def test_sky_chain():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    tmp = tempfile.mkdtemp()
    env = dict(os.environ, WORTH_MIRROR=f"http://127.0.0.1:{server.server_port}", PYTHONPATH=C.HERE + os.pathsep + os.environ.get("PYTHONPATH", ""), RAW=os.path.join(tmp, "raw"), no_proxy="127.0.0.1", NO_PROXY="127.0.0.1", SECOND_ENGINE=os.path.join(tmp, "libsecond.so"))
    json.dump(dict(seed=3, pause=0, windows=[["logged", "2024-12-01", "2025-12-01", 150], ["asked", "2025-12-01", "2026-12-01", 150]]), open(tmp + "/q.json", "w"))
    C.run("requests_sky.py", tmp + "/q.json", tmp + "/q/queries.json.xz", env=env)
    rows, info = K.load_queries(tmp + "/q/queries.json.xz"), json.load(open(tmp + "/q/result.json"))
    assert len(rows) == info["boxes"] > 500 and info["outcome"]["asked"]["slices"] == 150 and not any(re.search(r"(?i)clientip|requestor|server", s) for s in ASKED)
    example = {"dec": [64.0, 64.1], "ra": next(r[3]["ra"] for r in rows if r[3].get("dec") == [64.0, 64.1])}
    plan = dict(C.BASE, seed=9, seeds=2, slices=5, keep=[0, 40000], records=15000, blocks=100, threads=2, made=60, ways="AB", queries=[tmp + "/q/queries.json.xz"], examples=[example], often=0.05, shares=[1e-3, 1e-2], old=[], templates=dict(samples=[["ra", "dec"], ["ra", "dec", "g-r"], ["r", "type"]]),
                pools=dict(logged=["logged", False], **{"all logged": ["logged", True]}), asked=dict(asked=["asked", "2025-12-01", 52, False, "logged"], **{"all asked": ["asked", "2025-12-01", 52, True, "all logged"]}))
    plan.update({"table rate": 1000, "log seeds": 1, "fresh": dict(others=[[1, 4], [10, 4], [100, 4]]), "largest share": 0.55, "fresh pools": dict(logged=["asked"], **{"all logged": ["all asked"]}), "in a row": [], "old draws": 0})
    plan["second"] = dict(run=tmp + "/s", threads=2, names=[["default order", "", "", 0], ["recipe", "windows on records", [0.01], 0], ["recipe", "fixed volume; 1 to 4 attributes", [1e-4], 1], ["fresh", "logged", 10, 0], ["templates", "samples", 1e-3, 0]])
    json.dump(plan, open(tmp + "/p.json", "w"))
    C.run("study_sky.py", "sky", "sources+second", tmp + "/p.json", tmp + "/s", env=env)
    R = json.load(open(tmp + "/s/rows.json"))
    n, m = sum(R["periods"]["asked"]), sum(R["periods"]["all asked"])
    assert R["records"] == 15000 and 0 < n < m and sum(R["classes"]["asked"]["place only"]) > 0.6 * n and all(abs(r["blocks"] / 100 - 1) < 0.08 for r in R["rows"])
    assert all(r["blocks"][0] == r["blocks"][1] and r["asked, blocks"][2] == 0 for r in json.load(open(tmp + "/s/second.json")))
    json.dump({"lines": {"asked": "logged", "all asked": "all logged"}, "main line": "asked", "H1 limit": 50}, open(tmp + "/d.json", "w"))
    text = C.run("evaluate_sky.py", tmp + "/d.json", tmp + "/e", tmp + "/s", env=env)
    E = json.load(open(tmp + "/e/sky.json"))
    assert E["outcome"] in ("held", "refuted", "open") and E["queries"] == n and "k-d tree" in text
    assert [k for k in R["facts"][-1]["left_out"]] == [K.key(example)] and all(v > 50 for v in R["facts"][-1]["left_out"][K.key(example)].values()), R["facts"][-1]
    assert "different: 0" in C.run("recount_sky.py", tmp + "/d.json", tmp + "/e/sky.csv", tmp + "/s", env=env) and text.count("logged queries, as measured") >= 6
    server.shutdown()
    return tmp


def test_machines():
    box, rows = {"ra": [1.0, 2.00000049], "dec": [None, 3.0]}, []
    for i in range(100):
        rows += [["logged", "", "", {"ra": [float(i), i + 1.0]}, 0], ["asked", "", "", {"dec": [None, 3.0], "ra": [1, 2.0]} if i < 6 else {"ra": [i / 7, i / 6]}, 0]]
    rows += [["logged", "", "", {"ra": [500.0, 501.0]}, 0]] * 5                       # 5 of 105 boxes: not more than five percent
    out = K.machines(rows, [], 0.05)
    assert out == {K.key(box): {"asked": 6, "logged": 0}}, out
    assert set(K.machines(rows, [{"ra": [7.0, 8.0]}], 0.05)) == {K.key(box), K.key({"ra": [7, 8]})}


if __name__ == "__main__":
    test_machines()
    print("PASS test_machines", flush=True)
    print("PASS test_sky_chain", test_sky_chain(), flush=True)
