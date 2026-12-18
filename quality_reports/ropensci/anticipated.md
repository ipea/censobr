# Anticipated reviewer questions: prepared answers

**Status:** DRAFT 2026-12-16. Grows during Phase 2, used in the Phase 3 inquiry, the Phase 5 submission and Phase 6.

---

## 1. Test coverage reported by pkgcheck vs Codecov

**Update 2026-12-17:** the pkgcheck Action (run 49944592528, commit `4ffa46f`) runs the tests with network access and reports **99.1% coverage**, in line with Codecov. The low CRAN-mode figure below only matters if the bot's environment cannot reach GitHub Releases. Keep the draft text in reserve for that case; the inquiry now mentions it in one paragraph only.

**Decision (maintainer, 2026-12-16):** justify the gap. No offline fixtures.

**Facts, measured locally on the `ropensci-software-review` branch, commit `3398ddf`:**

- Data release v1.0.0 (checked 2026-12-16 via the GitHub API): 42 Parquet files, 6.49 GB in total; 17 over 100 MB, 5 over 500 MB; largest `2010_population_v1.0.0.parquet`, 822 MB.

| Mode | Coverage | Notes |
|---|---|---|
| CRAN mode (`NOT_CRAN` unset/false) | **3.76%** (256 of 6,802 lines) | Every test that downloads data is skipped |
| CRAN mode, excluding `add_labels_*.R` | 20.6% | The labellers are 5,558 lines, 81.7% of all lines |
| Full mode (`NOT_CRAN=true`) | **99.07%** | Codecov, `test-coverage.yaml` on `main` |

**Draft text for the submission's "pkgcheck items" field:**

> censobr is a data-access package: nearly all of its code (download, caching, Arrow/DuckDB
> reading, and the value labellers, which make up about 82% of the lines) acts on census
> files downloaded from GitHub Releases. The tests exercise that code on the real data, so they
> need a network connection and are skipped on CRAN with `skip_on_cran()` and `skip_if_offline()`.
> Running them on CRAN would not be viable. The current data release has 42 files totalling
> about 6.5 GB, and many are large: 17 files are over 100 MB, 5 are over 500 MB, and the
> largest (the 2010 population microdata) is 822 MB. Downloading and reading them would far
> exceed the few minutes CRAN allows for a package check, and CRAN policy asks packages not to
> download large amounts of data during checks.
> If pkgcheck runs the suite in CRAN mode, it reports low coverage (about 4% locally). With
> `NOT_CRAN=true` the same suite covers 99% of the code (Codecov:
> https://app.codecov.io/gh/ipea/censobr). Our CI runs these network tests on every push, in a
> dedicated `NOT_CRAN=true` R-CMD-check job and in the test-coverage workflow.
>
> Download failures are tested offline with httr2's mocked responses
> (`tests/testthat/test_zz_graceful_failure.R`), and the internal helpers have offline tests
> (`tests/testthat/test_internal_helpers.R`). We chose not to ship fixture copies of census
> records with the package. We are happy to discuss adding small offline fixtures if reviewers
> think they would add value.

**Checked:** the pkgcheck Action reports 99.1% (run 49944592528). "About 4% locally" refers to CRAN mode only and stays as is.

---

## 2. Deferred items (from plan Phase 2, "Deferred to review feedback")

These are design choices a reviewer may question. We have not changed them before submission,
because each would alter the user-facing interface of a package that is already on CRAN. For
each one: the likely question, how censobr behaves today (checked against the code on
`ropensci-software-review`, 2026-12-16), why we kept it, and what we would do if reviewers ask.

### 2.1 A package-wide `censobr.verbose` option

**Likely question:** users must pass `verbose = FALSE` to every call; why no global option?

**Today:** the exported functions take a `verbose = TRUE` argument. The two options censobr reads are
`censobr.keep_old_cache` and `censobr.useragent`, documented in `?censobr`. The documentation
functions open a file only when `verbose = TRUE` *and* `interactive()`; otherwise they return
the path invisibly (`R/data_dictionary.R`, `R/docs_questionnaire.R`,
`R/docs_interview_manual.R`).

**Draft answer:**

> We agree this would be convenient. It is not a one-line change in censobr, because `verbose`
> also decides whether the documentation functions open the downloaded file. A global option
> would therefore change what those functions do, not only what they print. If reviewers think
> it is worthwhile, we would add `verbose = getOption("censobr.verbose", TRUE)` as the default
> in all exported functions, document it in `?censobr`, and keep the per-call argument.

**Effort if requested:** small. One default per exported function, the shared `verbose` roxygen template, a NEWS entry.

### 2.2 `showProgress` is camelCase

**Likely question:** the rOpenSci guide recommends snake_case arguments
(`show_progress`).

**Today:** `showProgress` appears in all six `read_*()` functions and the three documentation
functions. The name follows the convention of the sibling package geobr, which censobr users
often use together, and has been in the public API since the first CRAN release.

**Draft answer:**

> Renaming would break existing user code for a cosmetic gain, and censobr deliberately shares
> this argument name with geobr. If reviewers prefer, we would add `show_progress` and keep
> `showProgress` as a deprecated alias for at least one release, using
> `lifecycle::deprecate_warn()`, so no existing script breaks without warning.

**Effort if requested:** moderate. Nine functions, a shared roxygen template, deprecation tests,
and adding `lifecycle` to Imports.

### 2.3 Size of the value labellers

**Likely question:** `R/add_labels_population.R` is 5,677 lines; goodpractice also flags the
`add_labels_*` functions as too long. Could the labels be data rather than code?

**Today:** the five labellers total 8,424 lines (population 5,677; households 1,882;
families 387; emigration 253; mortality 225). Each is a sequence of `dplyr::case_when()`
recodes, guarded per variable, applied lazily to the Arrow Dataset so labelling does not pull
the data into memory.

**Draft answer:**

> The labellers are long because the censuses have many categorical variables, not because the
> logic is complex: each block maps codes to the labels in IBGE's data dictionary. We kept them
> as code so that each label can be read next to the variable it belongs to and checked against
> the dictionary, which is how we audited them (see `DESIGN.md`). Moving them into lookup tables
> joined lazily on the Arrow Dataset is a reasonable alternative, and we would consider it as a
> separate refactor, with tests that the labelled output is unchanged.

**Note:** the labellers are also why CRAN-mode coverage is low (§1). They account for most of
the lines and can only be tested on downloaded data.

### 2.4 `import_microdata22()` vs `read_*()` naming

**Likely question:** why a different verb?

**Today:** `import_microdata22()` reads the zip file a user obtained from IBGE under the
controlled-access agreement, converts it to Parquet, and stores it in the censobr cache. It
returns `invisible(NULL)`. The `read_*()` functions then use that file automatically for 2022
(`open_censobr_data()` in `R/utils.R` checks for the controlled-access file first, and falls
back to the public sample with a warning).

**Draft answer:**

> The verb is different on purpose. `read_*()` functions return data and can be called many
> times. `import_microdata22()` is a one-off setup step with a side effect (it writes a file
> to the cache) and returns nothing. After it runs, users go on reading the 2022 data with the
> same `read_*()` functions they use for every other census. We think a distinct name makes that
> difference clear.

### 2.5 Failed downloads return `invisible(NULL)` instead of an error

**Likely question:** a failure that returns `NULL` can go unnoticed in a script; why not an
error, or at least a classed condition?

**Today:** `download_file()` (`R/utils.R`) retries up to three times, then, on an HTTP error,
a network error, or an incomplete file, deletes the partial file, prints a `cli_alert_danger()`
message saying what went wrong, and returns `invisible(NULL)`. The `read_*()` functions pass
the `NULL` on. This follows CRAN's policy that packages using internet resources should fail
gracefully with an informative message rather than error, so that checks do not fail when the
server is unreachable. It is tested offline with mocked responses
(`tests/testthat/test_zz_graceful_failure.R`).

**Draft answer:**

> This is a deliberate choice to comply with CRAN's policy for packages that use internet
> resources. We see the downside: in a pipeline, a `NULL` may surface later as a confusing
> error. If reviewers prefer, we could signal the failure as a classed warning (for example
> `censobr_download_failed`) in addition to the message, so users can catch it with
> `tryCatch()` or turn it into an error, without changing the `NULL` return that CRAN relies on.

**Effort if requested:** small. One helper, tests for the class.

### 2.6 No integrity check on cache hits

**Likely question:** a cached file is reused without checking it; what if it is corrupt?

**Today:** on download, censobr compares the file size with the server's `content-length` when
the response is not compressed, and rejects files under 5 kB. On a cache hit the file is
reused without a check. If Arrow cannot open it, `arrow_open_dataset()` (`R/utils.R`) deletes
it, tells the user to run the function again, and returns `invisible(NULL)`.

**Draft answer:**

> A corrupt cached file is detected when Arrow opens it, deleted, and downloaded again on the
> next call. We did not add checksums on every cache hit, because hashing files of up to 822 MB
> each time they are read would make every call noticeably slower. If reviewers think it is
> worth it, we could publish checksums with each data release and verify them once after
> download.

**Found while drafting this, fixed 2026-12-16 (commit `a68fb51`):** `arrow_open_dataset()` used to
delete a corrupt **controlled-access** 2022 file too, and told the user to run the function again
"to download it", but that file cannot be downloaded. It now keeps `*controlado*` files and points
the user to `import_microdata22()`; tested in `tests/testthat/test_zz_graceful_failure.R`.

### 2.7 codemeta

**Likely question:** rOpenSci packages usually include a `codemeta.json`.

**Today:** there is no `codemeta.json` in the repository.

**Plan:** generate it with `codemetar::write_codemeta()` after acceptance, or before submission
if the bot asks, and add it to `.Rbuildignore`. No reviewer argument needed; this is a
to-do, not a design choice.

## 3. Function names shared with other packages

**Source:** pkgcheck (run 49963100144) lists three exported names that also exist elsewhere on
CRAN: `data_dictionary()` (pacta.loanbook, nadaverse), `questionnaire()` (iai, support.CEs) and
`read_population()` (aopdata).

**Draft answer:**

> We kept these names. `read_population()` has been in the public API since censobr 0.1.0
> (2023) and `data_dictionary()` and `questionnaire()` since 0.2.0; they appear in the
> vignettes and in users' scripts, and renaming them would break that code for little gain.
> Three of the four packages behind `data_dictionary()` and `questionnaire()` (pacta.loanbook,
> iai, support.CEs) work in unrelated domains. nadaverse is closer: it browses microdata
> catalogs through the 'NADA' API.
> Users who load both can call
> `censobr::data_dictionary()`. `aopdata` is also an Ipea package from the same team; its `read_population()`
> returns population counts on a spatial grid (derived from the census), not census
> microdata. Users who load both can call `censobr::read_population()`. If reviewers prefer,
> we can add prefixed aliases (e.g. `census_`) and soft-deprecate the current names with
> `lifecycle::deprecate_soft()`, without breaking existing code.

## 4. lintr and goodpractice findings

**Source:** pkgcheck's goodpractice section and a local `lintr::lint_package()` run
(2026-12-17, default linters, `tests/tests_rafa/` and `data_prep/` excluded: 6,066 lints).

**Fixed in Phase 4:**

- Removed the unused internal `using_default_censobr_cache_dir()` (`R/cache.R`).
- Removed dead locals: `datasets_available` in `questionnaire()` and `file_name`/`dir_name`
  in `cache_message()`.
- Added `fixed = TRUE` where the pattern is a literal string (`R/utils.R`,
  `R/data_dictionary.R`, `R/import_microdata22_controlado.R`). In `data_dictionary()` this
  also fixes a regex `.` that matched any character in `gsub(".pdf", ...)`.
- `dataset %in% c("microdata")` is now `dataset == "microdata"`.
- Tests: `anyNA()`, `anyDuplicated()`, `grep(value = TRUE)` and `expect_length()` where flagged.

**Kept, with reasons:**

| Finding | Why kept |
|---|---|
| 4,801 `quotes_linter` (single quotes), plus whitespace/brace/indentation lints | Style only. Reformatting ~8,000 lines would bury the review diff in noise. |
| Long and complex functions (`add_labels_*`, cyclomatic 334 for population) | See §2.3. They are flat lookup tables, one `case_when()` per variable, not branching logic. |
| 400+ lines over 80 characters | Mostly IBGE label strings in the labellers and cli messages; splitting them hurts searchability. |
| "Duplicate argument", `R/utils.R:482` | False positive: two `"i"` bullets in a `cli::cli_abort()` message vector, which cli renders in order. |
| "Single-quote package names in Title/Description" | False positive: 'Arrow' and 'dplyr' are already quoted. The check matches "arrow" and "dplyr" inside the two URLs. |
| `paste(x, collapse = ", ")` → `toString()` | Style; the `collapse` is explicit and some messages use `" "`. |
| `c(2010)` in `.censobr_availability` | Kept so the entry reads the same as its multi-year siblings. |
| `object_usage_linter`: "no visible global function" / "assigned but may not be used" | False positives: the helpers are internal functions, and the locals are used through cli's `{var}` interpolation. |
| `censobr:::` in tests, `expect_true(x > y)`, `expect_equal` vs `expect_identical` | Test style; the assertions are correct. We will move them to the dedicated expectations if reviewers ask. |
| Items in `tests/tests_rafa/` (`setwd()`, empty arguments, unreachable code) | A personal scratch folder, `.Rbuildignore`d and not part of the package or the test suite. |
