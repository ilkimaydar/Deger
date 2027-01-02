# The experiments behind Deger: programs, plans, data sources, results

Maintained by Ilkim Aydar, University of the District of Columbia. A manuscript that describes the method is in preparation. Contact: ilkim.aydar@udc.edu

If the blocks of a table are arranged after made-up queries, how many logged queries would have led to blocks as good for the users who come later? Three public tables with the logs of their users answer. The questions, their bars and all programs that draw requests, learn layouts and count costs were fixed before the requests were drawn ([`plans/`](plans)). The third log, SkyServer, came after the tests on the other two. One question was asked once more on it, the main one, by [a plan of its own](plans/PLAN_THIRD_LOG.md).

## Start here
`python recount_from_sums.py` counts 1,320 prices and points of [`results/results.json`](results/results.json), the 156 counts that were added after the tests and 453 lines of the third log again from the stored sums, one line each, PASS or FAIL. It takes some seconds. The intervals come out again, to the last digit, with

```bash
S=results/sums; PYTHONPATH=. python evaluate.py plans/design.json again gbif=$S/gbif_main,$S/gbif_before,$S/gbif_mixes,$S/gbif_more stack=$S/stack_main,$S/stack_waiting,$S/stack_mixes,$S/stack_more recipes=$S/users seconds=$S/seconds/seconds.json
```

(some twenty seconds; needs scipy and g++), and `recount.py` with the same runs counts the tests by other code. The counts that were added after the tests stand in [`results/tables/reader.csv`](results/tables/reader.csv); `reader` in the name of a file or folder always means these. They come from

```bash
S=results/sums; PYTHONPATH=. python evaluate_reader.py plans/design.json again gbif=$S/gbif_main,$S/gbif_before stack=$S/stack_main recipes=$S/reader_gbif coarse=$S/reader_coarse stackrecipes=$S/reader_stack
```

`recount_reader.py` counts the main ones by other code. `reader_unrounded.csv` holds the same lines with twelve digits; the printed tables are rounded from it.

The last count after the tests asks how many single samples of logged queries did better than the best recipe ([`results/tables/samples_after.csv`](results/tables/samples_after.csv), 54 lines):

```bash
python samples_after.py samples_again.csv    # the program that made it
python second_count_samples.py               # other code, with exact fractions; it also says whether a measured curve ends above its start
```

The third log has programs of its own:

```bash
S=results/sums/sky; export PYTHONPATH=.
python evaluate_sky.py plans_sky/design.json again $S                    # the test and every worth with its interval: results/sky.json, results/tables/sky.csv
python sky_after.py $S results/tables/sky.csv again/sky_after.csv        # what was counted after the result: sky_after.csv, sky_after_counts.csv
python sky_ways.py $S results/tables/sky.csv again/sky_ways.csv          # the two other ways to learn a layout, counted after the result, too
python recount_sky.py plans_sky/design.json results/tables/sky.csv $S    # the main numbers by other code
python second_count_sky.py                                               # all numbers of both tables by code that shares nothing with the study
```

Checks added after all results were known ([`plans/PLAN_CHECKS.md`](plans/PLAN_CHECKS.md)): estimators, blocks of weeks, single samples, quarters, halves, cost of pricing and a known answer, from the stored sums, with numpy alone:

```bash
python robust.py results/sums . out/checks                               # results/checks/
python robust_sealed_draws.py results/sums . out/checks_sealed_draws     # results/checks_sealed_draws/: R1 and R2 with the order of random numbers of evaluate.py
```

The sums they read are listed with their SHA-256 in [`results/checks/INPUTS_SHA256.txt`](results/checks/INPUTS_SHA256.txt). `draw_count.py` counts the share of drawn requests that gave a usable box; it needs the drawn request numbers, which are not public, so it does not run from this folder.

## Folders
| folder | content |
|---|---|
| [`worth/`](worth) | `engine.cpp`, `engine.py` (curves, cuts, counting), `table.py` (table, general orders, layouts), `workloads.py` (recipes, statistics of a log, mixtures), `measure.py` (curve, worth, intervals), `varied.py` (recipes with made-up sets, and with single attributes drawn by chance), `likeness.py`, `gbif.py`, `stack.py`, `data.py` (the first two logs and tables), `sky.py`, `sky_data.py` (statements of SkyServer reduced to boxes; its table), `net.py` (polite downloads) |
| programs at the top | `make_plans.py`, `pick_files.py`, `requests_gbif.py` (draws requests of GBIF by number), `count_stack.py`, `ask_model.py`, `study.py` (learns and counts all layouts), `seconds.py`, `evaluate.py`, `recount.py`, `tables.py`, `describe.py`, `explain.py`, `more_queries.py`; for the counts added after the tests: `study_reader.py`, `make_plans_reader.py`, `evaluate_reader.py`, `recount_reader.py`, `samples_after.py`, `second_count_samples.py`; for the third log: `requests_sky.py`, `load_sky_gently.py`, `make_plans_sky.py`, `study_sky.py`, `evaluate_sky.py`, `recount_sky.py`, and after its result `sky_after.py`, `sky_ways.py`, `second_count_sky.py`; checks added after all results: `robust.py`, `robust_sealed_draws.py`, `draw_count.py` |
| [`second/`](second) | an independent engine that cut 57 of the layouts again |
| [`tests/`](tests) | everything against plain loops on small tables, and the whole chain on a made-up world |
| [`facts/`](facts) | what was frozen before the runs: the requests as boxes, the files of the snapshot, the starts of the download service, the queries of a language model, the boxes of SkyServer and the attribute sets of its sample statements |
| [`plans/`](plans), [`plans_after/`](plans_after), [`plans_reader/`](plans_reader), [`plans_sky/`](plans_sky) | the plan in words and as settings, changes, checksums; settings of runs that were added later: `plans_reader` after the tests, `plans_sky` for the third log |
| [`results/`](results) | `sums/` (for every layout the records, blocks and runs of blocks that the later queries read, by week or month), `results.json` (all prices, tests and intervals), `sky.json` (the test on the third log), `tables/`, `checks/` and `checks_sealed_draws/` (the checks added after all results); files with `sky_rehearsal` belong to a trial on queries of an earlier year |
| `recount_from_sums.py`, `tables_from_results.py` | the prices again from the stored sums; the tables of the front page |

Names in the files: *asked* are the later queries that judge, *logged* those before them. *Way B* is the main way: cuts at the ends of the queries. *Groups at random* are made-up sets: taxon, place and date (on the second log each of its four attributes) stand in a query with probability one half each; *1 to 4 attributes* draws single ones. "Default order" is a Hilbert curve over the four main attributes. On the third log *all asked* is a second line that keeps two very frequent queries (one is the default of the search form of the service, the other a program asks at all hours); the main line, *asked*, leaves them out. Its plan asks for way B alone; the stored sums hold the ways A and C, too. Where a measured curve ends above its start, logged queries do harm and no worth exists: the printed tables say *no worth* there (`tables_from_results.py`), while the result files keep the number that the programs gave.

## What is stored, and what is not
* **Requests of GBIF** stand in `facts/requests_1.json.xz` and `facts/requests_2.json.xz` as boxes: ranges of taxon, longitude, latitude, date, month and uncertainty. Number, minute and size of a request are taken out: the number is empty, the date is the first day of its week (of its window for the older ones), so that nobody finds a request beside its number here. Names of users were never read. The runs need nothing else, and the order is the one of our runs. The lists of drawn numbers are left out, too, and so is a list of 4,212 requests that we had used before and that this study passes over.
* **Queries of SkyServer** stand in `facts/sky_queries.json.xz` as boxes alone, each with the year that it belongs to: *logged* (December 2024 to November 2025) or *asked* (the year after). Time, tool and number of further conditions are taken out; the date in the list is the first day of that year for every box, and the boxes stand in the order of their limits, so that the order says nothing about time. Addresses, persons and computers were never asked for. The weeks behind the intervals therefore stand in the sums alone. A new run of `study_sky.py` on this list works, but it draws other samples of the log than ours did and has no intervals. One line of `results/sky_second_count.txt`, on the weeks, needs the times, and so the public program leaves it out.
* **Queries of Stack Exchange** are fetched from the repository of their collection, posts from a public copy, objects of the sky survey from its server.
* **Rows left out.** In `results/tables/prices.csv` the runs with four times as many blocks and with fewer records hold only the three sources that were run there.

## Repeating the runs
A table of ten million records needs 13 GB of memory, g++, numpy, scipy, pyarrow and sqlglot 25.20.2. `python run_deger_benchmarks.py --list` in the folder above names the commands. The main run on GBIF:
```bash
pip install "numpy>=1.26" "scipy>=1.12" "pyarrow>=15" sqlglot==25.20.2
PYTHONPATH=. python study.py gbif sources plans/study_gbif.json out/gbif      # 16 minutes on 8 processors: 27 files, 60 general orders, 2,700 layouts
```
