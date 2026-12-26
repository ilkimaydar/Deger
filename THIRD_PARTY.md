# Data and ideas of others in this repository
| part | source | terms |
|---|---|---|
| `study/facts/requests_*.json.xz` | public answers of the download service of the Global Biodiversity Information Facility, https://www.gbif.org, reduced by us to boxes (taxon, place, date, month, uncertainty) with the week | GBIF asks to be named. **Changed by us:** filters turned into the smallest box around them, request number, minute and number of delivered records taken out |
| `study/results/sums/` | counts of ours: blocks and records that these requests, and queries of the collection SEDE, read under each layout | name GBIF.org (1 December 2026), GBIF occurrence download, https://doi.org/10.15468/dl.kbnnz3 |
| recipes in `deger/workloads.py` | written by us after the works in `results_deger/tables/literature.csv` | the ideas are theirs, the programs are ours |
| Hilbert curve in `deger/engine.py` and `study/worth/engine.cpp` | after J. Skilling, Programming the Hilbert curve, AIP Conference Proceedings 707, from page 381 | the idea is his, the program is ours |
| 100 queries in `study/facts/written.json` | written by the open model Qwen3 8B, https://huggingface.co/Qwen/Qwen3-8B-GGUF | Apache 2.0 (model) |

No record of GBIF, no post of Stack Overflow and no query text of a user is contained; the programs of the experiments fetch them from their public addresses. numpy, scipy, pyarrow and sqlglot are used and not contained.
