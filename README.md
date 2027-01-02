# Deger

**You arrange the blocks of a table after made-up queries, because you have few real ones. Deger tells you, on your own table and log, how many logged queries your made-up workload is worth.**

Maintained by Ilkim Aydar, University of the District of Columbia. A manuscript that describes the method is in preparation.

<!-- project: badges -->
[![Website](https://img.shields.io/badge/Website-open-1f4b7a)](https://ilkimaydar.github.io/Deger/)
[![Code: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](LICENSE)
[![verification](https://github.com/ilkimaydar/Deger/actions/workflows/ci.yml/badge.svg)](https://github.com/ilkimaydar/Deger/actions/workflows/ci.yml)
[![Quickstart in Colab](https://img.shields.io/badge/Colab-Quickstart-F9AB00)](https://colab.research.google.com/github/ilkimaydar/Deger/blob/main/Deger_Quickstart.ipynb)
[![Benchmarks in Colab](https://img.shields.io/badge/Colab-Benchmarks-F9AB00)](https://colab.research.google.com/github/ilkimaydar/Deger/blob/main/Deger_Benchmarks.ipynb)
[![Demo](https://img.shields.io/badge/Hugging_Face-Demo-FFD21E)](https://huggingface.co/spaces/ilkimaydar/Deger-demo)
<!-- end -->

**Deger** (from Turkish *değer*, worth) is for people who cluster or partition large tables, and for people who test such methods. A query reads every block (row group, micro-partition, file) that may hold an answer, so it matters which records share a block, and that depends on the queries. Where no log is at hand, somebody writes a generator. Is this any good? Deger answers in a unit that everybody understands: a workload that is worth ten leads to blocks as good as ten logged queries do. On the download requests of a public archive a thousand made-up queries were worth about ten logged ones, as long as every one of them limited all four main attributes, as the recipes of the literature do with theirs. In data read they saved about half of what a thousand logged queries save (51 percent, a year earlier 45; both counted from a Hilbert curve, which needs no query). When taxon, place and date each stood in a query with probability one half, they were worth 53 [39, 366], and 34 [28, 44] a year earlier (95 percent intervals in brackets). On a third log, queries on a survey of the sky, with two very frequent queries left out, the same way of learning gave a higher and less certain number, 72 [36, 234], and behind it stand two opposite answers: above 2,000 for the 5,835 queries with a box that the log does not hold, about one for the 158 others. The 72 also depends on how the curve is fitted and on the quarter of the year (31 with a fitted power law; 23 to 267 in single quarters). In all these cases we picked the best recipe afterwards, a choice that nobody has beforehand.

<p align="center"><img src="results_deger/figures/worth.png" width="760" alt="Left: blocks that a later request to GBIF reads, by the number of logged requests after which they were cut; it falls from 201 to 113. The best recipe whose queries all limit the same four attributes lies where ten logged requests lie, the best layout without any query at 16.5, the best recipe with made-up sets of attributes at 53. Right: what a thousand queries of the best recipe are worth, by users, with 95 percent intervals: 10.0 for those of GBIF, 53 with made-up sets, 10.8 for those of Stack Exchange and 72 for those of SkyServer; all of these intervals but the first hold the limit of 50; if the users are made up by one recipe, the best other recipe is worth 648 to more than 1,000, on a quarter of the GBIF records."></p>

1. **A price for your workload.** Give the columns that queries limit, a log in the order of time, and one or more made-up workloads. Layouts are learned from each of them and from 1, 2, 3, 5, 10 and more logged queries; the later part of the log judges them all. You get the worth with a 95 percent interval, or the answer that none exists, because more logged queries make things worse.
2. **The rivals beside it.** Nine recipes of the literature with 35 settings, each with queries that limit all columns and again with made-up sets that leave some of them open, the best general order (sorting, Hilbert and Z-curves), which needs no query at all, and, if you like, the arrangement that your table has today.
3. **A workload to begin with if you have no log.** `recipe(table)` makes a thousand queries of the kind that did best among the recipes on that archive ([what speaks for it and what does not](#no-log-yet)).

**Older work.** Cutting blocks after sample queries is the idea of the Qd-tree by Z. Yang and others, 2020 ([doi 10.1145/3318464.3389770](https://doi.org/10.1145/3318464.3389770)); we use a greedy form of it. That layouts can overfit past queries is known (Z. Li and others, 2022, [doi 10.1109/ICDE53745.2022.00014](https://doi.org/10.1109/ICDE53745.2022.00014)). Counting the worth of something in examples is known from language models (T. Le Scao and A. Rush, 2021, [doi 10.18653/v1/2021.naacl-main.208](https://doi.org/10.18653/v1/2021.naacl-main.208)). The recipes come from the works in [this table](results_deger/tables/tables.md). We put a price on them with three public logs.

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
week = np.timedelta64(7, "D")
log = [{"day": (d - week, d)} if i % 3 else {"price": (100, None)} for i, d in enumerate(day[::25])]

today = np.arange(5000) // 100       # number of the block in which each record lies now
report = price(table, log, layouts={"as stored today": today}, blocks=50, recipes=False)
print(report["as stored today"])
print(report["no query: best general order"])
```

prints

```text
Price('as stored today', worth=0.5, low=0.5, high=0.5, read=4991)
Price('no query: best general order', worth=0.5, low=0.5, high=1.12, read=1003)
```

A worth of 0.5 stands for less than one logged query, and twice the largest sample that was tried for more than this sample. If the users ask for prices above 200 in place of 100, more logged queries make things worse here, and the report says that no worth exists.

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
* **None of this was a question of the plan.** We counted it after the tests, on two logs, and it carries no verdict. On the third log, SkyServer, made-up sets were not run. There, recipes with one to four single attributes did as well as those with all four: 69 [36, 232] against 72 [36, 234].

The sets of attributes in the example filters of a manual are worth a try, too, if your service has one: see the next table. Test them on some logged queries first, because they can do harm. On SkyServer the attribute sets of 13 sample statements led to 214 blocks for a later query, against 86.2 along a plain Hilbert curve, so a thousand queries of this kind were worth less than one logged query.

## What we measured

Three public tables of ten million records in 2,441 blocks, each with the log of its users: records of species at GBIF with 7,379 random download requests of the twelve months to November 2026, reduced to boxes; posts of Stack Overflow with 819 queries of its public query page; and objects of the Sloan Digital Sky Survey with 5,993 queries from random slices of the log of its public service SkyServer, of the same twelve months. Layouts were learned from what came before these requests. The plan was fixed before the requests were drawn. SkyServer was added after the other tests and for the main question alone, by [a plan of its own](study/plans/PLAN_THIRD_LOG.md), fixed before any query of its two years was read. Worth in logged queries, 95 percent interval in brackets:

| blocks arranged after | GBIF, 2026 | GBIF, a year earlier | Stack Exchange | SkyServer, 2026 ¹ |
|---|---|---|---|---|
| best of nine recipes with 35 settings, the same four attributes in every query, chosen afterwards | 10.0 [8.1, 14.7] | 9.5 [8.2, 13.4] | 10.8 [1.1, 58] | 72 [36, 234] |
| the same recipes with made-up sets (taxon, place and date each in half of the queries), chosen afterwards, added after the tests | 53 [39, 366] | 34 [28, 44] | 59 [31, 158] | not run |
| **no query: best general order, chosen afterwards** | 16.5 [10.5, 24] | 94 [60, 142] | 4.9 [2.40, 10.9] | 57 [32, 200] |
| ten example filters of the archive's manual (Stack Exchange: a filter on the kind of post; SkyServer: the attribute sets of 13 sample statements) | 27 [22, 37] | 24 [19.4, 29] | 3.3 [1.57, 5.5] | below 1 |
| 100 queries written by a language model | 14.3 [12.1, 17.3] | 7.5 [6.4, 8.8] | below 1 [below 1, 1.99] | not run |

¹ The SkyServer column leaves out two very frequent queries. With them kept, its first line reads 82 [48, 381].

The intervals of the first line are those of the planned tests (for the year earlier, the same test without a verdict). The price list of the repository draws the same weeks again, but the random samples and draws in another order, and gives [8.3, 13.4] for the year earlier and [below 1, 59] for Stack Exchange. The observed numbers are the same.

The first line answers the main question of the plan: is the best recipe worth at most fifty logged queries? On GBIF yes, and this yes is for recipes that limit the same four attributes in every query. With made-up sets the interval goes from 39 to 366: had the plan asked about them, its question would have stayed open there, too. On Stack Exchange and on SkyServer fifty lies inside the interval, so both tests stayed open (SkyServer: p = 0.39).

Over every way of learning, measure of cost and year that we tried, the first number on GBIF lies between 6 and 39. In two of the four quarters of the later year its interval reaches above 2,000. On SkyServer a fitted power law gives 31 in place of 72, and single quarters give 23 to 267. On Stack Exchange the number moves from about 6 to 70 with the choices tried, or does not exist, so this log cannot decide. The single quarters and the power law are [checks added after the results](#checks-added-after-the-results).

* **More of the same helps little.** 100, 1,000 and 10,000 queries of the best recipe were worth 9.5, 14.5 and 18.0 requests (GBIF, the same four attributes, one draw, and a lucky one).
* **Old logs: the period matters more than the age.** On GBIF, requests three to five years old led to only about 1 percent more data read than recent ones, less than the 5 percent we had expected, though a thousand of them were worth only about 480 recent ones. A hundred requests that were eight to nine years old were worth 59 [36, 89] recent ones, a thousand of them 33 [13.3, 95], still more than the best recipe, though the intervals overlap. On Stack Exchange a log six or more years old was worse than none. A hundred requests in a row were worth 29 [21, 46].
* **Real limits need the right sets.** Limits from the log, put together by chance over the four attributes that people limit most, were worth above 2,000 [331, above 2,000] on GBIF and 62 [49, 80] a year earlier; over any attributes of the table only 12.0 [7.3, 22] and 7.9 [6.2, 10.3].
* **Made-up users flatter made-up workloads.** If the later queries are made by one recipe, too, a thousand queries of the best other one are worth 648 to more than 1,000 of theirs (counted on a quarter of the GBIF records). Tests of this kind cannot show what a layout does for people.
* **A few logged queries and a recipe seem to add up**, on GBIF: ten logged requests with a recipe worth 3.6 gave 15.9 [11.5, 21]. On Stack Exchange the recipe did harm. This rests on two cases of one log, theory does not explain it, and from fifty logged queries on the mix no longer helped in the main year.

These counts came after the tests of the plan and have no verdict ([what each outcome would mean](study/plans/PLAN_AFTER_READER.md) was written before they were made). Where nothing else is said, every query limits the same four attributes:

* **The setting decides, and nobody knows it beforehand.** With the setting that had done best for the requests of the other year the recipe was worth 8.9 [7.1, 14.3] in 2026 and 7.5 [6.5, 13.0] the year before. The middle one of the 35 was worth below 1 [below 1, 1.83] and 1.60 [below 1, 2.26]. With made-up sets the best setting was the same in both years.
* **The general order can be chosen on another year, too:** 12.5 [4.3, 23] and 45 [32, 112]. The middle one of the 60 was worth below 1 and 2.73 [below 1, 7.5]. The best general order, chosen on one half of the later year and judged on the other, was worth 2.4 to 24 on GBIF (a [check added after the results](#checks-added-after-the-results)).
* **Single attributes drawn by chance.** If every made-up query limits one to four of them, whether they belong together or not, the best recipe was worth 8.4 [6.0, 11.9] and 7.0 [5.3, 9.3] on GBIF, and 57 [21, 125] on Stack Exchange.
* **More draws.** With ten draws of every workload in place of three the best recipe was worth 10.6 [8.5, 13.2] and 8.9 [7.9, 11.1].
* **Larger blocks.** With blocks of 100,000 records the best recipe was worth 15.9 [12.2, 24], the best general order 8.0 [5.5, 11.2] and the filters of the manual 11.8 [9.5, 16.0].
* **Small answers.** On Stack Exchange, judged only by the queries that ask for at most a tenth of the table, the best recipe was worth 5.5 [below 1, 113], with made-up sets 65 [17.4, above 500], and the best general order 6.5 [below 1, 23]. The intervals are too wide to settle anything.
* **One sample instead of the mean.** The curve is a mean over many samples of logged queries, and whoever has a log has one sample. So many single samples led to less reading than the best recipe with the same four attributes in every query ([all sizes](results_deger/tables/tables.md)). On GBIF nearly every sample of thirty did, on SkyServer most samples of fifty did not.

| logged queries in one sample | GBIF, 2026 | GBIF, a year earlier | Stack Exchange | SkyServer, 2026 |
|---|---|---|---|---|
| 10 | 27 of 48 | 12 of 24 | 21 of 48 | 5 of 48 |
| 30 | 48 of 48 | 23 of 24 | 33 of 48 | 6 of 48 |
| 50 | 48 of 48 | 24 of 24 | 35 of 48 | 20 of 48 |

### The third log: queries on a survey of the sky

Most queries on SkyServer ask for a tiny window of the sky, and most of these windows are new. Our plan had therefore expected the answer no, with a worth above the largest sample of 2,000 logged queries. That did not come true: the test is open, and we claim nothing from it. That the number is higher than on GBIF was seen after the result and is no test. It holds for the main way of learning; with cuts and orders together the two logs give about the same ([see below](#where-it-does-not-help)).

* **Two kinds of later queries, two answers.** 5,835 queries ask for a box that the log does not hold. For them the best recipe is worth more than 2,000 logged ones, and so is the best general order, whose interval begins at 1,690. For the 158 others the recipe is worth about one, 1.03 [below 1, 2.07], and the order 4.2 [2.66, 10.5]. The numbers of these others were counted after the result.
* **A few queries read most of the data.** The 158 have only 12 different boxes. 147 of them limit neither the place nor the run, the camera column or the field. All 158 together cause 82 percent of what is read under the best recipe.
* **Other measures.** The test stays open if blocks are counted in place of data (77 [38, 240]), and also if the two very frequent queries stay in (82 [48, 381]). With both changes together the interval begins at 51.1, just above the limit. Counted in runs of neighboring blocks no worth exists, because logged queries do harm there: a later query reads 11.8 runs after one logged query, 13.3 after 2,000, and 4.3 after the best recipe.
* **The setting matters less there.** 7 of the 35 settings read more than a plain Hilbert curve, and the middle one was worth 19.8 logged queries.
* **For a log of this kind** a general order or wide windows made up anywhere can be the better start: for boxes that the log does not hold, both did better than every sample of up to 2,000 logged queries. The sample pays off for the broad queries that come back.

All tables, with the tests of the plan: [`results_deger/tables/tables.md`](results_deger/tables/tables.md).

## Checks added after the results

After all results of the three logs were known, we asked how far the number depends on the way it is computed. The plan of these checks was written before they were run ([`study/plans/PLAN_CHECKS.md`](study/plans/PLAN_CHECKS.md), a cleaned copy). They change no outcome of a test. They use the stored sums, learn no layout and need numpy alone:

```bash
cd study
python robust.py results/sums . out/checks                               # R1 to R6, some ten seconds
python robust_sealed_draws.py results/sums . out/checks_sealed_draws     # R1 and R2 with the random numbers drawn as the tests drew them
```

`python verify_deger_harness.py` runs both and compares the output with [`study/results/checks/`](study/results/checks) and [`study/results/checks_sealed_draws/`](study/results/checks_sealed_draws). For R1 and R2 the files in `checks_sealed_draws` are the ones to quote: their row "E0 paper", the estimator of the study unchanged, gives the numbers of the tests. `robust.py` draws the same point values with interval ends a little different.

| check | what it computes | what came out |
|---|---|---|
| R1, estimator | four other estimators, and blocks of 4 or 13 weeks in the resamples | GBIF, best recipe: 8.3 to 10.0, every interval below 50. With blocks of 13 weeks the interval of the example filters of the manual reaches above 300 |
| R2, one sample | how many logged queries a single sample needs so that half, or nine tenths, of such samples do as well as a source | GBIF, best recipe: about 9 and 19 |
| R3, quarters | the worth in each quarter of the later period (on Stack Exchange, six months) | GBIF: 8.8 to 14; in two quarters the interval reaches above 2,000. SkyServer: 23 to 267 |
| R4, halves | the setting chosen on one half of the later year and priced on the other | GBIF: best recipe 7.9 to 10.3, best general order 2.4 to 24 |
| R5, cost of pricing | the worth from fewer random samples, and the stored time and memory of the runs | GBIF: three samples of each size (42 layouts instead of 516) give a worth at most 1.5 times off in 97 of 100 random draws; Stack Exchange and SkyServer need more |
| R6, known answer | a workload that is itself a sample of logged queries should be worth its size | GBIF: the median estimate is within 4 percent of the size, for every size tested, in both years |

`study/draw_count.py` counts again how many of the drawn request numbers of GBIF gave a usable box: 7,379 and 7,595 of 7,986 asked for in each of the two years ([`study/results/checks/draw_count.json`](study/results/checks/draw_count.json)). **It cannot be run from the public files**: it needs the plan with the drawn request numbers and the list of requests with their numbers, and the repository holds the requests without them.

## Where it does not help

* **One log carries the main number**, and it holds for recipes that limit the same four attributes in every query. On the two others the test stayed open. On Stack Exchange the five layouts of the table above lie within one percent of each other, because its queries read a third of the table in any case; the interval of the best recipe reaches from 1.1 to 58. On SkyServer it reaches from 36 to 234, and the number there also depends on how the curve is fitted and on the quarter of the year (31 with a fitted power law; 23 to 267 in single quarters). Where the log does not hold the box of a later query, the best recipe beat every sample of up to 2,000 logged queries there; for a few broad queries that come back it was worth about one, and these read most of the data. Your table may give another number: that is why this is a tool.
* **You need some logged queries to judge.** At least 40 later ones and 4 earlier ones; with fewer than some hundred the intervals are wide.
* **Where logged queries do harm, no worth exists.** If later queries read more after the largest sample of logged queries than after a single one, no number of them is a fair price. The tables say "no worth" there, and so does the package. This was so for the 751 requests to GBIF without a taxon: 308 blocks after one logged request, 536 after 2,000, 279 after the recipe that suits them best. It was so on Stack Exchange and on SkyServer, too, if runs of neighboring blocks are counted in place of blocks.
* **Without a log it prices nothing.** It gives you [a workload to begin with](#no-log-yet); whether that fits your users shows only when they ask.
* **Only ranges count:** from, to, and equality on numbers and dates. Joins, text search and lists of values are out, or become the smallest range around them.
* **Blocks are counted, not seconds.** On two public object stores the worths in seconds came close (8.9 and 9.1 for the best recipe on GBIF); on your system measure again.
* **The way of learning matters.** Another way (cuts and orders together) gave 39 [16.7, 155] and 6.1 [1.96, 9.5] for the best recipe with the same four attributes on GBIF in the two years, and 37 [6.6, 121] on SkyServer, where the main way gave 72 [36, 234]. With general orders alone the best recipe was worth 200 [30, 200] on SkyServer: every sample of 200 or more logged queries led to the very order that it led to. The two other ways were counted there after the result, because its plan asks for the main way alone. With made-up sets we tried only the main way.

## Notebooks for Google Colab

[`Deger_Quickstart.ipynb`](Deger_Quickstart.ipynb) prices three workloads on an invented shop, one of them the workload to begin with, and draws the curve, in a minute. [`Deger_Benchmarks.ipynb`](Deger_Benchmarks.ipynb) counts 1,320 prices and points of our experiments, the 156 lines that were added after the tests, 54 lines on single samples and the 453 lines of the third log again from the stored sums, one line each, PASS or FAIL, and repeats all intervals; with `MODE = "FULL"` it downloads the table and learns the layouts of the main run again. No sign-in to any service is needed.

## Repeating the experiments

| part | machine | time |
|---|---|---|
| package, verification, tables, figure | any computer with Python | two minutes |
| all runs on GBIF and Stack Exchange | Google Colab, high-memory runtime without a graphics processor: 8 virtual processors, 51 GB of memory (13 GB are enough) | between six and seven hours together |
| the third log | the same (18 GB at the peak) | 9 hours, nearly all of them spent waiting for the server of the survey |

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
  version = {0.1.1},
  url = {https://github.com/ilkimaydar/Deger},
  note = {a manuscript that describes the method is in preparation}
}
```
<!-- end -->

## Data and licences

Programs: [MIT](LICENSE). Texts, plans, figure and results: [CC BY 4.0](LICENSE-TEXTS.md). The requests in `study/facts` are boxes and weeks without request numbers, made from public answers of GBIF; no name was ever stored. The queries of SkyServer are boxes alone, without time, tool or text, made from its public log; addresses and persons were never asked for. See [`THIRD_PARTY.md`](THIRD_PARTY.md).

**The sky survey.** The objects are a random sample of the photometric catalog of the Sloan Digital Sky Survey (H. Aihara and others, 2011, [doi 10.1088/0067-0049/193/2/29](https://doi.org/10.1088/0067-0049/193/2/29)); its server and the log are described by V. Singh and others, 2007 ([arXiv cs/0701173](https://doi.org/10.48550/arXiv.cs/0701173)). The catalog comes from the third phase of the survey, the server from the fifth. Whoever uses these data is asked to print this acknowledgment:

> Funding for SDSS-III has been provided by the Alfred P. Sloan Foundation, the Participating Institutions, the National Science Foundation, and the U.S. Department of Energy Office of Science. The SDSS-III web site is http://www.sdss3.org/. SDSS-III is managed by the Astrophysical Research Consortium for the Participating Institutions of the SDSS-III Collaboration including the University of Arizona, the Brazilian Participation Group, Brookhaven National Laboratory, Carnegie Mellon University, University of Florida, the French Participation Group, the German Participation Group, Harvard University, the Instituto de Astrofisica de Canarias, the Michigan State/Notre Dame/JINA Participation Group, Johns Hopkins University, Lawrence Berkeley National Laboratory, Max Planck Institute for Astrophysics, Max Planck Institute for Extraterrestrial Physics, New Mexico State University, New York University, Ohio State University, Pennsylvania State University, University of Portsmouth, Princeton University, the Spanish Participation Group, University of Tokyo, University of Utah, Vanderbilt University, University of Virginia, University of Washington, and Yale University.

> Funding for the Sloan Digital Sky Survey V has been provided by the Alfred P. Sloan Foundation, the Heising-Simons Foundation, the National Science Foundation, and the Participating Institutions. SDSS acknowledges support and resources from the Center for High-Performance Computing at the University of Utah. SDSS telescopes are located at Apache Point Observatory, funded by the Astrophysical Research Consortium and operated by New Mexico State University, and at Las Campanas Observatory, operated by the Carnegie Institution for Science. The SDSS web site is www.sdss.org. SDSS is managed by the Astrophysical Research Consortium for the Participating Institutions of the SDSS Collaboration, including the Carnegie Institution for Science, Chilean National Time Allocation Committee (CNTAC) ratified researchers, Caltech, the Gotham Participation Group, Harvard University, Heidelberg University, The Flatiron Institute, The Johns Hopkins University, L’Ecole polytechnique fédérale de Lausanne (EPFL), Leibniz-Institut für Astrophysik Potsdam (AIP), Max-Planck-Institut für Astronomie (MPIA Heidelberg), Max-Planck-Institut für Extraterrestrische Physik (MPE), Nanjing University, National Astronomical Observatories of China (NAOC), New Mexico State University, The Ohio State University, Pennsylvania State University, Smithsonian Astrophysical Observatory, Space Telescope Science Institute (STScI), the Stellar Astrophysics Participation Group, Universidad Nacional Autónoma de México (UNAM), University of Arizona, University of Colorado Boulder, University of Illinois at Urbana-Champaign, University of Toronto, University of Utah, University of Virginia, Yale University, and Yunnan University.

## How it was made

Claude (Anthropic), a generative artificial intelligence system, wrote and ran the programs under the direction of the authors, who take full responsibility for the content.
