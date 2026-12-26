"""The reader of the timing run against a small web server that knows ranges and fails now and then."""
import http.client, http.server, threading
import numpy as np
import seconds as S

DATA, ASKED = bytes(range(256)) * 400, []                            # 102,400 bytes


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def do_GET(self):
        a, b = map(int, self.headers["Range"].split("=")[1].split("-"))
        ASKED.append((self.path, a, b))
        body = DATA[a:b + 1]
        self.send_response(503 if len(ASKED) == 5 else 206)          # one answer is an error and is asked for again
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def test_pieces():
    hit = np.zeros(40, bool)
    hit[[0, 1, 2, 5, 9, 10, 11, 30, 39]] = True
    got = S.pieces(hit, 100, 10)                                     # ten pieces to a file: a run that crosses the border of a file is two reads
    assert got == [(0, 0, 299), (0, 500, 599), (0, 900, 999), (1, 0, 199), (3, 0, 99), (3, 900, 999)]
    assert S.pieces(np.zeros(40, bool), 100, 10) == [] and sum(b - a + 1 for _, a, b in got) == 100 * hit.sum()


def test_reader():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    real, http.client.HTTPSConnection = http.client.HTTPSConnection, lambda host, timeout: http.client.HTTPConnection(host, timeout=timeout)
    try:
        R = S.Reader(f"127.0.0.1:{server.server_port}", 4)
        hit = np.random.default_rng(1).random(40) < 0.4
        P = S.pieces(hit, 1000, 10)
        for _ in range(3):
            sec, n = R.read(P, ["/a", "/b", "/c", "/d"])
            assert n == 1000 * hit.sum() and 0 < sec < 20
        assert R.errors == 1 and len(ASKED) == 3 * len(P) + 1 and {x[0] for x in ASKED} <= {"/a", "/b", "/c", "/d"}
    finally:
        http.client.HTTPSConnection = real
        server.shutdown()


if __name__ == "__main__":
    for f in (test_pieces, test_reader):
        f()
        print("PASS", f.__name__, flush=True)
