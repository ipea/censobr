# Session Log — 2026-12-25 — Python version of censobr

**Goal:** carry out the approved plan, [`2026-12-24_python-package.md`](../plans/2026-12-24_python-package.md),
one phase at a time, with a report after each phase.

## Approach

- R is the source. One R script exports functions, help text, labels, years and messages to Python, and CI
  fails when they differ.
- Python goes into `main`. rOpenSci reviews the frozen `ropensci-software-review` branch.
- The maintainer asked for Opus 5.6 at extra effort for the implementation.

## Files touched

- `quality_reports/plans/2026-12-24_python-package.md` — the approved plan, under its dated name
- `quality_reports/session_logs/2026-12-25_python-package.md` — this log
- `quality_reports/ropensci/2026-12-25_python-wording-draft.md` — draft texts for the contributing guide and the
  rOpenSci inquiry

## Decisions / corrections

- 2026-12-24: the maintainer chose the folders, the DuckDB relation, `showProgress`, compatible caches, and R
  as the source of the labels.
- 2026-12-24: five independent reviews in two rounds (Python engineer, R and rOpenSci maintainer, project
  lead, builder, census researcher). Every serious finding was checked before it changed the plan.
- 2026-12-25: plan approved, with its six proposed defaults.
- 2026-12-25: the maintainer asked whether the work happens on a separate branch. Yes: one new branch per phase,
  made from `main`, which he merges by pull request.
- 2026-12-25: DuckDB tests repeated on 2.0.1 (pandas 3.1.2, polars 2.2.0, Python 3.11.9), on the public 2022
  files. Results that matter for the code:
  - Using a result by variable name works at module level and inside a function, but not inside a list
    comprehension or a nested function that does not mention the variable outside the SQL text.
  - Opening each result on its own `duckdb.cursor()` would avoid the thread and unread-result errors, but
    `pop.join(households)` then fails with "Cannot combine LEFT and RIGHT relations of different connections!".
    So results stay on the default connection.
  - Relations no longer have `fetchone()`, `fetchmany()` or `execute()`; `fetchall()` works.
  - `sum()` of whole numbers reaches pandas as `float64`, unless it is cast to `BIGINT`.
  - A corrupted or cut file gives `InvalidInputException`, a missing one `IOException`, a closed connection
    `ConnectionException`.
- 2026-12-25: the draft inquiry says "The API has not changed", but NEWS on the same branch lists two breaking
  changes. The draft wording corrects it.

## Open questions / blockers

- PR #93 is still open. Phase 1 starts after it is merged (default 1).
- The maintainer has to decide on four problems found in the R package before the review branch is frozen.

## Status

In progress: phase 0.

## Phase 1 (2026-12-25)

- The maintainer said: "Implement the python plan. Remind me of the these r issues later". Phase 1 therefore started
  before PR #93 is merged, on the branch `python-phase-1`, made from `ropensci-software-review` (8b2270d) and not from
  `main`, so that the export reads the newest R code. Its pull request to `main` should wait for PR #93.
- **Reminder owed:** the four R problems, the rOpenSci wording, and "The API has not changed" in the draft inquiry.
- The export uses stubs for arrow and checkmate, so it needs only dplyr, jsonlite and yaml.
- Export refuses conditions such as `x > 5`, because `labels.csv` cannot hold them.
- The R help of `read_households()` and `read_families()` mentions `merge_households`, which they do not have.
  Python drops the sentence. Worth correcting in R.

## Phase 2 (2026-12-25)

- Built: messages, checks, cache, download, opening files, `censobr.options`. The three cache functions work.
- Correction to the plan: with DuckDB 2.0.1, a half-read `duckdb.execute()` does not stop a file from being opened.
  The error comes when rows are read. `_open.reading()` therefore also has to wrap `as_data_frame=True` in phase 3.
- Race found by a test on Windows: a second download replaced a file that the first process was reading. With
  `cache=True`, the file that is already there is now kept.
- Checked: 79 tests on Windows (3.11, 3.15, oldest dependencies), 77 and 2 skipped on Linux (3.12). R and Python
  used one cache folder with real files from release v1.0.0. macOS runs only in CI.

## Phase 3 (2026-12-25)

- Built: the six readers, labels as SQL, the household merge, `tests/real_columns.csv` (42 files, 13,349 columns).
- `r_parity`: 103 calls give the same data, types, messages and errors in R and Python. Two wrong merge keys, put in
  on purpose, were caught.
- Corrected by the comparison: in the Sim/Não variables of 2000 and 2010, a missing value stays missing in R. My
  first version labelled it "Não".
- R finding: the 1960 labels cover `censobr_source`, `censobr_urban`, `censobr_diag_households` and
  `censobr_diag_persons`, which are not in the v1.0.0 files. Those labels are never used.
- `helpers/compare_real_files.py` counts the full real files in both languages. Run it before each release.
- Real files (data release v1.0.0): 7,705 counts of rows and labels, with and without the merge, are the same in R and
  Python. The population totals of 1970 to 2010 match the published ones.

## Phase 4 (2026-12-25)

- Built: the documentation functions, `import_microdata22()`, README, `python-publish-pypi.yaml`. Version 0.1.0a1, not
  published. All 13 functions have code.
- `r_parity`: 156 calls are the same. R reads the 2022 files imported in Python, and the reverse.
- Import: one table at a time, columns found by name, 4 threads (1.4 GB for 3 million made-up rows; 12 threads took 4 GB).
  Errors give the column and line only, never the values. A test found that DuckDB's own error shows a whole record.
- Not tested: the real IBGE zip.
- R finding: the DOI link of the Paper badge in `README.md` ends in `006x`; the DOI ends in `006`.

## Phase 5 (2026-12-25)

- Built: `vignettes/articles/python.qmd`, Python menu, `python-article.yaml` (own file instead of a job in
  `python-parity.yaml`, so that a weekly run does not repeat the R comparison), Quarto in `pkgdown.yaml`.
- `test_article.py` runs every Python block and compares the numbers with R.
- Corrected: the first example of missing labels used `M0703`, which marks imputed values and has none missing. It
  now uses `V0207`, where pandas would lose 23,863 deaths.
- Left for the first PyPI version: badges and a Python section in the root `README.md`.
- Not done yet: the page is not online and no workflow has run, because nothing was pushed.

## `output` replaces `as_data_frame` in Python (2026-12-27)

- Asked by the maintainer: `output` is `"duckdb"` (default), `"polars"` or `"pandas"`. R keeps `as_data_frame`.
  Precedent: `output` in geobr, in both languages.
- Chosen here: `"polars"` gives a `LazyFrame`, not a `DataFrame`, so it also works with data larger than memory.
- `relation.pl(lazy=True)` was rejected. With polars 2.2, joining two results fails and leaves DuckDB's connection
  blocked. `_polars.py` reads the files with polars, so pyarrow is no longer needed.
- `r_parity` now also compares every polars result with R. It caught a mistake in the polars merge.
- Then `output="arrow"` was asked for. It is a pyarrow Table, in memory, as in geocodebr and geobr: a pyarrow Dataset
  cannot hold the labels and the household merge. Labels are dictionary columns. Optional: `censobr[arrow]`.
- Corrected by the maintainer: `output="arrow"` gives a Table only when labels are asked for, and a Dataset otherwise.
  `columns` is kept lazy with `Dataset.replace_schema()`. The household merge gives a Dataset in memory, because
  pyarrow has no lazy merge.

## Old releases are deleted after the download (2026-12-28)

- Asked by the maintainer, in both languages: files of older data releases are deleted only after a download or an
  import succeeds. Before, a failed download left the user with neither the old files nor the new ones.
- The R change is in the branch `fix-cache-before-review`. When it is merged here, the `r:` text of this rule in
  `python_side.yml` has to be updated to match the new help of R.

## `main` merged after PR #93 (2026-12-28)

- The Python code, texts, `python_side.yml` and `PARITY.md` now follow the R cache fixes. As in R, only folders named
  exactly `data_release_v<x.y.z>` belong to censobr, and the message about files still open names them.
- Chosen here: Python does not list or delete the files that R versions 0.3.0 to 0.5.0 saved directly in the cache
  folder. Python never saved files there. It is in `PARITY.md` and in the help of `censobr_cache()`.
- The unused 1960 labels are gone from `labels.csv`, as in R.
