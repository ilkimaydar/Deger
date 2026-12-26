# Rehearsals of the study on development data
25 December 2026, before the seal. Four runs of the whole program; none of the queries used here takes part in the study. Their plans and outputs are not part of this repository.

| Run | Logged queries | Asked queries | Table |
|---|---|---|---|
| run 112 | GBIF requests of the trial, 2024 and 2025 | the same, 2026 (few pages of the public list) | 27 other files of the snapshot |
| run 117 | GBIF, 1 December 2022 to 28 May 2023: 3,200 numbers, 2,717 used | 29 May to 30 November 2023: 3,400 numbers, 3,108 used | the same as run 112 |
| run 113, 118 | Stack Exchange queries of 2014: 311 | 2015: 356 | posts of 2021 to 2023, dates moved onto 2008 to 2015 |

**What they showed (way B, data read, final program: run 117 and run 118).**
| | GBIF | Stack Exchange |
|---|---|---|
| default order; one, ten, a hundred logged queries | 293; 272, 189, 140 | 803.6; 803.2, 800.9, 790.5 |
| best layout without queries | 177.5 | 802.7 |
| best recipe that knows only the table | nine tenths on records, 1 percent: 162.9 | random pairs of values of records: 801.0 |
| its worth (H1) | 20 [17, 26] | 9 [2, 35] |
| best recipe over best layout without queries | 0.92 [0.89, 1.14] | 0.998 [0.997, 1.000] |
| real limits with made-up sets over real sets with made-up limits (H2) | 0.78 [0.69, 0.98] | 1.00 [0.99, 1.02] |
| mix over the real queries alone (H4b) | 0.86 [0.73, 0.96] | 1.03 [1.01, 1.04] |
| mix over widened queries; over moved shapes | 0.94 [0.83, 1.01]; 0.89 [0.82, 1.05] | 1.02 [1.01, 1.04]; 1.00 [0.98, 1.01] |
| error of the sum minus error of the larger (H4a) | -0.09 [-0.37, 0.21], three cases | no case |

**What follows for the design.**
1. The two logs will probably disagree on the mixes: the recipe of H4 is chosen on the first log and is worse than no query on the second. It stays, because the claim is about one fixed recipe that a user could take without looking at the log. Beside it, without a hypothesis, stands a second mix with the best recipe of the second log and half the weight (1,000 random pairs of values of records, weight 10).
2. On the second log queries matter little: a thousand made-up queries, a hundred logged ones and no query differ by two percent: 168 of the 356 asked queries limit nothing but the kind of post, and every layout must read these posts. Costs beyond the size of the answers are therefore printed beside the costs (added after these runs); no worth changes by this (P1).
3. 24 random sets per k leave H4a open, so the main line of each log gets 48 up to k = 100, and twelve seeds for the statistics of the log.
4. The number of blocks differs from 2,441 by at most two percent, with 1.01 trees per layout.
5. A flaw was found and repaired: equal numbers of blocks are not equal sizes.

**The sampler (run 117).** 6,944 questions in 870 seconds at eight a second, never told to slow down. 404 (no such download) for 317 numbers. 211,558 of 220,050 numbers of the older taxonomy found a place in the tree. Read once more, 307 of 350 development requests gave exactly the box of the trial, 37 a wider one (the new rule keeps taxa that the records lack), 6 none.
**Starts of the service (run 111, 115, 119).** 107 starts known; 357 of 365 days of the asked year and 358 of the logged year lie between two known numbers; 735,714 numbered downloads in the asked year against 736,048 in the monthly statistics of the service.
