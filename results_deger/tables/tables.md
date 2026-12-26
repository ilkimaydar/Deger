# Our tables
Written by `export_deger_tables.py` from the files in this folder. "open": this run was not finished when the version was made.

**What each source of queries is worth, in logged queries [95 percent interval], and what a later query reads after it (cost, in blocks of mean size; the table has 2,441)** (`prices.csv`)

| Blocks arranged after | GBIF, 2026 | cost | GBIF, a year earlier | cost | Stack Exchange | cost | Stack Exchange, with waiting queries | cost |
|---|---|---|---|---|---|---|---|---|
| best of nine recipes with 35 settings, every query limits the same four attributes, chosen with hindsight | 10.0 [8.1, 14.7] | 160 | 9.5 [8.3, 13.4] | 124 | 10.8 [below 1, 59] | 838 | 10.8 [below 1, 75] | 855 |
| the same nine recipes with made-up sets of the four attributes, chosen with hindsight (added after the tests) | 53 [39, 366] | 127 | 34 [28, 44] | 96 | 59 [31, 158] | 835 | – | – |
| no query: best of 62 layouts, chosen with hindsight | 16.5 [10.5, 24] | 148 | 94 [60, 142] | 82 | 4.9 [2.40, 10.9] | 839 | 5.1 [2.77, 17.6] | 856 |
| ten example filters of the manual, values from records | 27 [22, 37] | 138 | 24 [19.4, 29] | 103 | 3.3 [1.57, 5.5] | 839 | 3.6 [2.76, 10.8] | 856 |
| 100 queries written by a language model | 14.3 [12.1, 17.3] | 152 | 7.5 [6.4, 8.8] | 132 | below 1 [below 1, 1.99] | 840 | below 1 [below 1, 4.7] | 857 |
| no query: k-d tree with cuts at the medians | below 1 | 213 | below 1 | 173 | below 1 | 843 | below 1 | 860 |
| no query: Hilbert curve | below 1 | 208 | below 1 | 173 | below 1 | 840 | below 1 [below 1, 2.14] | 857 |
| made-up sets of the four attributes, limits from the log | above 2,000 [331, above 2,000] | 109 | 62 [49, 80] | 87 | 125 [49, above 500] | 832 | 196 [76, above 500] | 850 |
| sets and limits from the log, drawn apart | 142 [29, 476] | 121 | 989 [794, 1,621] | 63 | 65 [19.5, 127] | 834 | 351 [148, above 500] | 849 |
| sets from the log, limits made up | 52 [30, 85] | 127 | 302 [185, 390] | 71 | below 1 [below 1, 35] | 840 | 9.5 [below 1, 79] | 855 |
| sets and widths from the log, places made up | 29 [12.9, 68] | 136 | 340 [186, 462] | 70 | below 1 [below 1, 32] | 841 | below 1 [below 1, 22] | 858 |
| made-up sets of any attributes of the table, limits from the log | 12.0 [7.3, 22] | 156 | 7.9 [6.2, 10.3] | 130 | below 1 | 858 | below 1 | 884 |
| made-up sets of the four attributes, limits made up (one setting, fixed beforehand) | 8.8 [6.8, 11.6] | 163 | 8.3 [6.7, 10.6] | 128 | 57 [30, 138] | 835 | 77 [19.8, 313] | 852 |

**What a later query reads if the blocks were cut after so many logged queries (falling curve, in blocks of mean size)** (`curve.csv`)

| Logged queries | GBIF, 2026 | GBIF, a year earlier | Stack Exchange | Stack Exchange, with waiting queries |
|---|---|---|---|---|
| 1 | 200.6 | 165.0 | 839.6 | 856.4 |
| 2 | 195.0 | 158.5 | 839.3 | 856.4 |
| 3 | 187.1 | 150.9 | 839.2 | 855.9 |
| 5 | 177.9 | 144.4 | 838.7 | 855.5 |
| 10 | 159.9 | 122.4 | 837.9 | 854.9 |
| 20 | 143.9 | 107.5 | 836.7 | 853.9 |
| 30 | 134.8 | 97.8 | 836.7 | 853.7 |
| 50 | 127.2 | 89.5 | 835.5 | 853.7 |
| 100 | 122.0 | 80.9 | 832.7 | 851.5 |
| 200 | 119.6 | 72.8 | 831.8 | 849.4 |
| 300 | 119.6 | 70.9 | 831.8 | 849.4 |
| 500 | 115.5 | 66.9 | 831.8 | 847.3 |
| 1,000 | 114.7 | 63.3 | – | – |
| 2,000 | 113.1 | 62.1 | – | – |
| records that are asked for | 47.4 | 34.7 | 800.4 | 820.5 |

**The nine recipes of the literature, every query limits the same four attributes, each with the setting that did best afterwards: worth of 1,000 made-up queries** (`recipes.csv`)

| Recipe | Best setting | GBIF, 2026 | Best setting | GBIF, a year earlier | Best setting | Stack Exchange |
|---|---|---|---|---|---|---|
| Gaussian clusters | 0.01 | 10.0 [6.9, 14.5] | 0.01 | 7.5 [5.7, 10.8] | 0.01 | below 1 |
| records as corners | 0.01 | 8.9 [6.7, 12.3] | 0.01 | 9.4 [7.5, 13.2] | 0.5 | 1.97 [below 1, 15.8] |
| nine tenths on records | 0.01 | 8.9 [6.8, 11.6] | 0.01 | 9.5 [7.8, 12.3] | 0.01 | below 1 |
| windows on records | 0.001 | 5.5 [3.8, 7.5] | 0.001 | 7.7 [5.8, 10.5] | 0.0001 | below 1 |
| windows anywhere | 0.1 | 5.1 [3.4, 8.4] | 0.1 | 3.7 [2.49, 6.8] | 0.2 | below 1 [below 1, 3.9] |
| log-uniform sides | 10^-4 to 10^-2 | 5.1 [3.5, 6.5] | 10^-4 to 10^-2 | 6.9 [5.3, 9.1] | 10^-4 to 1 | below 1 |
| fixed volume | 1e-08 | 5.0 [3.2, 7.0] | 1e-08 | 6.4 [5.5, 7.4] | 1e-08 | below 1 |
| fixed share of records | 1e-06 | 2.29 [below 1, 3.8] | 1e-06 | 2.76 [1.21, 5.4] | 0.0001 | 10.8 [below 1, 58] |
| random pairs | values of records | below 1 | values of records | below 1 | values of records | 4.0 [below 1, 16.2] |

**Who does not know the best setting beforehand: costs over all settings** (`settings.csv`)

| Log | Choice | Best cost | Quarter | Middle | Three quarters | Worth of the best | Worth of the middle one | Worse than the Hilbert curve |
|---|---|---|---|---|---|---|---|---|
| GBIF, 2026 | nine recipes with 35 settings | 160 | 184 | 204 | 218 | 10.0 | below 1 | 15 |
|  | 60 general orders | 148 | 235 | 302 | 454 | 16.5 | below 1 | 47 |
| GBIF, a year earlier | nine recipes with 35 settings | 124 | 145 | 161 | 177 | 9.5 | 1.60 | 11 |
|  | 60 general orders | 82 | 120 | 153 | 399 | 94 | 2.73 | 25 |
| Stack Exchange | nine recipes with 35 settings | 838 | 841 | 858 | 893 | 10.8 | below 1 | 31 |
|  | 60 general orders | 839 | 847 | 877 | 964 | 4.9 | below 1 | 56 |

**The tests of the plan (twelve, with Holm's correction)** (`tests.csv`)

| Log | Question | Measured | Yes if | Result | Answer |
|---|---|---|---|---|---|
| GBIF | Is the best recipe worth at most 50 logged queries? | worth | below 50 | 10.0 [8.1, 14.7] | yes |
|  | Do limits from the log with made-up combinations cost less than the reverse? | ratio of costs | below 1 | 0.860 [0.803, 0.916] | yes |
|  | Do requests three to five years old cost at least 5 percent more than those of the last year? | ratio of costs | above 1.05 | 1.010 [0.985, 1.036] | no |
|  | Few logged queries with a fixed recipe: cheaper than these queries alone? | ratio of costs | below 1 | 0.935 [0.896, 0.978] | yes |
|  | ... than these queries made wider? | ratio of costs | below 1 | 0.968 [0.935, 1.005] | open |
|  | ... than their shapes moved to other places? | ratio of costs | below 1 | 0.857 [0.777, 0.955] | yes |
| Stack Exchange | Is the best recipe worth at most 50 logged queries? | worth | below 50 | 10.8 [1.05, 58] | open |
|  | Do limits from the log with made-up combinations cost less than the reverse? | ratio of costs | below 1 | 0.991 [0.985, 0.997] | yes |
|  | Few logged queries with a fixed recipe: cheaper than these queries alone? | ratio of costs | below 1 | 1.044 [1.034, 1.055] | no |
|  | ... than these queries made wider? | ratio of costs | below 1 | 1.044 [1.033, 1.055] | no |
|  | ... than their shapes moved to other places? | ratio of costs | below 1 | 1.016 [1.007, 1.024] | no |
| both | Does the sum of the worths foretell a mixture better than the larger of both? | difference of errors | below 0 | -0.421 [-0.543, -0.189] | yes |

**If the later users are made up, too: worth of 1,000 queries of the best OTHER recipe, in queries of these users (1,000 is the largest number that was tried)** (`users.csv`)

| Users ask by the recipe | Best other recipe is worth | namely | 1,000 queries of their own recipe | No query, Hilbert curve |
|---|---|---|---|---|
| windows anywhere | 740 [390, above 1,000] | random pairs values | above 1,000 | below 1 |
| windows on records | 863 [820, 913] | fixed volume 1e-08 | 939 [892, 990] | 15.9 [8.3, 28] |
| log-uniform sides | above 1,000 [985, above 1,000] | nine tenths on records 0.05 | above 1,000 | 38 [27, 45] |
| records as corners | 648 [586, 712] | log-uniform sides -4, 0 | above 1,000 [939, above 1,000] | 17.0 [11.4, 25] |
| nine tenths on records | 986 [898, above 1,000] | windows on records 0.03 | above 1,000 [996, above 1,000] | 4.0 [below 1, 5.6] |
| Gaussian clusters | above 1,000 | log-uniform sides -2, 0 | above 1,000 [880, above 1,000] | 10.1 [1.69, 13.0] |

**A few logged queries beside 1,000 made-up ones (windows on records, 0.01) that weigh as much as 20 together** (`mixtures.csv`)

| Log | Logged queries | Recipe alone is worth | Mixture is worth | Sum of both |
|---|---|---|---|---|
| GBIF | 5 | 3.6 [2.34, 5.5] | 9.7 [7.2, 12.9] | 8.6 |
|  | 10 | 3.6 [2.34, 5.5] | 15.9 [11.5, 21] | 13.6 |
|  | 20 | 3.6 [2.34, 5.5] | 24 [17.4, 30] | 23.6 |
|  | 50 | 3.6 [2.34, 5.5] | 42 [27, 56] | 53.6 |
|  | 100 | 3.6 [2.34, 5.5] | 61 [30, 100] | 103.6 |
| GBIF, a year earlier | 5 | 5.8 [4.4, 7.1] | 13.8 [10.0, 18.2] | 10.8 |
|  | 10 | 5.8 [4.4, 7.1] | 18.3 [14.2, 24] | 15.8 |
|  | 20 | 5.8 [4.4, 7.1] | 27 [23, 35] | 25.8 |
|  | 50 | 5.8 [4.4, 7.1] | 62 [56, 68] | 55.8 |
|  | 100 | 5.8 [4.4, 7.1] | 112 [102, 123] | 105.8 |
| Stack Exchange | 5 | below 1 | below 1 | 5.5 |
|  | 10 | below 1 | below 1 | 10.5 |
|  | 20 | below 1 | below 1 | 20.5 |
|  | 50 | below 1 | below 1 | 50.5 |
|  | 100 | below 1 | 62 [13.5, 104] | 100.5 |
| Stack Exchange, with waiting queries | 5 | below 1 | below 1 | 5.5 |
|  | 10 | below 1 | below 1 | 10.5 |
|  | 20 | below 1 | below 1 | 20.5 |
|  | 50 | below 1 | below 1 | 50.5 |
|  | 100 | below 1 | 65 [2.34, 130] | 100.5 |

**Old logs of GBIF: worth in requests of the last year** (`age.csv`)

| Requests | Number | Worth | Cost |
|---|---|---|---|
| one to two years old | 100 | 76 [45, 99] | 124 |
|  | 300 | 58 [26, 123] | 126 |
|  | 1,000 | 47 [20, 139] | 128 |
| three to five years old | 100 | 86 [58, 381] | 123 |
|  | 300 | 149 [43, 383] | 121 |
|  | 1,000 | 479 [304, above 2,000] | 116 |
| eight to nine years old | 100 | 59 [36, 89] | 126 |
|  | 300 | 37 [17.2, 83] | 132 |
|  | 1,000 | 33 [13.3, 95] | 133 |
| in a row, from the year before | 100 | 29 [21, 46] | 135 |
|  | 300 | 59 [33, 324] | 126 |

**More made-up queries: worth of the best recipe by their number (added question, one draw)** (`more.csv`)

| Log | Made-up queries | Worth | Cost |
|---|---|---|---|
| GBIF | 100 | 9.5 [8.4, 10.9] | 161 |
|  | 1,000 | 14.5 [12.5, 16.6] | 151 |
|  | 10,000 | 18.0 [15.9, 21] | 146 |
| Stack Exchange | 100 | 14.1 [7.5, 56] | 837 |
|  | 1,000 | 10.9 [below 1, 58] | 838 |
|  | 10,000 | 6.3 [below 1, 60] | 838 |

**Other ways to learn a layout, and other measures of cost** (`ways.csv`)

| Way and measure of cost | GBIF, 2026: best recipe | no query | GBIF, a year earlier: best recipe | no query | Stack Exchange: best recipe | no query |
|---|---|---|---|---|---|---|
| way A: the general order that reads least for the workload | 12.3 [8.5, 31] | above 2,000 | 7.3 [4.5, 15.9] | above 2,000 [1,000, above 2,000] | 38 [21, above 500] | above 500 |
| way B: cuts at the ends of the queries, records counted | 10.0 [8.1, 14.7] | 16.5 [10.5, 24] | 9.5 [8.3, 13.4] | 94 [60, 142] | 10.8 [below 1, 59] | 4.9 [2.40, 10.9] |
| way C: B with the order of A inside | 39 [16.7, 155] | 81 [40, 164] | 6.1 [1.96, 9.5] | 51 [30, 70] | 19.9 [18.1, 31] | 24 [19.1, 33] |
| way B, blocks counted | 10.3 [8.5, 15.1] | 16.4 [10.5, 24] | 9.9 [8.6, 13.9] | 93 [59, 140] | 70 [32, 348] | 4.1 [1.23, 10.1] |
| way B, runs of neighboring blocks counted | 8.2 [6.4, 13.9] | above 2,000 | 8.6 [7.2, 12.6] | above 2,000 | 380 [below 1, above 500] | above 500 |

**The same worths in seconds, from 1,000 timed reads on two public object stores (GBIF, 2026)** (`seconds.csv`)

| Copy | Blocks arranged after | Worth |
|---|---|---|
| copy in Frankfurt | best of nine recipes with 35 settings, every query limits the same four attributes, chosen with hindsight | 8.9 [7.0, 14.1] |
|  | windows on records, 0.01 | 5.1 [3.7, 6.9] |
|  | no query: best of 62 layouts, chosen with hindsight | 11.0 [8.0, 16.5] |
|  | sets and limits from the log, drawn apart | 93 [18.6, 694] |
| copy in Virginia | best of nine recipes with 35 settings, every query limits the same four attributes, chosen with hindsight | 9.1 [7.4, 14.2] |
|  | windows on records, 0.01 | 4.8 [3.7, 6.8] |
|  | no query: best of 62 layouts, chosen with hindsight | 12.1 [8.6, 16.5] |
|  | sets and limits from the log, drawn apart | 128 [21, 632] |

**Kinds of later queries** (`kinds.csv`)

| Log | Later queries | Number | Best recipe is worth | Best layout without queries |
|---|---|---|---|---|
| GBIF | the very box is not in the log | 7,070 | 10.1 [8.3, 14.8] | 16.7 [10.6, 25] |
|  | taxon only | 2,843 | 12.0 [10.2, 16.0] | above 2,000 |
|  | taxon and more | 3,785 | 11.9 [10.2, 17.7] | 25 [15.3, 38] |
|  | no taxon | 751 | above 2,000 | above 2,000 |
|  | nothing but the box was asked for | 1,815 | 10.8 [8.9, 15.9] | above 2,000 [459, above 2,000] |
| Stack Exchange | the very box is not in the log | 312 | 58 [18.6, above 500] | 8.2 [5.8, 40] |
|  | one attribute | 608 | 13.3 [6.4, 56] | 5.8 [3.3, 11.8] |
|  | two or more | 211 | 21 [below 1, above 500] | 59 [16.4, above 500] |
|  | more than the kind of post | 441 | 11.8 [below 1, 57] | 15.6 [8.6, 52] |

**Counts that were added after the tests of the plan (no verdicts; worth in logged queries)** (`after.csv`)

| Blocks arranged after | GBIF, 2026 | GBIF, a year earlier | Stack Exchange |
|---|---|---|---|
| best recipe with made-up sets: each of taxon, place and date (Stack Exchange: each of four attributes) with probability one half | 53 [39, 366] | 34 [28, 44] | 59 [31, 158] |
| the same, its setting chosen for the queries of the other year | 53 [35, 343] | 34 [27, 44] | – |
| the middle one of the 35 settings with made-up sets | 9.6 [8.2, 11.7] | 8.8 [7.8, 10.1] | – |
| best recipe if every made-up query limits one to four single attributes, drawn by chance | 8.4 [6.0, 11.9] | 7.0 [5.3, 9.3] | 57 [21, 125] |
| the same, its setting chosen for the queries of the other year | 8.4 [5.4, 11.9] | 7.0 [4.9, 9.4] | 2020: 64 [13.3, above 500]; 2019: 51 [12.1, 307] |
| best recipe with the same four attributes in every query, its setting chosen for the queries of the other year | 8.9 [7.1, 14.3] | 7.5 [6.5, 13.0] | 2020: 19.8 [below 1, 63]; 2019: 5.0 [below 1, 70] |
| the middle one of the 35 settings, the same four attributes in every query | below 1 [below 1, 1.83] | 1.60 [below 1, 2.26] | 2020: below 1; 2019: below 1 |
| best general order, chosen for the queries of the other year | 12.5 [4.3, 23] | 45 [32, 112] | 2020: 3.6 [below 1, 11.1]; 2019: 6.0 [below 1, 23] |
| the middle one of the 60 general orders | below 1 | 2.73 [below 1, 7.5] | 2020: below 1; 2019: below 1 |
| best recipe with the same four attributes in every query, ten draws of every workload in place of three | 10.6 [8.5, 13.2] | 8.9 [7.9, 11.1] | – |
| best recipe with the same four attributes in every query, blocks of 100,000 records | 15.9 [12.2, 24] | – | – |
| best general order, blocks of 100,000 records | 8.0 [5.5, 11.2] | – | – |
| filters of the manual, blocks of 100,000 records | 11.8 [9.5, 16.0] | – | – |
| best recipe with the same four attributes in every query, judged by the queries that ask for at most a tenth of the table | – | – | 5.5 [below 1, 113] |
| best recipe with made-up sets, judged by these queries | – | – | 65 [17.4, above 500] |
| best recipe with one to four single attributes, judged by these queries | – | – | 61 [16.2, above 500] |
| best general order, judged by these queries | – | – | 6.5 [below 1, 23] |

**The nine recipes with made-up sets: taxon, place and date each stand in a query with probability one half (Stack Exchange: each of the four attributes); best setting afterwards, three draws (added after the tests)** (`made_up_sets.csv`)

| Recipe | Best setting | GBIF, 2026 | Best setting | GBIF, a year earlier | Best setting | Stack Exchange |
|---|---|---|---|---|---|---|
| Gaussian clusters | 0.05 | 21 [17.0, 27] | 0.05 | 13.7 [10.8, 17.5] | 0.01 | below 1 |
| records as corners | 0.05 | 11.7 [9.9, 16.1] | 0.05 | 9.8 [8.8, 13.2] | 0.5 | 52 [17.9, 95] |
| nine tenths on records | 0.2 | 18.0 [15.1, 23] | 0.2 | 15.5 [13.4, 18.5] | 0.01 | below 1 |
| windows on records | 0.03 | 15.7 [12.9, 19.2] | 0.03 | 12.4 [9.9, 15.3] | 0.0001 | 53 [17.6, 104] |
| windows anywhere | 0.05 | 53 [39, 357] | 0.05 | 34 [28, 44] | 0.02 | below 1 |
| log-uniform sides | 10^-3 to 10^-1 | 10.5 [8.7, 15.2] | 10^-2 to 1 | 9.7 [8.2, 14.0] | 10^-4 to 10^-2 | below 1 [below 1, 6.8] |
| fixed volume | 0.01 | 28 [19.9, 48] | 0.01 | 22 [17.2, 28] | 1e-08 | 38 [11.4, 75] |
| fixed share of records | 0.0001 | 7.8 [6.4, 10.8] | 0.0001 | 7.6 [6.4, 9.5] | 0.0001 | 59 [31, 142] |
| random pairs | values of records | 5.1 [4.2, 6.1] | values of records | 4.8 [3.4, 5.7] | values of records | 33 [9.1, 67] |

**The nine recipes if every query limits one to four single attributes, drawn by chance, so that a longitude may stand there without its latitude; best setting afterwards, ten draws (added after the tests)** (`single_attributes.csv`)

| Recipe | Best setting | GBIF, 2026 | Best setting | GBIF, a year earlier | Best setting | Stack Exchange |
|---|---|---|---|---|---|---|
| Gaussian clusters | 0.05 | 6.0 [4.2, 8.3] | 0.05 | 4.5 [2.89, 6.4] | 0.01 | below 1 |
| records as corners | 0.5 | 3.5 [2.71, 5.0] | 0.5 | 3.5 [2.58, 5.2] | 0.5 | 48 [14.6, 89] |
| nine tenths on records | 0.2 | 3.0 [2.01, 4.9] | 0.2 | 3.8 [2.50, 5.4] | 0.01 | below 1 |
| windows on records | 0.03 | 1.29 [below 1, 2.49] | 0.03 | 1.75 [1.01, 2.52] | 0.0001 | 50 [15.7, 89] |
| windows anywhere | 0.02 | 8.4 [5.8, 11.8] | 0.02 | 7.0 [5.2, 9.2] | 0.05 | below 1 |
| log-uniform sides | 10^-4 to 1 | 2.18 [1.40, 3.4] | 10^-2 to 1 | 2.39 [1.54, 4.4] | 10^-4 to 10^-2 | below 1 [below 1, 2.48] |
| fixed volume | 0.01 | 2.66 [1.54, 3.9] | 0.01 | 2.87 [1.88, 4.7] | 1e-08 | 16.1 [3.8, 62] |
| fixed share of records | 1e-05 | below 1 [below 1, 1.19] | 1e-05 | below 1 [below 1, 1.07] | 1e-05 | 57 [21, 116] |
| random pairs | values of records | below 1 [below 1, 1.52] | values of records | below 1 [below 1, 1.05] | values of records | 37 [10.5, 73] |

**Where the recipes come from (our words)** (`literature.csv`)

| Name here | Work | Address | How it makes its queries |
|---|---|---|---|
| windows anywhere | Beckmann et al., R*-tree, SIGMOD 1990 | 10.1145/93597.98741 | centers uniform in the unit cube; area 1 to 0.001 percent of the space; ratio of the sides 0.25 to 2.25 |
| windows on records | Simatis, Bouros et al., Indexicon, 2026 | arXiv 2606.04676 | centers are a random sample of the records; every side a fixed share of its dimension (0.01, 0.1 or 1 percent) |
|  | Liu, Borovica-Gajic et al., benchmark of spatial indexes trained by reinforcement learning, 2025 | arXiv 2512.11161 | centers follow the distribution of the data, windows drawn around them |
| log-uniform sides | Yang and Cong, PLATON, PACMMOD 2023 | 10.1145/3626742 | if no workload is known: windows that follow the data, height and width from a log-uniform distribution; it is also tested on windows centered on the data |
| fixed volume | Qi et al., RSMI, PVLDB 2020 | 10.14778/3407790.3407829 | queries follow the distribution of the data; window size and ratio of the sides (0.25 to 4) are varied |
| records as corners | Liu et al., survey of learned multi-dimensional indexes, VLDB Journal 2025 | 10.1007/s00778-024-00893-6 | 100 random records are the lower corners, a random width is added in every dimension |
| nine tenths on records | Gao et al., LMSFC, PVLDB 2023 | 10.14778/3603581.3603598 (read as arXiv 2304.12635) | no workload comes with the data, so queries are made: 90 percent centered on records, 10 percent anywhere; widths uniform up to 5 percent of a dimension |
| Gaussian clusters | Li et al., PAW, ICDE 2022 | 10.1109/ICDE53745.2022.00014 | ten centers and a Gaussian mixture; largest range 10 percent of a dimension; later queries lie within a distance of earlier ones |
|  | Pai et al., Evaluating Learned Spatial Indexes, 2026 | arXiv 2606.19034 | Gaussian mixtures whose centers are drawn from the data |
| windows on records (with words) | Sheng et al., WISK, PACMMOD 2023 | 10.1145/3589332 | says that no public real workload exists; a random object is the center of a rectangle (four ways to draw it) |
| random pairs | Hellerstein et al., ICDT 1999 | 10.1007/3-540-49257-7_9 | choose at random among all queries that differ in their answer |
| (places people visit, not priced) | WaZI, 2023 | arXiv 2310.04268 | centers from check-ins of a social network, widened to a wanted share of the space |
| (private logs, not public) | Yang et al., Qd-tree, SIGMOD 2020 | 10.1145/3318464.3389770 | two logs of a company's error reports beside a benchmark |
| (one private log) | Nathan et al., Flood, SIGMOD 2020 | 10.1145/3318464.3380579 (read as arXiv 1912.01668) | real queries for the sales table of a company, made-up ones for other tables |
