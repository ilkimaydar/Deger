#!/usr/bin/env python3
"""How many queries of the Data Explorer collection can be used, by period, before anything else is read. Prints and stores counts only: no text, no limit, no date of a single query.
usage: count_stack.py train.jsonl counts.json"""
import collections, datetime as dt, hashlib, json, logging, sys
from worth import stack

PERIODS = {"old (2010 to 2013)": (2010, 2013), "development (2014, 2015)": (2014, 2015), "logged (2016 to 2018)": (2016, 2018), "asked (2019, 2020)": (2019, 2020)}
logging.getLogger("sqlglot").setLevel(logging.CRITICAL)
raw = open(sys.argv[1], "rb").read()
rows = [json.loads(x) for x in raw.decode("utf-8").splitlines() if x.strip()]
out = dict(file_sha256=hashlib.sha256(raw).hexdigest(), queries=len(rows), periods={})
for name, (a, b) in PERIODS.items():
    why, attr, number, months = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    for r in rows:
        when = dt.datetime.fromisoformat(r["CreationDate"])
        if a <= when.year <= b:
            k, box = stack.read(r["QueryBody"], when)
            why[k] += 1
            if k == "box":
                attr.update(list(box))
                number[len(box)] += 1
                months[when.strftime("%Y-%m")] += 1
    out["periods"][name] = dict(queries=sum(why.values()), outcome=dict(sorted(why.items())), attributes=dict(attr.most_common()), limited_attributes=dict(sorted(number.items())), months=len(months), fewest_in_a_month=min(months.values()))
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(json.dumps(out, indent=1))
