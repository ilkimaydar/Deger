"""The count of samples_after.py a second time, with own code. It uses no numpy and shares no line with that program or with the study: the files of the sums are opened by hand,
the sums are added with fractions of whole numbers, so that no comparison hangs on a last binary digit, and the cost of the best recipe is found again from the rows instead of read from a table.
Also: does the measured curve C(k) end above C(1)? Then logged queries do harm, and no worth exists.      usage: python second_count_samples.py      results/samples_second_count.txt holds what it printed"""
import array, ast, collections, csv, json, os, sys, zlib
from fractions import Fraction as F
here = os.path.dirname(os.path.abspath(__file__)); lines, wrong = [], 0


def members(job):
    return json.load(open(f"{here}/results/sums/{job}/rows.json", encoding="utf-8")), open(f"{here}/results/sums/{job}/sums.npz", "rb").read()


def arrays(blob, wanted):
    """the arrays of an npz file, read through its central directory; each as a list of rows"""
    u = lambda at, size: int.from_bytes(blob[at:at + size], "little"); end = blob.rindex(b"PK\x05\x06"); count, at, out = u(end + 10, 2), u(end + 16, 4), {}
    for _ in range(count):
        method, packed, name_len, extra, comment, local = u(at + 10, 2), u(at + 20, 4), u(at + 28, 2), u(at + 30, 2), u(at + 32, 2), u(at + 42, 4); name = blob[at + 46:at + 46 + name_len].decode(); at += 46 + name_len + extra + comment
        if name[:-4] not in wanted: continue
        start = local + 30 + u(local + 26, 2) + u(local + 28, 2); raw = blob[start:start + packed]; raw = zlib.decompress(raw, -15) if method == 8 else raw
        head = 10 + int.from_bytes(raw[8:10], "little"); info = ast.literal_eval(raw[10:head].decode().strip()); a = array.array({"<f8": "d", "<f4": "f"}[info["descr"]]); a.frombytes(raw[head:]); rows, cols = info["shape"]; assert not info["fortran_order"]
        out[name[:-4]] = [a[i * cols:(i + 1) * cols] for i in range(rows)]
    return out


def means(jobs, later, pool, cls=None):
    """exact mean cost of every single layout: logged samples by size, and recipes by name and setting"""
    logged, recipes = collections.defaultdict(list), collections.defaultdict(list)
    for job in jobs:
        J, blob = members(job); key = f"{later}|read" + (f", {cls}" if cls else "")
        if later not in J["periods"]: continue
        n = sum(J["classes"][later][cls] if cls else J["periods"][later]); S = arrays(blob, {key})[key]
        for r, row in zip(J["rows"], S):
            if r["way"] != "B" or any(x != x for x in row): continue
            what, sub, setting, _ = r["name"]; c = sum(map(F, row)) / F(n)
            if what == "fresh" and sub == pool: logged[setting].append(c)
            elif what == "recipe" and ";" not in sub: recipes[sub, str(setting)].append(c)
    return logged, recipes


def say(text): print(text); lines.append(text)


first = {(r["log"], int(r["k"])): r for r in csv.DictReader(open(here + "/results/tables/samples_after.csv", encoding="utf-8"))}; LOGS = {"gbif": (["gbif_main"], "asked", "logged"), "before": (["gbif_main", "gbif_before"], "asked before", "logged before"), "stack": (["stack_main"], "asked", "logged"), "sky": (["sky"], "asked", "logged")}
for log, (jobs, later, pool) in LOGS.items():
    logged, recipes = means(jobs, later, pool); name, best = min(((k, sum(v) / len(v)) for k, v in recipes.items()), key=lambda z: z[1]); say(f"{log}: best recipe {name[0]} {name[1]}, {float(best):.3f} blocks, mean of {len(recipes[name])} draws")
    for k in sorted(logged):
        v = logged[k]; r = first[log, k]; below = sum(c < best for c in v); over = sum(c > F(r["hilbert"]) for c in v); made = sum(c < F(r["made"]) for c in v) if r["made"] else ""
        near = min(abs(c - best) / best for c in v); ok = [str(len(v)), str(below), str(over), str(made)] == [r["samples"], r["below_recipe"], r["above_hilbert"], r["below_made"]]; wrong += not ok
        say(f"  {'same ' if ok else 'OTHER'} k={k:<5} {below} of {len(v)} samples read less than the best recipe, {made if made != '' else 'not counted'} less than it with made-up sets, {over} more than the Hilbert curve; nearest sample {100 * float(near):.3f} percent away")
    a, b = (sum(logged[k]) / len(logged[k]) for k in (min(logged), max(logged))); say(f"  C({min(logged)}) = {float(a):.2f}, C({max(logged)}) = {float(b):.2f}: {'ENDS ABOVE, no worth' if b > a else 'falls'}")
for text, jobs, later, pool, cls in (("GBIF, no taxon", ["gbif_main"], "asked", "logged", "no taxon"), ("GBIF, 100 blocks", ["reader_coarse"], "asked", "logged", None), ("Stack Exchange, small answers", ["reader_stack"], "asked", "logged", "small answer"), ("Stack Exchange, box not in the log", ["stack_main"], "asked", "logged", "box not logged"), ("Stack Exchange, more than the kind", ["stack_main"], "asked", "logged", "more than the kind of post")):
    logged, recipes = means(jobs, later, pool, cls)
    if not logged: say(f"{text}: no logged samples in this job"); continue
    a, b = (sum(logged[k]) / len(logged[k]) for k in (min(logged), max(logged))); name, best = min(((k, sum(v) / len(v)) for k, v in recipes.items()), key=lambda z: z[1]) if recipes else (("-", ""), F(0)); say(f"{text}: C({min(logged)}) = {float(a):.2f}, C({max(logged)}) = {float(b):.2f}: {'ENDS ABOVE, no worth' if b > a else 'falls'}; best recipe for them {name[0]} {name[1]} {float(best):.1f}")
say(f"{wrong} lines differ"); sys.exit(bool(wrong))
