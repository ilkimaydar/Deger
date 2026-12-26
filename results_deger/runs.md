# The runs
Google Colab, high-memory runtime without a graphics processor, 8 virtual processors, 51 GB of memory, Python 3.13. The commands run inside [`study/`](../study); `python run_deger_benchmarks.py --run NAME` starts one.

| name | minutes | what | command |
|---|---|---|---|
| requests | 82 | draws 35,463 requests of GBIF by number, at most eight a second, in two jobs (38 and 44 minutes); their boxes are stored in facts, so this is not needed again | `make_plans.py and requests_gbif.py need a list of numbers that is not published` |
| gbif main | 16 | first log, main year: all sources, three ways to learn a layout, 2,726 rows | `PYTHONPATH=. python study.py gbif sources plans/study_gbif.json out/gbif_main logged` |
| gbif before | 14 | the same one year earlier, with mixtures | `PYTHONPATH=. python study.py gbif sources+mixes plans/study_gbif.json out/gbif_before 'logged before'` |
| gbif mixtures | 10 | first log: logged queries beside a recipe, and the rivals | `PYTHONPATH=. python study.py gbif mixes plans/study_gbif.json out/gbif_mixes logged` |
| gbif more | 21 | other sizes of block and table, likeness, one example, recipes as users | `PYTHONPATH=. python study.py gbif scale+likeness+example plans/study_gbif.json out/more logged && PYTHONPATH=. python study.py gbif recipes plans/study_gbif.json out/users logged` |
| stack main | 52 | second log: all sources and mixtures (17 of the minutes waited for the download of the posts) | `PYTHONPATH=. python study.py stack sources+mixes plans/study_stack.json out/stack_main logged` |
| stack waiting | 32 | second log with the queries that wait for a value | `PYTHONPATH=. python study.py stack sources+mixes plans/study_stack.json out/stack_waiting 'logged with values'` |
| added | 71 | 100 and 10,000 made-up queries on both logs, likeness and other sizes on the second log | `PYTHONPATH=. python study.py gbif sources plans_after/gbif_100.json out/gbif_100 (and the other files of plans_after)` |
| seconds | 6 | 1,000 timed reads on two public object stores, alone on the machine | `PYTHONPATH=. python seconds.py gbif plans/study_gbif.json out/seconds` |
| second count | 32 | 57 layouts cut again by an independent engine and counted with numpy alone (8 and 24 minutes) | `PYTHONPATH=. python study.py gbif second plans/study_gbif.json out/again (after the main run; the plan names its folder)` |
| gbif sets | 17.3 | added after the tests: recipes with ten draws, with made-up sets and with single attributes, first log | `PYTHONPATH=. python study_reader.py gbif sources+second plans_reader/gbif_recipes.json out/recipes logged` |
| gbif coarse | 10.3 | added after the tests: blocks of a hundred thousand records, first log | `PYTHONPATH=. python study_reader.py gbif sources+second plans_reader/gbif_coarse.json out/coarse logged` |
| stack sets | 36.3 | added after the tests: made-up sets, single attributes and small answers, second log | `PYTHONPATH=. python study_reader.py stack sources+second plans_reader/stack_recipes.json out/stack logged` |
| sky queries | 46 | third log: every statement of 1,600 random slices of ten seconds, one question at a time; the boxes are stored in facts, so this is not needed again | `PYTHONPATH=. python requests_sky.py plans_sky/queries.json out/sky_queries.json.xz` |
| sky table | 477 | third log: ten million objects in 500 parts, one question at a time; the minutes are those of the last 283 parts, because the server left many questions unanswered | `RAW=raw PYTHONPATH=. python load_sky_gently.py plans_sky/study.json` |
| sky | 17 | third log: all sources, 2,788 rows, eight layouts cut again by the independent engine (after the table) | `RAW=raw PYTHONPATH=. python study_sky.py sky sources+second plans_sky/study.json out/study` |
