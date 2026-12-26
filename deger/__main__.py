"""python -m deger table.csv log.csv [--made-up made.csv]     what the made-up queries are worth in logged ones
python -m deger table.csv --make made.csv                   no log yet: writes a thousand made-up queries to begin with
python -m deger --example FOLDER                             writes an invented table, log and made-up workload to try it with

table.csv: one row for each record, numbers or dates. log.csv, made.csv: one row for each query and the columns NAME_from and NAME_to (empty: open); the log in the order of time."""
import argparse
import csv
import os
import sys

from .core import price, read_queries, read_table, recipe
from .made_up import questions, sales, windows


def write(path, head, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


def write_queries(path, columns, Q):
    write(path, [c + e for c in columns for e in ("_from", "_to")], ([x if x is not None else "" for c in columns for x in q.get(c, ("", ""))] for q in Q))


def main(argv=None):
    a = argparse.ArgumentParser(prog="python -m deger", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("table", nargs="?")
    a.add_argument("log", nargs="?")
    a.add_argument("--made-up", action="append", default=[], metavar="FILE", help="a made-up workload; may be given several times")
    a.add_argument("--blocks", type=int, default=256, help="number of blocks of the table (default 256)")
    a.add_argument("--no-recipes", action="store_true", help="price only the given workloads and the general orders, not the nine recipes of the literature")
    a.add_argument("--no-vary", action="store_true", help="price the recipes only with queries that limit all columns, in half the time")
    a.add_argument("--together", action="append", default=[], metavar="A,B", help="columns that a made-up query limits together or not at all, such as longitude,latitude; may be given several times")
    a.add_argument("--make", metavar="FILE", help="write a thousand made-up queries for the table to FILE; needs no log")
    a.add_argument("--columns", metavar="A,B,C", help="with --make: the columns that queries may limit (default: all with numbers or dates)")
    a.add_argument("--example", metavar="FOLDER")
    a = a.parse_args(argv)
    try:
        if a.example:
            os.makedirs(a.example, exist_ok=True)
            T = sales(20000, seed=1)
            write(os.path.join(a.example, "table.csv"), T, zip(*T.values()))
            for name, Q in (("log", questions(2000, seed=1)), ("made", windows(T, 1000, seed=1))):
                write_queries(os.path.join(a.example, name + ".csv"), T, Q)
            print(f"invented sales and queries written to {a.example}; now: python -m deger {a.example}/table.csv {a.example}/log.csv --made-up {a.example}/made.csv --blocks 64 --no-recipes")
            return 0
        together = [x.split(",") for x in a.together]
        if a.make:
            if not a.table or a.log:
                raise ValueError("--make takes a table and no log")
            table = read_table(a.table, a.columns.split(",") if a.columns else None)
            write_queries(a.make, table, recipe(table, together=together))
            print(f"a thousand made-up queries on {', '.join(table)} written to {a.make}")
            return 0
        if not (a.table and a.log):
            raise ValueError("a table and a log, please, or a table and --make FILE, or --example FOLDER")
        log = read_queries(a.log)
        made = {os.path.basename(f): read_queries(f) for f in a.made_up}
        limited = {c for q in log + [q for m in made.values() for q in m] for c in q}
        table = read_table(a.table, limited)
        lost = sorted(limited - set(table))
        if lost:
            raise ValueError(f"{a.table} has no column {', '.join(lost)}")
        print(price(table, log, made, blocks=a.blocks, recipes=not a.no_recipes, vary=not a.no_vary, together=together, tell=lambda s: print(s, file=sys.stderr)))
    except (ValueError, OSError) as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
