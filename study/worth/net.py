"""Downloads from public addresses: at most `rate` requests a second over all threads, slower when the host asks for it, with size and SHA-256 of what was read."""
import hashlib, io, json, os, threading, time, urllib.error, urllib.request

AGENT = {"User-Agent": "query-log-study/1.0 (one-time, rate-limited)"}
MIRROR = os.environ.get("WORTH_MIRROR")                              # a server that answers in place of the public hosts (tests)


def _where(url):
    return MIRROR + "/" + url.split("://", 1)[1] if MIRROR else url


class Host:
    def __init__(self, rate=8.0):
        self.gap, self.next, self.lock, self.calls, self.slowed = 1 / rate, 0.0, threading.Lock(), 0, 0

    def _turn(self):
        with self.lock:
            t = max(time.time(), self.next)
            self.next, self.calls = t + self.gap, self.calls + 1
        time.sleep(max(0, t - time.time()))

    def get(self, url, part=None, tries=6, timeout=120):
        """(status, bytes); status 404 and the like come back at once, the rest is tried again with growing pauses"""
        err = None
        for k in range(tries):
            self._turn()
            try:
                h = dict(AGENT, **({"Range": f"bytes={part[0]}-{part[1] - 1}"} if part else {}))
                with urllib.request.urlopen(urllib.request.Request(_where(url), headers=h), timeout=timeout) as r:
                    return r.status, r.read()
            except urllib.error.HTTPError as e:
                err = e.code
                if e.code in (400, 401, 403, 404, 410):
                    return e.code, b""
                if e.code == 429:                                    # too many requests: everybody waits, and the pace is halved
                    with self.lock:
                        self.slowed += 1
                        self.gap, self.next = min(self.gap * 2, 5.0), time.time() + 20 * (k + 1)
                    continue
            except Exception as e:
                err = type(e).__name__
            time.sleep(3 * (k + 1))
        return err, b""

    def head(self, url):
        """headers of the answer"""
        self._turn()
        with urllib.request.urlopen(urllib.request.Request(_where(url), headers=AGENT, method="HEAD"), timeout=120) as r:
            return dict(r.headers)

    def json(self, url, **kw):
        s, b = self.get(url, **kw)
        return s, (json.loads(b) if s == 200 else None)


class RemoteFile(io.RawIOBase):
    """a file on a web server of which only the asked pieces are read; notes the SHA-256 of all pieces in the order in which they were read"""

    def __init__(self, host, url, size):
        self.host, self.url, self.size, self.at, self.read_bytes, self.sha = host, url, size, 0, 0, hashlib.sha256()

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.at

    def seek(self, o, whence=0):
        self.at = o if whence == 0 else self.at + o if whence == 1 else self.size + o
        return self.at

    def read(self, n=-1):
        n = self.size - self.at if n is None or n < 0 else min(n, self.size - self.at)
        if n <= 0:
            return b""
        s, b = self.host.get(self.url, part=(self.at, self.at + n))
        if len(b) != n:
            raise IOError(f"{self.url}: {s}, {len(b)} of {n} bytes")
        self.at += n
        self.read_bytes += n
        self.sha.update(b)
        return b
