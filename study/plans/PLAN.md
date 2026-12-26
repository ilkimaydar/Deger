# Plan of the study, version 2
25 December 2026, after changes to the first version. Trials and rehearsals had used queries and files that the study does not use. Settings: the files `*.json` of this folder; frozen facts: `../facts/`; hashes: `CHECKSUMS.txt`.

**Question.** When a table layout is learned from made-up queries, how many logged queries would have led to an equally good layout for later users?

## 1. Measure
Records are boxes, a query limits some attributes by intervals, a block is read if its smallest box meets the query. A *way* turns queries W into a layout. **Cost c(W): the mean amount of data that later users read** (records in the blocks read, in blocks of mean size); numbers of blocks and of runs of neighboring blocks stand beside it. C(k) is the mean of c over random sets of k logged queries. **Worth of W: the smallest k with C(k) <= c(W)**, on the curve made falling (least squares), straight between tested k on a logarithmic axis; "below 1" and "above the largest k" are allowed.
- **One size of block.** Every layout has 2,441 blocks within two percent. The greedy tree cuts down to a least size (3/4 of the mean block); a part that no query cuts is divided into blocks of 4/3 of the least size. If the count misses, the least size is corrected.
- **P1, what nobody can avoid does not count.** If all costs are multiplied by one number, or if every layout pays an amount b(q) for a query, no worth changes. Another unit, such as runs or seconds, can change it, and a table shows by how much.
- **P2, worths add.** Let a layout depend on the queries through a weighted average, and let its cost be any increasing function g of the mean squared error of that average. If a source has a fixed error b and k fresh queries have the variance s²/k, the source is worth w = s²/b², its best total weight beside k real queries is w, and the mix costs as much as k + w real ones, whatever the shape of the curve. Proof: the error (k s² + W² b²)/(k + W)² is least at W = w, where it is s²/(k + w), and g keeps the order. (As a rate for classifiers: Hanneke and Kpotufe 2019; a law for the weight: Jain et al. 2024.) For layouts it is a hypothesis.

**Ways.** (A) The cheapest of 60 general orders for the workload. (B) Main way: cuts at the ends of the queries from the top down, where the data read fall most (greedy form of the Qd-tree), a Hilbert curve inside. (C) B with the order of A inside. The main attributes are the four that logged queries limit most often: taxon, longitude, latitude, date; kind of post, creation date, score, number of answers. Every recipe limits these four; this gift is said openly.

## 2. Data (public, no login; sealed until the hash)
| | GBIF (main) | Stack Exchange |
|---|---|---|
| Table | 27 files of the snapshot of 1 December 2026 (doi 10.15468/dl.kbnnz3), not those of another study of ours; 10 million records, six attributes | posts of Stack Overflow 2008 to 2020 (ClickHouse copy, CC BY-SA); 10 million, ten numeric attributes |
| Log | download requests, at random by number from the 107 known starts of the service (98 percent of the days), at most eight a second, slower if asked; boxes as in another study of ours, taxa that the records lack are placed by name; no user names; 4,212 requests that another study of ours had used stay out | SEDE, training file: 10,309 queries, chosen by its authors from more than 1.6 million logged ones for another purpose; the other two files were partly edited and stay out. Limits on ids are dropped |
| Asked | December 2025 to November 2026: 8,000 numbers | 2019, 2020: 819 usable queries |
| Logged | the twelve months before: 8,000 numbers | 2016 to 2018: 997 |
| Older | 1 to 2 years: 6,500; 3 to 5: 5,000; 8 to 9: 3,000; ten runs of 500 in a row | 2010 to 2013: 342 |
| Second line | all one year earlier; asked requests whose box was not logged | with the 219 and 335 queries that wait for a value (value of a random record) |

SEDE was counted by a stored program that printed counts only (`counts/`). Both periods hold more than 300 usable queries, so this log carries hypotheses.

## 3. What gets a price
0. *No queries:* the default order (Hilbert curve), the cheapest of the 60 orders on the asked queries, a k-d tree with cuts at the medians.
1. *Recipes that know only the table,* 1,000 queries, three seeds, 35 settings in all: windows around records with log-uniform sides (PLATON's proposal when no workload is known; the range of the sides is its setting); windows of a fixed share of the domain anywhere (R*-tree) or around records (Indexicon); fixed volume, varying shape (RSMI); records as lower corners (survey of Liu et al.); nine tenths on records (LMSFC); Gaussian clusters (WISK, PAW); random pairs of values (Hellerstein et al.); fixed share of the records. **Each recipe gets the setting that is best on the asked queries.** A recipe teaches something only if it beats the best layout without queries.
2. *Templates* from the ten filters with our attributes in the manual of the GBIF download service, values around random records; *100 queries of an open language model* (Qwen3 8B, fixed prompt with names and ranges only, `facts/written.json`).
3. *Statistics of the log:* sets and limits, each real or made up (four cells); real sets with real widths. Made-up sets: every group of main attributes limited with probability one half, at least one.
4. *Old requests:* 100, 300, 1,000; the first 100 and 300 usable ones of a run in a row.
5. *Mixes* of k = 5, 10, 20, 50, 100 logged queries with one fixed recipe, **windows around records with sides of 1 percent, 1,000 queries that weigh 20 together, for both logs and every k**. Rivals: the k queries alone; PAW's widening, best of 0.1, 1, 3, 10 percent; 1,000 queries made by moving the shapes of the k queries to random records. The mix gets no search and no knowledge of the logged half. Beside it, without a hypothesis: 1,000 random pairs of values of records that weigh 10.

## 4. Hypotheses (way B, data read)
Held: the 95 percent interval lies on the claimed side and the p-value after Holm (12 tests) is at most 0.05. Refuted: the same on the other side. Else open.
| | Claim | Held, then it says | Refuted | Open |
|---|---|---|---|---|
| **H1** main, each log | The best recipe that knows only the table is worth at most 50 fresh queries | "A thousand made-up queries are worth about w logged ones" | "Here making queries up replaces w logged ones, a fair substitute" | "More or less than fifty: not decided" |
| **H2** what is missing, each log | Real limits with made-up sets cost less than real sets with made-up limits in their best setting (ratio below 1) | "Made-up queries miss where users draw their limits, more than which attributes they combine" | "Which attributes go together matters more than where the limits lie" | "Sets and limits matter about equally" |
| **H3** age, GBIF | 1,000 requests that are three to five years old cost at least five percent more than 1,000 of the last year (ratio above 1.05) | "Logs age: ... percent more data read" | "Logs hardly age within five years" | "Whether age costs more than five percent stays open" |
| **H4** worths add | (a) k + w predicts the worth of a mix better than the larger of k and w; both logs, cases where the smaller is at least a third of the larger; mean absolute log error, difference below 0. (b) For k = 5, 10, 20 the mix costs less than each rival (ratio below 1), each log | (a) "Worths add" (b) "Beside a short log, made-up queries with a small total weight save ... percent" | (a) "A mix is only as good as its better half" (b) "... is the better advice" | (a) "The sum stays a rule of thumb" (b) "No clear difference from ..." |

**Secondary, no verdict:** ways A and C; the year before; the H4 recipe in runs, in seconds, with four times as many blocks, with 2.5 million records; classes of queries; made-up sets over all groups of attributes; recipes as users of each other (supplement); rank correlation of three scores of likeness (frequencies of attributes, answer sizes, a classifier) with the worth, among sources that contain nothing from the log.
**If the logs disagree** on H1, item 3 has to explain it, and the advice is to measure. If H1 is refuted on both, the advice is that people may make up their queries, with the name of the recipe. If H4 fails, the law goes and the experiment stays.

## 5. Statistics
Curve: k = 1, 2, 3, 5, 10, 20, 30, 50, 100 (48 random sets each, 24 in the second lines), 200, 300 (24), 500, 1,000, 2,000 (12), while k stays at or below 55 percent of the log (Stack Exchange: up to 500). Seeds: 3 for a recipe, 12 for statistics of the log, 48 random sets for a mix (24). Interval: percentiles of 2,000 resamples of calendar weeks (GBIF) or months (Stack Exchange) of the asked queries, of the random sets and of the seeds; the best setting is chosen anew in every resample; ratios are paired. All recipes and settings are printed. Main numbers are counted once more by an independent program.
**Time:** a block stands for 100 kB of a public file, 270 to a file; neighbors are read together, 16 connections, two copies of the bucket, 100 asked requests, five layouts, random order, alone on the machine. Seconds are fitted to requests and pieces; worths in seconds come from the fit.

## 6. Runs (one processor machine, 8 threads), in this order
| Job | Content | Hours | Memory |
|---|---|---|---|
| D1a, D1b | GBIF requests: asked and logged; the rest | 0.7, 0.8 (light) | 6 GB |
| E1a, E1b | GBIF, ways A, B, C: main year, all sources; the year before, sources and mixes | 0.7, 0.6 | 13 GB |
| E2a, E2b | Stack Exchange, sources and mixes: main line; with waiting queries | 0.6, 0.4 | 13 GB |
| E3 | GBIF, main year, mixes and rivals | 0.5 | 13 GB |
| E4 | scale, likeness, example, recipes as users | 0.6 | 15 GB |
| E5 | seconds, alone | 0.8 | 12 GB |
| R | second count; notebook | 0.6 | 13 GB |

## 7. Eight changes to the first version
| Change | Taken over |
|---|---|
| 1 one size of block, trial repeated | yes, with one repair. Trial: 20 [15, 24] in blocks, 22 [16, 27] in data read. But equal numbers are not equal sizes: on development data of the second log the best recipe seemed worth more than 100 logged queries in blocks and 4 [2, 34] in data read, because made-up queries fill the half of the table that most people read with larger blocks. So parts without a cut get blocks of mean size, and the main cost is the data read |
| 2 layouts without queries first | yes; in the trial the best of 60 orders costs as much as the best recipe |
| 4 H2 with the missing cell | yes; "every group" means the groups of the four main attributes, as for the recipes (trial: 0.87 [0.79, 0.96]). With month and uncertainty as further groups, which users hardly limit, the ratio was 1.32 [1.19, 1.48]; both are printed |
| 3, 5, 6, 7, 8 | yes, as written; H5 and H6 became tables, the claims were written down beside the plan |

## 8. Threats
Two public logs; users of a company's dashboard may differ. A box is not the polygon or the list that a user sent. Old requests name taxa in an older taxonomy and are placed by name. The number depends on the way, so all ways are printed. The ways are our own implementations, checked against plain loops. SkyServer (design 1) is dropped: its windows are so small that every order reads about one block.
