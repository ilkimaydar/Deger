"""Writes the tables of results_deger/tables (CSV) from the stored results of the experiments; nothing is typed by hand.
Usage: python tables_from_results.py FOLDER"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIES = {"gbif, asked": "gbif", "gbif, asked before": "before", "stack, asked": "stack", "stack, asked with values": "waiting"}
SAY = {"best recipe": "best of nine recipes with 35 settings, every query limits the same four attributes, chosen with hindsight", "best without queries": "no query: best of 62 layouts, chosen with hindsight", "median tree": "no query: k-d tree with cuts at the medians", "default order": "no query: Hilbert curve", "templates: manual": "ten example filters of the manual, values from records",
       "language model: an open model": "100 queries written by a language model", "made-up sets, real limits": "made-up sets of the four attributes, limits from the log", "real sets, real limits": "sets and limits from the log, drawn apart", "real sets, made-up limits": "sets from the log, limits made up",
       "real sets, real widths": "sets and widths from the log, places made up", "every group, real limits": "made-up sets of any attributes of the table, limits from the log", "made-up sets, made-up limits": "made-up sets of the four attributes, limits made up (one setting, fixed beforehand)"}


def rows(*name):
    with open(os.path.join(HERE, "results", *name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def put(folder, name, head, out):
    with open(os.path.join(folder, name + ".csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(out)


def one(x, most):
    if x < 1:
        return "below 1"
    if x > most:
        return f"above {most:,}"
    return f"{x:,.0f}" if x >= 20 else f"{x:.1f}" if x >= 3 else f"{x:.2f}"


def worth(v, most):
    a, b, c = (one(float(x), most) for x in v)
    return a if a == b == c else f"{a} [{b}, {c}]"


def setting(s):
    return {"[-4, -2]": "10^-4 to 10^-2", "[-4, 0]": "10^-4 to 1", "[-3, -1]": "10^-3 to 10^-1", "[-2, 0]": "10^-2 to 1", "['records']": "values of records", "['values']": "values"}.get(s, s.strip("[]"))


def main(folder):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(HERE, "results", "results.json"), encoding="utf-8") as f:
        R = json.load(f)
    P, T = R["prices"], R["tests"]
    B = {k: P[s]["ways"]["B"] for s, k in STUDIES.items()}
    most = {k: b["k"][-1] for k, b in B.items()}
    names = list(STUDIES.values())
    # counts that were added after the tests (reader.csv with all digits, so that a number is rounded once)
    X = {(r["count"], r["log"], r["what"]): r for r in rows("tables", "reader_unrounded.csv")}

    def cell(count, log, what):
        r = X.get((count, log, what))
        return worth((r["worth"], r["worth_low"], r["worth_high"]), int(r["largest_k"])) if r else ""
    logs = (("gbif", "gbif, last year"), ("before", "gbif, a year earlier"), ("stack", "stack"))
    ONE, TWO = "sets of 1 to 4 attributes, ten draws", "groups at random, three draws"
    # what a thousand made-up queries are worth, and what other sources are
    order = ["best recipe", "best without queries", "templates: manual", "language model: an open model", "median tree", "default order", "made-up sets, real limits", "real sets, real limits", "real sets, made-up limits", "real sets, real widths", "every group, real limits", "made-up sets, made-up limits"]
    out = [[SAY[s], *(x for k in names for x in (B[k]["sources"][s]["cost"][0], worth(B[k]["sources"][s]["worth"], most[k])))] for s in order]
    out.insert(1, ["the same nine recipes with made-up sets of the four attributes, chosen with hindsight (added after the tests)", *(x for _, log in logs for x in (float(X["C1", log, "best recipe, " + TWO]["cost"]), cell("C1", log, "best recipe, " + TWO))), "", ""])
    put(folder, "prices", ["source", *(f"{q}_{k}" for k in names for q in ("cost", "worth"))], out)
    recipes = sorted((s for s in B["gbif"]["sources"] if s.startswith("recipe: ")), key=lambda s: B["gbif"]["sources"][s]["cost"][0])
    put(folder, "recipes", ["recipe", *(f"{q}_{k}" for k in names for q in ("setting", "worth"))], [[s[8:], *(x for k in names for x in (setting(B[k]["sources"][s]["setting"]), worth(B[k]["sources"][s]["worth"], most[k])))] for s in recipes])
    ks = sorted({k for b in B.values() for k in b["k"]})
    put(folder, "curve", ["k", *names], [[k, *(B[n]["curve"][B[n]["k"].index(k)][0] if k in B[n]["k"] else "" for n in names)] for k in ks] + [["records that are asked for", *(f"{P[s]['answers']:.4g}" for s in STUDIES)]])
    # how much the choice of the setting matters
    log = {"gbif, asked": "gbif", "gbif, asked before": "before", "stack, asked": "stack"}
    put(folder, "settings", ["log", "what", "number", "best", "lower", "middle", "upper", "worth_best", "worth_middle", "worse"], [[r["log"], {"recipes and settings": "nine recipes with 35 settings", "general orders": "60 general orders"}[r["what"]], r["how many"], r["best"], r["lower quarter"], r["middle"], r["upper quarter"], one(float(r["worth of the best"]), most[log[r["log"]]]), one(float(r["worth of the middle"]), most[log[r["log"]]]), r["worse than the Hilbert curve"]] for r in rows("tables", "blind.csv") if r["log"] in log])
    # other ways to learn a layout, other units
    lists = [("way A: the general order that reads least for the workload", lambda p: p["ways"]["A"]), ("way B: cuts at the ends of the queries, records counted", lambda p: p["ways"]["B"]), ("way C: B with the order of A inside", lambda p: p["ways"]["C"]), ("way B, blocks counted", lambda p: p["measures"]["blocks"]), ("way B, runs of neighboring blocks counted", lambda p: p["measures"]["runs"])]
    put(folder, "ways", ["way", *(f"{q}_{k}" for k in names for q in ("recipe", "order"))], [[n, *(x for s, k in STUDIES.items() for x in (worth(f(P[s])["sources"][q]["worth"], most[k]) for q in ("best recipe", "best without queries")))] for n, f in lists])
    W = rows("tables", "seconds_worth.csv")
    host = {"eu-central-1": "copy in Frankfurt", "us-east-1": "copy in Virginia"}
    put(folder, "seconds", ["copy", "source", "worth"], [[next(v for h, v in host.items() if h in r["host"]), {"recipe: windows on records": "windows on records, 0.01"}.get(r["source"], SAY.get(r["source"], r["source"])), worth((r["worth"], r["low"], r["high"]), 2000)] for r in W])
    # the tests of the plan
    ask = {"H1": ("Is the best recipe worth at most 50 logged queries?", "worth", "below 50"), "H2": ("Do limits from the log with made-up combinations cost less than the reverse?", "ratio of costs", "below 1"), "H3": ("Do requests three to five years old cost at least 5 percent more than those of the last year?", "ratio of costs", "above 1.05"),
           "H4a": ("Does the sum of the worths foretell a mixture better than the larger of both?", "difference of errors", "below 0"), "the real queries alone": ("Few logged queries with a fixed recipe: cheaper than these queries alone?", "ratio of costs", "below 1"),
           "widened real queries": ("... than these queries made wider?", "ratio of costs", "below 1"), "moved shapes": ("... than their shapes moved to other places?", "ratio of costs", "below 1")}
    say = {"held": "yes", "refuted": "no", "open": "open"}
    out = []
    for r in rows("tables", "tests.csv"):
        k = next((q for q in ask if r["test"] == q or r["test"].endswith(q)), None)
        if k and r["final"]:
            q, unit, bar = ask[k]
            out.append([q, {"gbif, asked": "GBIF", "stack, asked": "Stack Exchange"}.get(r["study"], "both"), unit, bar, worth((r["value"], r["low"], r["high"]), 500) if unit == "worth" else "{:.3f} [{:.3f}, {:.3f}]".format(*(float(r[c]) for c in ("value", "low", "high"))), say[r["final"]]])
    put(folder, "tests", ["question", "log", "measured", "yes_if", "result", "answer"], out)
    # mixtures, made-up users, age, more queries, kinds of queries
    where = {"gbif, asked": "GBIF", "gbif, asked before": "GBIF, a year earlier", "stack, asked": "Stack Exchange", "stack, asked with values": "Stack Exchange, with waiting queries"}
    put(folder, "mixtures", ["log", "k", "recipe", "worth", "sum"], [[where[r["study"]], int(r["k"]), worth((r["recipe_worth"], r["recipe_low"], r["recipe_high"]), 2000 if "gbif" in r["study"] else 500), worth((r["worth"], r["worth_low"], r["worth_high"]), 2000 if "gbif" in r["study"] else 500), float(r["sum"])] for r in rows("tables", "mixes.csv")])
    U = P["recipes as users"]
    put(folder, "users", ["users", "other", "setting", "own", "nothing"], [[u, worth(v["best of the others"]["worth"], 1000), " ".join(v["best of the others"]["setting"].rsplit(" [", 1)).replace("]", "").replace("'", "") if " [" in v["best of the others"]["setting"] else v["best of the others"]["setting"], worth(v[f"recipe: {u}"]["worth"], 1000), worth(v["default order"]["worth"], 1000)] for u, v in U.items()])
    old = {"one to two years, ": "one to two years old", "three to five years, ": "three to five years old", "eight to nine years, ": "eight to nine years old", "in a row, ": "in a row, from the year before"}
    G = B["gbif"]["sources"]
    put(folder, "age", ["requests", "k", "cost", "worth"], [[v, int(s.rsplit(" ", 1)[1]), G[s]["cost"][0], worth(G[s]["worth"], 2000)] for q, v in old.items() for s in sorted((s for s in G if (s.startswith("old: " + q) or s.startswith("in a row: " + q))), key=lambda s: int(s.rsplit(" ", 1)[1]))])
    many = {}
    for log, f in (("GBIF", "more_queries_gbif.csv"), ("Stack Exchange", "more_queries_stack.csv")):
        for r in rows("tables", f):
            many.setdefault((log, int(r["made-up queries"])), []).append(r)
    out = []
    for (log, n), v in sorted(many.items()):
        b = min((r for r in v if r["recipe"] == "best recipe") if any(r["recipe"] == "best recipe" for r in v) else v, key=lambda r: float(r["cost"]))
        out.append([log, n, float(b["cost"]), worth((b["worth"], b["worth_low"], b["worth_high"]), 2000 if log == "GBIF" else 500)])
    put(folder, "more", ["log", "made", "cost", "worth"], out)
    kinds = {"gbif, asked": ("box not logged", "taxon only", "taxon and more", "no taxon", "box says all"), "stack, asked": ("box not logged", "one attribute", "two or more", "more than the kind of post")}
    size = {}
    for s, run in (("gbif, asked", "gbif_main"), ("stack, asked", "stack_main")):
        with open(os.path.join(HERE, "results", "sums", run, "rows.json"), encoding="utf-8") as f:
            size[s] = {c: sum(v) for c, v in json.load(f)["classes"][s.split(", ", 1)[1]].items()}
    word = {"box not logged": "the very box is not in the log", "box says all": "nothing but the box was asked for"}
    put(folder, "kinds", ["log", "kind", "queries", "recipe", "order"], [[where[s], word.get(c, c), size[s][c], *(worth(P[s]["classes"][c]["sources"][q]["worth"], most[STUDIES[s]]) for q in ("best recipe", "best without queries"))] for s, v in kinds.items() for c in v if c in P[s]["classes"]])
    # the added counts, one line each

    def line(key, words, count, gbif, stack=None, before=None):
        """one line of the table: what stands in reader.csv for the first log, the year before, and the second log"""
        two = [cell(count, f"stack, {y}", stack.replace("OTHER", o)) for y, o in (("2020", "2019"), ("2019", "2020"))] if count == "C2" else []
        return [key, words, cell(count, "gbif, last year", gbif), cell(count, "gbif, a year earlier", before or gbif), (f"2020: {two[0]}; 2019: {two[1]}" if two[0] else "") if count == "C2" else cell(count, "stack", stack or gbif)]
    out = [line("groups", "best recipe with made-up sets: each of taxon, place and date (Stack Exchange: each of four attributes) with probability one half", "C1", "best recipe, " + TWO),
           line("groups other", "the same, its setting chosen for the queries of the other year", "C2", f"recipe, {TWO}, chosen on the other year", f"recipe, {TWO}, chosen on OTHER"),
           line("groups middle", "the middle one of the 35 settings with made-up sets", "C2", f"recipe, {TWO}, the middle one", f"recipe, {TWO}, the middle one"),
           line("vary", "best recipe if every made-up query limits one to four single attributes, drawn by chance", "C1", "best recipe, " + ONE),
           line("vary other", "the same, its setting chosen for the queries of the other year", "C2", f"recipe, {ONE}, chosen on the other year", f"recipe, {ONE}, chosen on OTHER"),
           line("other", "best recipe with the same four attributes in every query, its setting chosen for the queries of the other year", "C2", "recipe, chosen on the other year", "recipe, chosen on OTHER"),
           line("middle", "the middle one of the 35 settings, the same four attributes in every query", "C2", "recipe, the middle one", "recipe, the middle one"),
           line("order other", "best general order, chosen for the queries of the other year", "C2", "general order, chosen on the other year", "general order, chosen on OTHER"),
           line("order middle", "the middle one of the 60 general orders", "C2", "general order, the middle one", "general order, the middle one"),
           line("ten", "best recipe with the same four attributes in every query, ten draws of every workload in place of three", "C3", "best of nine recipes, ten draws"),
           ["coarse", "best recipe with the same four attributes in every query, blocks of 100,000 records", cell("C4", "gbif, 100 blocks", "best of nine recipes, three draws"), "", ""],
           ["coarse order", "best general order, blocks of 100,000 records", cell("C4", "gbif, 100 blocks", "best of 60 general orders"), "", ""],
           ["coarse manual", "filters of the manual, blocks of 100,000 records", cell("C4", "gbif, 100 blocks", "attribute sets of the manual"), "", ""],
           ["small", "best recipe with the same four attributes in every query, judged by the queries that ask for at most a tenth of the table", "", "", cell("C5", "stack, small answers", "best of nine recipes, three draws")],
           ["small groups", "best recipe with made-up sets, judged by these queries", "", "", cell("C5", "stack, small answers", "best recipe, " + TWO)],
           ["small vary", "best recipe with one to four single attributes, judged by these queries", "", "", cell("C5", "stack, small answers", "best recipe, " + ONE)],
           ["small order", "best general order, judged by these queries", "", "", cell("C5", "stack, small answers", "best of 60 general orders")]]
    put(folder, "after", ["id", "what", "gbif", "before", "stack"], [r for r in out if any(r[2:])])
    for name, rule in (("made_up_sets", "; groups at random"), ("single_attributes", "; 1 to 4 attributes")):
        put(folder, name, ["recipe", *(f"{q}_{k}" for k, _ in logs for q in ("setting", "worth"))], [[s[8:], *(x for _, log in logs for x in (setting(X["C1", log, s[8:] + rule]["setting"].rsplit(rule + " ", 1)[1]), cell("C1", log, s[8:] + rule)))] for s in recipes])
    L = rows("tables", "recipes_in_papers.csv")
    put(folder, "literature", ["recipe", "work", "id", "how"], [[r["our name"], r["work"], r["id"], r["how the work makes its queries (paraphrase, passage read)"]] for r in L])


if __name__ == "__main__":
    main(sys.argv[1])
