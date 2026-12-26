#!/usr/bin/env python3
"""Chooses the files of the GBIF snapshot that make the table: at random by name, without the files of an earlier study, until their sizes reach a sum. Reads names and sizes only.
usage: pick_files.py seed bytes leave_out.json out.json"""
import json, sys
import urllib.parse
import xml.etree.ElementTree as X
import numpy as np
from worth import net

HOST, FOLDER = "https://gbif-open-data-us-east-1.s3.us-east-1.amazonaws.com", "occurrence/2026-12-01/occurrence.parquet/"
host, token, L = net.Host(5), None, []
while True:
    s, b = host.get(f"{HOST}/?list-type=2&prefix={urllib.parse.quote(FOLDER)}" + (f"&continuation-token={urllib.parse.quote(token, safe='')}" if token else ""))
    r = X.fromstring(b)
    n = r.tag[:-len("ListBucketResult")]
    L += [(c.find(n + "Key").text, int(c.find(n + "Size").text)) for c in r.findall(n + "Contents")]
    token = r.findtext(n + "NextContinuationToken")
    if not token:
        break
L = sorted(x for x in L if x[1] > 0)
out, total, skip = [], 0, {u.rsplit("/", 1)[1] for u in json.load(open(sys.argv[3]))}
for i in np.random.default_rng(int(sys.argv[1])).permutation(len(L)):
    if L[i][0].rsplit("/", 1)[1] in skip:
        continue
    out.append(f"{HOST}/{L[i][0]}")
    total += L[i][1]
    if total >= float(sys.argv[2]):
        break
big = [(k, z) for k, z in L if z >= 27_500_000]                      # files for the timing: long enough for 270 pieces of 100 kB
pick = np.sort(np.random.default_rng(int(sys.argv[1]) + 1).permutation(len(big))[:12])
json.dump(dict(files_in_the_snapshot=len(L), bytes_in_the_snapshot=sum(z for _, z in L), files=out, bytes=total, timing=["/" + big[i][0] for i in pick]), open(sys.argv[4], "w"), indent=0)
print(len(L), "files,", len(out), "chosen,", total, "bytes; for the timing:", len(pick), "of", len(big))
