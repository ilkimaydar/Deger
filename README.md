# Deger

**You arrange the blocks of a table after made-up queries, because you have few real ones. Deger tells you, on your own table and log, how many logged queries your made-up workload is worth.**

Maintained by Ilkim Aydar, University of the District of Columbia. A manuscript that describes the method is in preparation.

<!-- project: badges -->
[![Code: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](LICENSE)
[![verification](https://github.com/ilkimaydar/Deger/actions/workflows/ci.yml/badge.svg)](https://github.com/ilkimaydar/Deger/actions/workflows/ci.yml)
[![Quickstart in Colab](https://img.shields.io/badge/Colab-Quickstart-F9AB00)](https://colab.research.google.com/github/ilkimaydar/Deger/blob/main/Deger_Quickstart.ipynb)
[![Benchmarks in Colab](https://img.shields.io/badge/Colab-Benchmarks-F9AB00)](https://colab.research.google.com/github/ilkimaydar/Deger/blob/main/Deger_Benchmarks.ipynb)
[![Demo](https://img.shields.io/badge/Hugging_Face-Demo-FFD21E)](https://huggingface.co/spaces/ilkimaydar/Deger-demo)
<!-- end -->

**Deger** (from Turkish *değer*, worth) is for people who cluster or partition large tables, and for people who test such methods. A query reads every block (row group, micro-partition, file) that may hold an answer, so it matters which records share a block, and that depends on the queries. Where no log is at hand, somebody writes a generator. Is this any good? Deger answers in a unit that everybody understands: a workload that is worth ten leads to blocks as good as ten logged queries do. On the download requests of a public archive a thousand made-up queries were worth about ten logged ones, as long as every one of them limited all four main attributes, as the recipes of the literature do with theirs. When taxon, place and date each stood in a query with probability one half, they were worth 53 [39, 366], and 34 [28, 44] a year earlier (95 percent intervals in brackets). In all these cases we picked the best recipe afterwards, a choice that nobody has beforehand.

<p align="center"><img src="results_deger/figures/worth.png" width="760" alt="Left: data that a later request reads, by the number of logged requests after which the blocks were cut; it falls from 201 to 113 blocks. The best recipe whose queries all limit the same four attributes lies where ten logged requests lie, the best layout without any query at 16.5, the best recipe with made-up sets of attributes at 53. Right: if the later users are people, the best recipe is worth 10, and 53 with made-up sets; if they are made up by one recipe, the best other recipe is worth 648 to more than 1,000."></p>

1. **A price for your workload.** Give the columns that queries limit, a log in the order of time, and one or more made-up workloads. Layouts are learned from each of them and from 1, 2, 3, 5, 10 and more logged queries; the later part of the log judges them all. You get the worth with a 95 percent interval.
2. **The rivals beside it.** Nine recipes of the literature with 35 settings, each with queries that limit all columns and again with made-up sets that leave some of them open, the best general order (sorting, Hilbert and Z-curves), which needs no query at all, and, if you like, the arrangement that your table has today.
3. **A workload to begin with if you have no log.** `recipe(table)` makes a thousand queries of the kind that did best among the recipes on that archive ([what speaks for it and what does not](#no-log-yet)).

**Older work.** Cutting blocks after sample queries is the idea of the Qd-tree by Z. Yang and others, 2020 ([doi 10.1145/3318464.3389770](https://doi.org/10.1145/3318464.3389770)); we use a greedy form of it. That layouts can overfit past queries is known (Z. Li and others, 2022, [doi 10.1109/ICDE53745.2022.00014](https://doi.org/10.1109/ICDE53745.2022.00014)). Counting the worth of something in examples is known from language models (T. Le Scao and A. Rush, 2021, [doi 10.18653/v1/2021.naacl-main.208](https://doi.org/10.18653/v1/2021.naacl-main.208)). The recipes come from the works in [this table](results_deger/tables/tables.md). We put a price on them with two public logs.

## Installation and quick start

```bash
# Python 3.10 or newer; needs numpy alone
pip install git+https://github.com/ilkimaydar/Deger
python -m deger.selftest  # a few seconds
```

```python
from deger import price, questions, sales, windows

table = sales(20_000, seed=1)       # invented sales: day, store, amount, customer, weight
log = questions(2_000, seed=1)      # what invented users asked, in the order of time

# the usual made-up workload: windows of a fixed size, anywhere in the table
mine = windows(table, 1_000, width=0.1, seed=1)
print(log[0], mine[0], sep="\n")

print(price(table, log, {"my windows": mine}, blocks=64, recipes=["windows on records", "Gaussian clusters"]))
```

prints

```text
{'customer': (7466.0, 7466.0)}
{'day': (620.3, 693.2), 'store': (81.66, 91.56), 'amount': (137.67, 275.12), 'customer': (737.25, 2736.85), 'weight': (6.05, 8.38)}
20,000 records in 64 blocks; 1,000 logged queries to learn from, the 1,000 after them judge.
A later query asks for 18 records. So many it reads if the blocks were cut after

  logged queries          1        3       10       30      100      300
  records read        6,198    5,274    4,024    3,430    2,895    2,708

  arranged after                                                    records read   worth in logged queries
  my windows                                                               7,911   less than 1
  best recipe (windows on records, 0.03)                                   2,710   298  (137 to more than 500)
  no query: best general order (Hilbert curve over store+customer)         3,393   34  (19.9 to 58)
  recipe: windows on records (0.03)                                        2,710   298  (98 to more than 500)
  recipe: Gaussian clusters, some columns (0.2)                            2,725   286  (97 to more than 500)
  recipe: windows on records, some columns (0.1)                           3,369   37  (18.1 to 76)
  recipe: Gaussian clusters (0.2)                                          3,450   29  (16.8 to 57)
```

In this invented shop the thousand windows are worth less than one logged query. They limit all five columns, and nobody ever asked for an amount or a weight. Thirty logged queries do as much as the best order that needs none. The lines with "some columns" are the same recipes with made-up sets, where each column stands in a query with probability one half. Every recipe has the setting that turned out best afterwards; beforehand you would not know it.

### With your own table

`columns` is a dict of numpy arrays or a pandas DataFrame with the columns that queries limit: numbers or dates; a pair of arrays for records with an extent. A query is a dict from column to `(from, to)`, both ends included, `None` for an open end.

```python
import numpy as np
from deger import price

day = np.datetime64("2026-01-01") + np.random.default_rng(0).integers(0, 300, 5000)
table = {"day": day, "price": np.random.default_rng(1).gamma(2, 30, 5000)}
log = [{"day": (d - 7, d)} if i % 3 else {"price": (200, None)} for i, d in enumerate(np.sort(day)[::25])]

today = np.arange(5000) // 100       # number of the block in which each record lies now
report = price(table, log, layouts={"as stored today": today}, blocks=50, recipes=False)
print(report["as stored today"])
print(report["no query: best general order"])
```

prints

```text
Price('as stored today', worth=0.5, low=0.5, high=0.5, read=4439)
Price('no query: best general order', worth=100, low=100, high=100, read=948)
```

From the command line, with `NAME_from` and `NAME_to` as columns of the queries (empty: open):

```bash
python -m deger --example try_me                                         # writes an invented table, log and workload
python -m deger try_me/table.csv try_me/log.csv --made-up try_me/made.csv --blocks 64
```

A table of more than 100,000 records is replaced by a random sample with the same number of blocks. With the usual 256 blocks and all recipes a run takes some minutes; `recipes=False` (`--no-recipes`) leaves the recipes out, `vary=False` (`--no-vary`) leaves out the made-up sets and halves the time. Columns that belong together, such as longitude and latitude, go into `together=[("longitude", "latitude")]` (`--together longitude,latitude`): then a made-up query limits both or neither.

### No log yet

Then nothing can be priced, but you can begin with the workload that did best among the recipes on the archive: windows anywhere in the table with sides of five percent, each on a set of columns drawn by chance.

```python
from deger import recipe, sales

table = sales(20_000, seed=1)
mine = recipe(table)        # a thousand queries; with places: recipe(table, together=[("longitude", "latitude")])
print(*mine[:4], sep="\n")
```

prints

```text
{'day': (541.1061401367188, 577.5562133789062), 'store': (29.822154998779297, 34.772159576416016), 'amount': (270.7311120605469, 339.4566369628906), 'customer': (14079.734375, 15079.53515625)}
{'day': (623.9993286132812, 660.4493408203125), 'store': (80.25480651855469, 85.2048110961914), 'weight': (7.091728210449219, 8.256729125976562)}
{'customer': (18086.201171875, 19086.001953125), 'weight': (17.410795211791992, 18.57579803466797)}
{'day': (472.9726867675781, 509.4226989746094), 'store': (7.744861125946045, 12.69486141204834), 'customer': (10530.54296875, 11530.34375), 'weight': (8.95004940032959, 10.115050315856934)}
```

On the command line: `python -m deger table.csv --make made.csv`. Arrange the blocks after these queries, then log what people ask and price again. What speaks for this workload, and what does not:

* **On GBIF it was worth 53 [39, 366] logged requests, a year earlier 34 [28, 44]**, with the same setting in both years. All nine recipes gained from made-up sets ([table](results_deger/tables/tables.md)), and the middle one of their 35 settings was worth 9.6 [8.2, 11.7] and 8.8 [7.8, 10.1].
* **Leave together what belongs together.** When single attributes were drawn, so that a longitude could stand without its latitude, the best recipe came to 8.4 [6.0, 11.9] and 7.0 [5.3, 9.3], no more than without any drawing.
* **On Stack Exchange it did not help.** It was worth less than one logged query and read two percent more than a plain Hilbert curve, which needs no query. There another recipe with made-up sets did best, a fixed share of the records: 59 [31, 158]. That saved less than one percent of the reading, so this log decides little.
* **None of this was a question of the plan.** We counted it after the tests, on two logs, and it carries no verdict.

The sets of attributes in the example filters of a manual are worth a try, too, if your service has one: see the next table.

## What we measured

Two public tables of ten million records in 2,441 blocks, each with the log of its users: records of species at GBIF with 7,379 random download requests of the twelve months to November 2026, reduced to boxes, and posts of Stack Overflow with 819 queries of its public query page. Layouts were learned from what came before these requests. The plan was fixed before the requests were drawn. Worth in logged queries, 95 percent interval in brackets:

| blocks arranged after | GBIF, 2026 | GBIF, a year earlier | Stack Exchange |
|---|---|---|---|
| best of nine recipes with 35 settings, the same four attributes in every query, chosen afterwards | 10.0 [8.1, 14.7] | 9.5 [8.3, 13.4] | 10.8 [below 1, 59] |
| the same recipes with made-up sets (taxon, place and date each in half of the queries), chosen afterwards, added after the tests | 53 [39, 366] | 34 [28, 44] | 59 [31, 158] |
| **no query: best general order, chosen afterwards** | 16.5 [10.5, 24] | 94 [60, 142] | 4.9 [2.40, 10.9] |
| ten example filters of the archive's manual (Stack Exchange: a filter on the kind of post) | 27 [22, 37] | 24 [19.4, 29] | 3.3 [1.57, 5.5] |
| 100 queries written by a language model | 14.3 [12.1, 17.3] | 7.5 [6.4, 8.8] | below 1 [below 1, 1.99] |

The first line answers the main question of the plan: is the best recipe worth at most fifty logged queries? On GBIF yes, on Stack Exchange the test stayed open.

* **More of the same helps little.** 100, 1,000 and 10,000 queries of the best recipe were worth 9.5, 14.5 and 18.0 requests (GBIF, the same four attributes, one draw, and a lucky one).
* **An old log is no worse.** A hundred requests that were eight to nine years old were worth 59 [36, 89], a thousand of them 33 [13.3, 95], and a hundred requests in a row 29 [21, 46].
* **Real limits need the right sets.** Limits from the log, put together by chance over the four attributes that people limit most, were worth above 2,000 [331, above 2,000] on GBIF and 62 [49, 80] a year earlier; over any attributes of the table only 12.0 [7.3, 22] and 7.9 [6.2, 10.3].
* **Made-up users flatter made-up workloads.** If the later queries are made by one recipe, too, a thousand queries of the best other one are worth 648 to more than 1,000 of theirs. Tests of this kind cannot show what a layout does for people.
* **A few logged queries and a recipe seem to add up**, on GBIF: ten logged requests with a recipe worth 3.6 gave 15.9 [11.5, 21]. On Stack Exchange the recipe did harm.

These counts came after the tests of the plan and have no verdict ([what each outcome would mean](study/plans/PLAN_AFTER_READER.md) was written before they were made). Where nothing else is said, every query limits the same four attributes:

* **The setting decides, and nobody knows it beforehand.** With the setting that had done best for the requests of the other year the recipe was worth 8.9 [7.1, 14.3] in 2026 and 7.5 [6.5, 13.0] the year before. The middle one of the 35 was worth below 1 [below 1, 1.83] and 1.60 [below 1, 2.26]. With made-up sets the best setting was the same in both years.
* **The general order can be chosen on another year, too:** 12.5 [4.3, 23] and 45 [32, 112]. The middle one of the 60 was worth below 1 and 2.73 [below 1, 7.5].
* **Single attributes drawn by chance.** If every made-up query limits one to four of them, whether they belong together or not, the best recipe was worth 8.4 [6.0, 11.9] and 7.0 [5.3, 9.3] on GBIF, and 57 [21, 125] on Stack Exchange.
* **More draws.** With ten draws of every workload in place of three the best recipe was worth 10.6 [8.5, 13.2] and 8.9 [7.9, 11.1].
* **Larger blocks.** With blocks of 100,000 records the best recipe was worth 15.9 [12.2, 24], the best general order 8.0 [5.5, 11.2] and the filters of the manual 11.8 [9.5, 16.0].
* **Small answers.** On Stack Exchange, judged only by the queries that ask for at most a tenth of the table, the best recipe was worth 5.5 [below 1, 113], with made-up sets 65 [17.4, above 500], and the best general order 6.5 [below 1, 23]. The intervals are too wide to settle anything.

All tables, with the tests of the plan: [`results_deger/tables/tables.md`](results_deger/tables/tables.md).

## Where it does not help

* **One log carries the main number.** On the second log the five layouts of the table above lie within one percent of each other, because its queries read a third of the table in any case. The interval of the best recipe reaches from less than one to 59 there, so the test stayed open. Your table may give another number: that is why this is a tool.
* **You need some logged queries to judge.** At least 40 later ones and 4 earlier ones; with fewer than some hundred the intervals are wide.
* **Without a log it prices nothing.** It gives you [a workload to begin with](#no-log-yet); whether that fits your users shows only when they ask.
* **Only ranges count:** from, to, and equality on numbers and dates. Joins, text search and lists of values are out, or become the smallest range around them.
* **Blocks are counted, not seconds.** On two public object stores the worths in seconds came close (8.9 and 9.1 for the best recipe on GBIF); on your system measure again.
* **The way of learning matters.** Another way (cuts and orders together) gave 39 [17, 155] and 6.1 [2.0, 9.5] for the best recipe with the same four attributes on GBIF in the two years. With made-up sets we tried only the main way.

## Notebooks for Google Colab

[`Deger_Quickstart.ipynb`](Deger_Quickstart.ipynb) prices three workloads on an invented shop, one of them the workload to begin with, and draws the curve, in a minute. [`Deger_Benchmarks.ipynb`](Deger_Benchmarks.ipynb) counts 1,320 prices and points of our experiments and the 156 lines that were added after the tests again from the stored sums, one line each, PASS or FAIL, and repeats all intervals; with `MODE = "FULL"` it downloads the table and learns the layouts of the main run again. No sign-in to any service is needed.

## Repeating the experiments

| part | machine | time |
|---|---|---|
| package, verification, tables, figure | any computer with Python | two minutes |
| all runs | Google Colab, high-memory runtime without a graphics processor: 8 virtual processors, 51 GB of memory (13 GB are enough) | between six and seven hours together |

```bash
git clone https://github.com/ilkimaydar/Deger && cd Deger
pip install ".[dev]"
python verify_deger_theory.py         # the statements behind the worth, checked by numbers
python verify_deger_harness.py        # tests, all prices again from the stored sums, tables, figure
python run_deger_benchmarks.py --list # the runs with their commands and minutes
```

## What is where

* [`deger/`](deger): the package. `core.py` (the price), `table.py`, `workloads.py`, `varied.py`, `measure.py` (layouts, recipes, worth; the files of the experiments), `engine.py` (the counting in numpy), `made_up.py` (the invented shop), `__main__.py` (command line), `selftest.py`.
* [`study/`](study): programs, plans and results of the experiments; start with [`study/README.md`](study/README.md). [`study/DATA_SOURCES.md`](study/DATA_SOURCES.md) names the data and their terms.
* [`results_deger/`](results_deger): tables, figure, list of the runs.
* [`tests/`](tests): every part of the package against plain loops, and against the engine of the experiments.
* [`project.json`](project.json) with name, author, version and addresses; [`sync_metadata.py`](sync_metadata.py) writes them into all other files.

## Questions and faults

Open an issue at https://github.com/ilkimaydar/Deger/issues with the command, its output and the versions of Python and numpy, or write to ilkim.aydar@udc.edu.

## Citation

<!-- project: citation -->
```bibtex
@software{aydar2026deger,
  author = {Aydar, Ilkim},
  title = {Deger: how many logged queries a made-up workload is worth when the blocks of a table are arranged after it},
  year = {2026},
  version = {0.1.0},
  url = {https://github.com/ilkimaydar/Deger},
  note = {a manuscript that describes the method is in preparation}
}
```
<!-- end -->

## Licence

Programs: [MIT](LICENSE). Texts, plans, figure and results: [CC BY 4.0](LICENSE-TEXTS.md). The requests in `study/facts` are boxes and weeks without request numbers, made from public answers of GBIF; no name was ever stored. See [`THIRD_PARTY.md`](THIRD_PARTY.md).

## How it was made

Claude (Anthropic), a generative artificial intelligence system, wrote and ran the programs under the direction of the authors, who take full responsibility for the content.
