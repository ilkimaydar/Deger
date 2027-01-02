# Plan of the checks added after the results (written 2027-01-01T14:46Z, before any of them was run)

This is a cleaned copy of the plan written before the runs: names of working steps, paths of our machines and remarks about a manuscript are replaced or left out. The checks, the variants and the reading rules are unchanged. What was changed after the first run is listed at the end.

Status of every analysis here: planned after all results of the study and of the third log were known. No verdict of the
sealed plan changes. No interval of a sealed test changes. These are checks, added after the results.

## Data
Stored sums per layout and week (month on Stack Exchange) of this repository (study/results/sums, commit 6a79ecf).
SHA-256 of every file used: study/results/checks/INPUTS_SHA256.txt. No new layout is learned and no data are downloaded.
Programs: study/robust.py, study/draw_count.py.

## R0. Reproduction
Run the sealed evaluate.py on the stored sums and compare every number of its results.json with the stored
study/results/results.json. For: every compared value equal. Against: any difference (then nothing below is used before
the difference is explained).

## R1. Does the number depend on the estimator?
Sources: best recipe (setting chosen anew in every resample), best general order, manual's attribute sets, language model.
Logs: GBIF main year, GBIF one year earlier, Stack Exchange, SkyServer (main line).
Variants, one change at a time against the estimator of the study:
  E1 crossing interpolated linearly in k instead of in log k
  E2 no monotone fit (first crossing of the measured means)
  E3 C(k) = median over the random samples of k logged queries instead of their mean
  E4 power law C(k) = a + b k^-g fitted by least squares to the measured means
  B1 circular block bootstrap of 4 consecutive weeks (3 months on Stack Exchange)
  B2 circular block bootstrap of 13 consecutive weeks (6 months)
Reading rule: on GBIF the claim "at most 50" counts as not depending on the estimator if the upper end of the interval of
the best recipe stays below 50 under every variant. Any variant that crosses 50 is printed and the claim is narrowed.

## R2. Reliability worth (one sample, not the mean)
For p = 0.5 and 0.9: the smallest number k of logged queries at which a share of at least p of the random samples of k
queries leads to a layout that costs no more than the source. Share made non-decreasing in k, interpolated on log k.
Sources and logs as in R1. Interval: the resamples of the weeks. Report whatever comes out; the sample counts per k
(48, 24, 12) limit the resolution and this is said where the numbers are given.

## R3. Is the number stable within a year?
Worth of the best recipe and the best order in each quarter of the later period (13 weeks; 6 months on Stack Exchange),
once with the setting chosen within the quarter and once with the setting chosen on the whole year. Interval by resampling
the weeks of the quarter. Reading rule: report every quarter; the word "stable" may be used only if all point values of GBIF
stay below 50.

## R4. Setting chosen without hindsight inside the later period
Choose the recipe setting (and the order) on weeks 1-26, price it on weeks 27-52, and the reverse; the same with odd and
even weeks (halves of 12 months on Stack Exchange). Report the held-out worth beside the worth with hindsight.

## R5. What does pricing cost?
(a) From the stored run records: layouts learned, seconds, peak memory. (b) Budget: worth of the best recipe from r = 3, 6,
12 or all random samples per k and from the coarse grid {1, 3, 10, 30, 100, 300, 1000} against the full grid; 500 random
subsets each; report the 2.5 to 97.5 percent range of the point value. Rule: a budget is called sufficient if 95 percent of
the subsets give a value within a factor of 1.5 of the full one.

## R6. Known-answer test of the estimator
A workload that IS a sample of m logged queries has worth m. At every tested k = m in {3, 5, 10, 20, 30, 50, 100}: split
the random samples of every k at random into two halves (200 splits); build the curve from half A; the source is the mean
cost of half B at m (and, separately, one single sample of half B). Report the median and the middle 95 percent of the
estimated worth. For: median within a factor of 1.25 of m on GBIF for every m. Against: otherwise, and it is then said
where the unit is not recovered.

## Not a result of this plan
The denominator of "share of drawn requests that give a usable box" (the result file of the run that drew and read the
requests is not held any more) is counted again from the sealed plan (seed, windows, borders) and the frozen leave-out list with the drawing code of the
package. Check: the total must equal the 15,973 requests that were logged during that run, and the usable counts must equal the
frozen list (7,379 and 7,595).

## Changes after the first run (noted after the runs)

1. 2027-01-01T16:05Z, after the results of the first run were seen. robust.py drew its resamples in another order of random
numbers than the evaluation program of the study, so that its row "E0 paper" gave the study's point values (GBIF 9.986) with
interval ends a little different (8.06 and 14.56 against 8.14 and 14.67). R1 and R2 are run again with robust_sealed_draws.py,
which builds each study as evaluate.py does, so that E0 is the study's number and every variant differs from it in one thing.
The variants, the reading rules and the data are unchanged. The first results stay in results/checks/; the numbers to quote for
R1 and R2 are those of results/checks_sealed_draws/. R3 to R6 are not affected and stand in results/checks/.
2. 2027-01-01T17:24Z, after the second run. The evaluation program computes the first test (10.0 [8.1, 14.7]) with its own
order of draws (best recipe first, then the curve), which differs from the order of its price list; the second run had used the
order of the price list for the best recipe (interval 8.09 to 14.71 instead of 8.14 to 14.67; the third log and the best general
order already matched). robust_sealed_draws.py now builds the study of the first test for the best recipe. Variants and reading
rules unchanged.
