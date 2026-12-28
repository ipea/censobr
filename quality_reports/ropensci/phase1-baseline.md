# Phase 1 baseline: pkgcheck (local approximation)

**Date:** 2026-12-15 · **Branch:** `ropensci-software-review` (from `claude/ropensci-review-plan-bcac19`, HEAD `602f4c9`)

## How this was run

- **The real pkgcheck was not run.** It needs `ctags` and GNU `global`, and neither is installed on
  this Windows machine. pkgcheck, pkgstats and goodpractice are not installed either.
- **For the official result** (including coverage measured by the bot), use the GitHub Action added
  in `.github/workflows/pkgcheck.yaml`. It runs on pushes to `main` or `ropensci-software-review`,
  or by manual dispatch. Results go to the job summary only (`post-to-issue: false`), so nothing is
  posted publicly on `ipea/censobr`.
- **This report** comes from a local script that reproduces pkgcheck's structural checks
  (see https://docs.ropensci.org/pkgcheck/articles/list-checks.html) plus `lintr::lint_package()`
  with the default linters.
- **Coverage was not measured locally**: the suite downloads GB-scale files.

## Structural checks

| Check | Result | Detail / fix (plan row) |
|---|---|---|
| default branch not `master` | ✅ | `main` |
| has CITATION | ✅ | exists, but the content is stale (v0.4.0, 2023): **A3** |
| has CONTRIBUTING | ❌ | **A4** |
| licence | ✅ | MIT + file LICENSE |
| flat `R/` | ✅ | |
| number of imports | ℹ️ | 10: arrow checkmate cli dplyr duckdb fs glue httr2 rlang tools |
| no obsolete deps | ✅ | |
| ORCID | ⚠️ | both `aut` have one. The 4 `ctb` don't (Souza, Oliveira, Richardson, Svab). It is unclear whether pkgcheck counts `ctb`; the Action will tell. |
| ROR for `fnd` | ❌ | Ipea has no ROR: **A2** |
| URL / BugReports | ✅ | |
| pkgdown reference groups | ✅ | |
| no scrap files | ❌ | `bash.exe.stackdump`: **A1** |
| roxygen2 | ✅ | |
| vignette | ✅ | 5 |
| exported fns have examples | ✅ | 13/13 |
| exported fns have `\value` | ✅ | 13/13 |
| no `\dontrun` | ❌ | `import_microdata22()`: **B2** |
| consistent left-assign | ✅ | parse tree: 774 `<-`, 0 `=` assignments, 0 `<<-` |
| CI badges | ✅ | R-CMD-check badge in README |
| repostatus badge | ❌ | not a pkgcheck check, but the guide asks for it: **D1** |
| repo website | ✅ | https://ipea.github.io/censobr/ |
| fn names unique vs CRAN | ? | needs pkgcheck; the Action will tell |
| coverage (bot) | ? | the Action will tell. Expect a large gap from Codecov's 99% (**C1**) |

**Five blocking fails.** All five are already in Phase 2 (A1, A2, A4, B2). No new items.

## lintr (default linters)

- 6,507 lints in total. 5,034 of them are in `R/`, 1,079 in `tests/testthat`, and 394 in
  `tests/tests_rafa` (scratch, which also ships in the tarball: **A1**).
- In `R/`, **86% (4,331) are `quotes_linter`** (single vs double quotes) and 258 are
  `line_length_linter`. Almost all of these sit in the `add_labels_*.R` files
  (`add_labels_population.R` alone has 2,884).
- **Lints that matter:**

| Linter | Where | Action |
|---|---|---|
| `vector_logic_linter` (29) | e.g. `if (year == 2022 & lang == 'pt')` in `add_labels_*.R` | Use `&&`. A real fix, small, safe. **New Phase 2 item B7** |
| `object_usage_linter` (66) | mostly NSE column names in dplyr | Triage. Probably a `utils::globalVariables()` or `.data$` question |
| `T_and_F_symbol_linter` | `tests/testthat/test_read_households.R:138-158`, `test_read_population.R:156-174` | `T` → `TRUE`. **Fold into C1** |
| `commented_code_linter` (43) | e.g. the commented-out merge/labels blocks | Delete dead code or explain it. Reviewers flag this |
| `quotes_linter`, `line_length_linter` | labellers | Style only. Either run `styler` on `R/` (big diff) or add a `.lintr` with a stated rationale. **Decision for Phase 4** |

## Changes to the plan from this baseline

- **B7 (new):** `&` → `&&` in the scalar `if()` conditions of the `add_labels_*.R` files.
- **C1:** also fixes `T`/`F` in the tests.
- **Phase 4:** pick a quotes/styling policy (`.lintr` config vs `styler`). Running `styler` before
  submission would add a large stylistic diff; weigh this against the "no churn" rule.
- **Waiting on the Action run:** ORCID for `ctb`, unique function names, and coverage under the bot.
