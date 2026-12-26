# The experiments behind Deger: programs, plans, data sources, results

Maintained by Ilkim Aydar, University of the District of Columbia. A manuscript that describes the method is in preparation. Contact: ilkim.aydar@udc.edu

If the blocks of a table are arranged after made-up queries, how many logged queries would have led to blocks as good for the users who come later? Two public tables with the logs of their users answer. The questions, their bars and all programs that draw requests, learn layouts and count costs were fixed before the requests were drawn ([`plans/`](plans)).

## Start here
`python recount_from_sums.py` counts 1,320 prices and points of [`results/results.json`](results/results.json) again from the stored sums, one line each, PASS or FAIL. It takes a second. The intervals come out again, to the last digit, with

```bash
S=results/sums; PYTHONPATH=. python evaluate.py plans/design.json again gbif=$S/gbif_main,$S/gbif_before,$S/gbif_mixes,$S/gbif_more stack=$S/stack_main,$S/stack_waiting,$S/stack_mixes,$S/stack_more recipes=$S/users seconds=$S/seconds/seconds.json
```

(some twenty seconds; needs scipy and g++), and `recount.py` with the same runs counts the tests by other code. The counts that were added after the tests stand in [`results/tables/reader.csv`](results/tables/reader.csv); `reader` in the name of a file or folder always means these. They come from

```bash
S=results/sums; PYTHONPATH=. python evaluate_reader.py plans/design.json again gbif=$S/gbif_main,$S/gbif_before stack=$S/stack_main recipes=$S/reader_gbif coarse=$S/reader_coarse stackrecipes=$S/reader_stack
```

`recount_reader.py` counts the main ones by other code. `reader_unrounded.csv` holds the same lines with twelve digits; the printed tables are rounded from it.

## Folders
| folder | content |
|---|---|
| [`worth/`](worth) | `engine.cpp`, `engine.py` (curves, cuts, counting), `table.py` (table, general orders, layouts), `workloads.py` (recipes, statistics of a log, mixtures), `measure.py` (curve, worth, intervals), `varied.py` (recipes with made-up sets, and with single attributes drawn by chance), `likeness.py`, `gbif.py`, `stack.py`, `data.py` (both logs and tables), `net.py` (polite downloads) |
| programs at the top | `make_plans.py`, `pick_files.py`, `requests_gbif.py` (draws requests of GBIF by number), `count_stack.py`, `ask_model.py`, `study.py` (learns and counts all layouts), `seconds.py`, `evaluate.py`, `recount.py`, `tables.py`, `describe.py`, `explain.py`, `more_queries.py`; for the counts added after the tests: `study_reader.py`, `make_plans_reader.py`, `evaluate_reader.py`, `recount_reader.py` |
| [`second/`](second) | an independent engine that cut 57 of the layouts again |
| [`tests/`](tests) | everything against plain loops on small tables, and the whole chain on a made-up world |
| [`facts/`](facts) | what was frozen before the runs: the requests as boxes, the files of the snapshot, the starts of the download service, the queries of a language model |
| [`plans/`](plans), [`plans_after/`](plans_after), [`plans_reader/`](plans_reader) | the plan in words and as settings, changes, checksums; settings of runs that were added later, the last of them after the tests |
| [`results/`](results) | `sums/` (for every layout the records, blocks and runs of blocks that the later queries read, by week or month), `results.json` (all prices, tests and intervals), `tables/` |
| `recount_from_sums.py`, `tables_from_results.py` | the prices again from the stored sums; the tables of the front page |

Names in the files: *asked* are the later queries that judge, *logged* those before them. *Way B* is the main way: cuts at the ends of the queries. *Groups at random* are made-up sets: taxon, place and date (on the second log each of its four attributes) stand in a query with probability one half each; *1 to 4 attributes* draws single ones. "Default order" is a Hilbert curve over the four main attributes.

## What is stored, and what is not
* **Requests of GBIF** stand in `facts/requests_1.json.xz` and `facts/requests_2.json.xz` as boxes: ranges of taxon, longitude, latitude, date, month and uncertainty. Number, minute and size of a request are taken out: the number is empty, the date is the first day of its week (of its window for the older ones), so that nobody finds a request beside its number here. Names of users were never read. The runs need nothing else, and the order is the one of our runs. The lists of drawn numbers are left out, too, and so is a list of 4,212 requests that another study of ours had used and that this one passes over.
* **Queries of Stack Exchange** are fetched from the repository of their collection, posts from a public copy.
* **Rows left out.** In `results/tables/prices.csv` the runs with four times as many blocks and with fewer records hold only the three sources that were run there.

## Repeating the runs
A table of ten million records needs 13 GB of memory, g++, numpy, scipy, pyarrow and sqlglot 25.20.2. `python run_deger_benchmarks.py --list` in the folder above names the commands. The main run on GBIF:
```bash
pip install "numpy>=1.26" "scipy>=1.12" "pyarrow>=15" sqlglot==25.20.2
PYTHONPATH=. python study.py gbif sources plans/study_gbif.json out/gbif      # 16 minutes on 8 processors: 27 files, 60 general orders, 2,700 layouts
```
