# Data sources, checksums and terms

| data | source | what is fetched | terms |
|---|---|---|---|
| GBIF records | GBIF.org (1 December 2026) GBIF Occurrence Download, https://doi.org/10.15468/dl.kbnnz3, in the public bucket `gbif-open-data-us-east-1`, prefix `occurrence/2026-12-01/occurrence.parquet/` | 27 of 10,139 files, listed in `facts/files.json`; ten million records | each record CC0, CC BY or CC BY-NC, as its field `license` says; cite the DOI |
| GBIF requests | public answers of the download service, `https://api.gbif.org/v1/occurrence/download/` and a number | 35,463 numbers drawn at random or in a row, at most eight a second; 32,354 usable requests, stored here as boxes without number | facts from a public service; name GBIF |
| Stack Overflow posts, 2008 to 2020 | public copy of ClickHouse, `https://datasets-documentation.s3.eu-west-3.amazonaws.com/stackoverflow/parquet/posts/` | 13 yearly files; ten million posts, ten numeric columns | CC BY-SA |
| Queries of the Stack Exchange Data Explorer | the collection SEDE, M. Hazoom, V. Malik and B. Bogin, 2021, https://doi.org/10.18653/v1/2021.nlp4prog-1.9 | the training file; its address and SHA-256 stand in `plans/study_stack.json` | repository under Apache 2.0 |
| Sky objects | photometric catalog of the Sloan Digital Sky Survey, from its public service SkyServer, `https://skyserver.sdss.org/dr18/SkyServerWS/SearchTools/SqlSearch` | a random sample in 500 parts of the sky, ten million primary objects with 17 attributes; the questions are made by `worth/sky_data.py`, the SHA-256 of the table stands in `results/sums/sky/rows.json` | public without an account; print the acknowledgment in `../THIRD_PARTY.md` |
| Queries of SkyServer | its public log, `https://skyserver.sdss.org/log/en/traffic/x_sql.asp` | every statement of 1,600 random slices of ten seconds, half of them from December 2024 to November 2025, half from the year after; 15,121 boxes, stored here without time and tool | the same |
| 100 queries of a language model | Qwen3 8B, https://huggingface.co/Qwen/Qwen3-8B-GGUF, quantized to four bits | stored in `facts/written.json` with the questions that were asked | Apache 2.0 |

**What of it is in this repository.** No record, no post, no sky object and no text of a query: boxes of GBIF requests by week, boxes of SkyServer queries by year, queries of the language model, and counts of what each layout reads.
