# The plan, its changes and the checksums

| file | content |
|---|---|
| `PLAN.md` | the measure, the data, the sources that get a price, the questions with their bars and all outcomes in words, the statistics |
| `CHANGES.md` | the changes after the plan was fixed, as far as they concern files of this repository, with time and reason |
| `PLAN_AFTER_READER.md` | counts that were added after the tests were decided, with the meaning of each outcome, written before the first of them was made |
| `PLAN_THIRD_LOG.md` | the plan of the third log, SkyServer: one test, what we expected, what each outcome would mean; fixed before any query of its two years was read |
| `PLAN_CHECKS.md` | checks added after all results, on estimators, periods and the cost of pricing, written before they were run; cleaned copy, with what was changed after the first run |
| `REHEARSAL.md` | rehearsals of the first plan on development data, before it was fixed |
| `CHECKSUMS.txt` | SHA-256 of the plans, of the settings and of every program, before a request was drawn |
| `design.json`, `study_gbif.json`, `study_stack.json` | the settings of the runs |

In these copies some words are replaced or left out: names of the working steps, and remarks that belong to a manuscript. The checksums belong to the files before that. `../PROVENANCE.txt` lists every changed file with both checksums; the lists of requests differ because their numbers and times are taken out.

What came of it: on GBIF four of six questions were answered with yes, one with no (requests of three to five years ago cost only one percent more), one stayed open. On Stack Exchange one was answered with yes, three with no, and the main one stayed open, because the layouts that it compares differ by about one percent ([`../../results_deger/tables/tests.csv`](../../results_deger/tables/tests.csv)). The counts that were added later restrict the first answer: it speaks of recipes that limit the same four attributes in every query. With made-up sets of attributes the best recipe came out above fifty in the main year, with an interval on both sides of it, and below fifty a year earlier. The plan of these counts had named outcomes for single attributes only, and those left the answer as it was; we hold made-up sets to the same bounds ([`../../results_deger/tables/after.csv`](../../results_deger/tables/after.csv)). One rule was written down after the tests as well: where a measured curve ends above its start, the tables say "no worth". It takes the place of the numbers in ten cells of three tables, and it touches no test.

The third log got the main question alone. It stayed open there, too: the best recipe is worth 72 [36, 234] logged queries, the limit is 50, p = 0.39. Its plan had expected a worth above the largest sample of 2,000 logged queries, and that did not come true for all later queries together, only for those whose box is not in the log ([`../../results_deger/tables/third_log_parts.csv`](../../results_deger/tables/third_log_parts.csv)). By the words that the plan had fixed for this outcome, the interval is printed and nothing is claimed. The plan asks for the main way to learn a layout alone. The two others were counted from the stored sums after the result ([`../../results_deger/tables/ways.csv`](../../results_deger/tables/ways.csv)).
