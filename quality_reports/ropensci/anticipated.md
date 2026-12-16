# Anticipated reviewer questions: prepared answers

**Status:** DRAFT 2026-12-16. Grows during Phase 2, used in the Phase 3 inquiry, the Phase 5 submission and Phase 6.

---

## 1. Test coverage reported by pkgcheck vs Codecov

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

**Still to check:** the pkgcheck Action's own coverage figure, from run 49700760464 or a re-run. Replace "about 4% locally" with the bot's number.

---

## 2. Deferred items (from plan Phase 2, "Deferred to review feedback")

To be drafted in this file:
- `censobr.verbose` option
- `showProgress` naming
- labeller size (5,677 lines)
- `import_*` vs `read_*` naming
- failed downloads returning `invisible(NULL)` rather than a classed condition
- integrity checks on cache hits
- codemeta
