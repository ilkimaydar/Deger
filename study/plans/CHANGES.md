# Changes after the seal of 2026-12-25T14:08:52Z
The design, the plans, the frozen facts and all programs that draw requests, learn layouts and count costs are unchanged; every job checks their sums before it starts (`sealed.txt`).

| When (UTC) | File | What | Does a number change? |
|---|---|---|---|
| 14:11, before any result was back | `evaluate.py` | the table of the three scores of likeness listed the names of all sources, also of those that the evaluation leaves out (fewer than 50 queries for the classifier); now only the names that belong to the numbers | no |
| same | `tables.py`, `collect_numbers.py` | additional tables: seconds, second mix, likeness | no |
| same | `recount.py` (new) | second evaluation of the main numbers by other code; on the rehearsals all 24 observed values agree | no |
| 14:12 to 14:15, before any result was back | `figures/fig3` to `fig6`, `style.py`; `fig7_units.py`, `fig8_users.py`, `figS2_likeness.py` (new, the last two at 15:50) | look only: labels that overlapped, colors that color-blind readers cannot tell apart, clearer panels; the same columns of the same tables are drawn | no |
| 14:29 to 14:55 | `expected.py`, `describe.py`, `README.md`, `requirements.txt` (new) | stored costs for the notebook; description of the logs (which attributes are limited, how often a box returns); no part of a hypothesis | no |
| 15:11, before any result was back | `make_plans_after.py`, `plans_after/`, `more_queries.py` (new) | **an added question without a hypothesis:** do 10,000 made-up queries help more than 1,000, and 100 less? All 35 settings of the recipes, first seed, both logs. It has to be called an addition | adds a table |
| 16:17, found in the log of run 123 | `plans_after/stack_mixes_with_values.json` (new) | **a gap in the sealed plan:** it asked for mixtures of the pool "logged before", which exists only in the first log, so the second line of the second log came back without mixtures. They are run afterwards with this one entry corrected (24 random sets, as the design says). Secondary line, no hypothesis | adds five rows |
| 17:08 and 17:33, **after** the results of the first log were known | `explain.py` (new) | tables that explain H2 and H3 by kinds of requests, and what an unlucky setting is worth; they have to be called explanations found afterwards | adds three tables |
| 18:57, after the main run of the second log | the same plan file | the list for the second count wrote one setting without its brackets, so three of 29 layouts would not have been found; corrected in the added plan | no |
| 17:42 to 20:02, after results were known | `explain.py`, `collect_numbers.py`, `figures/fig2`, `fig4`, `fig6`, `fig8`, `../code/write_results.py` | paired ratios of costs (`pairs.csv`); more keys in `numbers.json`; figure 2 shows the interval of the test and not that of the price list (two sets of random numbers, 1.05 to 57.8 against below 1 to 58.8); figure 6 shows the planned second mixture too; figure 8 sets people beside made-up users | adds rows, changes none |
| 18:20 and 19:47 | one-click notebook | `make_notebook.py` now packs the whole package; with `expected.py` it is ready, but the notebook has **not** been run (no further runs were wanted) | no |

The sealed versions of `evaluate.py`, `tables.py` and `collect_numbers.py` are kept by us (their sums equal the seal). Slip: the sealed versions of the figure scripts 2, 4, 5 and 6 were overwritten and not kept (script 2 added to this list at 23:57 of 25 December).

**What the runs did besides the plan.** run 122 and run 128 were stopped by the operator of the machine for more urgent work and started again from the beginning; nothing of the stopped runs was read. The jobs were cut as in Section 6 of the design; all took less time than expected.
**Which numbers rest on something added after the seal:** the table of 100, 1,000 and 10,000 made-up queries (added before any result was back); the mixtures of the second line of the second log (a gap in the plan); `classes.csv`, `age.csv` by kinds of requests, `blind.csv` (explanations found afterwards). No hypothesis, no outcome and no interval of a hypothesis rests on them.

**Added after the tests (25 December, from 22:35Z on).** All of this was planned after the results of the main study were known. Nothing sealed was changed; the sealed tests, their outcomes and their intervals stay.
| When (UTC) | File | What | Does a number of the main study change? |
|---|---|---|---|
| 22:35, hashed before the first of these counts | `PLAN_AFTER_READER.md`, `worth/varied.py`, `study_reader.py`, `make_plans_reader.py`, `plans_reader/`, `evaluate_reader.py`, `recount_reader.py`, three tests | counts C1 to C5, added after the tests: varying sets of attributes, no hindsight, ten draws, coarse blocks, later queries with small answers; intervals, no verdicts | no |

