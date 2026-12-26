#!/usr/bin/env python3
"""Fills the folder RAW with the parts of the table of the third log that are still missing, before the hashed study begins (added after the seal; loading only, nothing is learned or counted).
The questions, their number and the form of the files are those of the hashed worth/sky_data.py, which then finds every part there. Only the pace is slower: the server of the survey leaves questions
unanswered for minutes when they come at one a second. One question at a time, first every ten seconds; after an unanswered one a pause of three minutes and a slower pace, at most one a minute.
usage: RAW=folder load_sky_gently.py plans_sky/study.json [first gap in seconds] [pause after a failure in seconds]"""
import io, json, os, sys, time, urllib.parse
import numpy as np
from worth import net, sky_data as D

plan, raw, T0 = json.load(open(sys.argv[1])), os.environ["RAW"], time.time()
gap, pause = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0, float(sys.argv[3]) if len(sys.argv) > 3 else 180.0
least, host, good, failed = gap * 0.6, net.Host(1000.0), 0, 0
path = lambda s: os.path.join(raw, f"sky_{plan['keep'][0]}_{s:04d}.npy")      # as in fetch_table
missing = [s for s in range(plan["slices"]) if not os.path.exists(path(s))]
print(f"{len(missing)} of {plan['slices']} parts are missing", flush=True)
for n, s in enumerate(missing):
    url = D.SERVER + urllib.parse.urlencode({"cmd": D.slice_sql(s, plan["slices"], plan["keep"]), "format": "csv"})
    while True:
        time.sleep(gap)
        code, b = host.get(url, tries=1, timeout=300)
        if code == 200 and b.startswith(b"#Table1"):
            break
        good, failed, gap = 0, failed + 1, min(gap * 1.5, max(60.0, least))
        print(f"{time.time() - T0:7.0f} s  part {s} unanswered ({code}, {b[:60]!r}); pause, then every {gap:.0f} s", flush=True)
        time.sleep(pause)
    text = b.split(b"\n", 2)
    assert text[1].count(b",") == len(D.ASKED) - 1, text[1][:200]
    X = np.loadtxt(io.BytesIO(text[2]), delimiter=",", ndmin=2, dtype=np.float64) if text[2].strip() else np.empty((0, len(D.ASKED)))
    np.save(path(s) + ".part.npy", X)
    os.replace(path(s) + ".part.npy", path(s))
    good += 1
    if good % 10 == 0:
        gap = max(least, gap * 0.8)
    if n % 20 == 19 or n + 1 == len(missing):
        print(f"{time.time() - T0:7.0f} s  {n + 1} of {len(missing)} missing parts loaded, {failed} unanswered, every {gap:.0f} s", flush=True)
