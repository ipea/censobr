# censobr: mock rOpenSci review (self-review before submission)

**Status:** DRAFT 2026-12-17. Written as an independent reviewer would, against the official
template (`ropensci/dev_guide`, `templates/review.md`, fetched 2026-12-17) and the packaging guide
(`pkg_building.Rmd`). Branch `ropensci-software-review`, working tree as of 2026-12-17 **including the
uncommitted Phase 4 lint edits**.

**Not done in this review, by instruction:** no data downloads, no `read_*()` calls, no
`devtools::test()`, nothing that touches the real censobr cache. So the boxes that require
running examples, vignettes, tests or the install are left unticked as *not verified*, not as
failed. One internal helper was run offline with `pkgload::load_all()` (see rv01).

---

## Package Review

- **Briefly describe any working relationship you have (had) with the package authors.**
  Self-review prepared for the maintainers; not an independent reviewer.
- [ ] As the reviewer I confirm that there are no conflicts of interest for me to review this work.
  *N/A: this is an internal mock review.*

#### Documentation

The package includes all the following forms of documentation:

- [x] **A statement of need:** clearly stating problems the software is designed to solve and its target audience in README.
  *README.md:16 (what), :96-127 (data, provenance), :162-171 (overlap). Target audience is implied, never stated (see rv09).*
- [x] **Installation instructions:** for the development version of package and any non-standard dependencies in README.
  *README.md:20-30. But :27 `utils::remove.packages('censobr')` errors if not installed, and vignettes/censobr.Rmd:33 says `ref="dev"` while README says default branch (rv10).*
- [ ] **Vignette(s):** demonstrating major functionality that runs successfully locally.
  *5 vignettes exist and cover all function families; not run here (all chunks need downloads). Intro vignette has a Portuguese table in an English vignette (rv11).*
- [x] **Function Documentation:** for all exported functions.
  *13/13 exports have an Rd with `@param`, `@return`, `@family`. Content errors in 3 of them (rv03, rv05, rv07).*
- [ ] **Examples:** (that run successfully locally) for all exported functions.
  *Present for 13/13 (all `@examplesIf NOT_CRAN`); not run here. `censobr_cache()` example deletes a file that no longer exists (`'2010_deaths'`, R/cache.R:141), and `set_censobr_cache_dir()` example wipes a user's custom cache setting (rv04).*
- [x] **Community guidelines:** including contribution guidelines in the README or CONTRIBUTING, and DESCRIPTION with `URL`, `BugReports` and `Maintainer`.
  *.github/CONTRIBUTING.md, .github/CODE_OF_CONDUCT.md, README.md:148-158; DESCRIPTION has URL, BugReports, `cre` in Authors@R.*

#### Functionality

- [ ] **Installation:** Installation succeeds as documented.
  *Not verified (no install run). `pkgload::load_all()` succeeds.*
- [ ] **Functionality:** Any functional claims of the software have been confirmed.
  *Not verified end-to-end; one confirmed regression in the download path (rv01).*
- [ ] **Performance:** Any performance claims of the software have been confirmed.
  *Larger-than-memory and "few seconds" merge claims (R/read_population.R:29-31) not checked.*
- [ ] **Automated tests:** Unit tests cover essential functions of the package and a reasonable range of inputs and conditions. All tests pass on the local machine.
  *Not run. 23 test files, offline mocks for failures, sandboxed cache (tests/testthat/setup.R) - good. But the `cache = FALSE` + new-file + `verbose = TRUE` path is untested, which is how rv01 slipped through.*
- [ ] **Packaging guidelines**: The package conforms to the rOpenSci packaging guide.
  *Mostly. Deviations: dev version number (rv08), top-level `?censobr` docs (rv12), README not from README.Rmd / no runnable demo (rv09), argument checks (rv13), codemeta (anticipated).*

#### Use of generative AI tools

- [x] Generative AI tools were used to assist this review
  *This mock review was drafted by an AI coding assistant reading the repository; findings were checked against the source with file:line references. The one runtime check (rv01) was executed.*

---

Estimated hours spent reviewing: N/A (automated mock review)

- [ ] Should the author(s) deem it appropriate, I agree to be acknowledged as a package reviewer ("rev" role) in the package DESCRIPTION file.
  *N/A.*

**Tally: 5 ticked, 9 unticked** (of the 9 unticked: 6 "not verified" by instruction, 2 N/A, 1 "mostly, with deviations").

---

### Review Comments

Ranked by importance. **(a)** = a reviewer would likely request it; **(b)** = nice-to-have.

#### rv01 (a, BLOCKER) Phase 4 lint fix broke `cache_message()`: download with `cache = FALSE` errors

`R/utils.R:303` still interpolates `{dir_name}`, but the uncommitted lint clean-up removed
`dir_name <- dirname(local_file[1])` as an "unused local" (lintr does not see cli `{}` interpolation;
`anticipated.md` §4 lists this as fixed). Confirmed offline:

```
cache_message(local_file = tempfile(), cache = FALSE, verbose = TRUE)
#> Error: Could not evaluate cli `{}` expression: `dir_name`. object 'dir_name' not found
```

So any `read_*(..., cache = FALSE)` for a file not yet cached, with the default `verbose = TRUE`,
now aborts before downloading. Existing tests miss it because they call `cache = FALSE` only after a
cached copy exists ("Overwriting" branch; e.g. tests/testthat/test_read_emigration.R:58).
**Fix:** use `{.path {dirname(local_file)}}` in the message; add an offline test of all four
`cache_message()` branches (it is pure, no network). Re-audit the other lint removals
(`questionnaire()`'s `datasets_available`) for the same cli-interpolation trap.

#### rv02 (a) `censobr_cache(delete_file=)` is a regex, accepts vectors, and can delete irreplaceable files

- `R/cache.R:151` uses `assert_character()`, so a vector passes; `grepl()` at :185/:192/:193 uses
  only the first element (with a warning) and deletes its matches, then `if (delete_file=='all')`
  at :201 errors with "the condition has length > 1". Partial deletion, then an error.
- `grepl()` without `fixed = TRUE`: `delete_file = "."` or `"2"` matches everything.
- Pattern deletion reaches `*controlado*` files (e.g. `delete_file = "2022"`), which the package
  otherwise protects everywhere (prune, corrupt-file handling) because they cannot be downloaded
  again. No confirmation, no warning.
**Fix:** `assert_string()`, `fixed = TRUE`, and skip `controlado` files unless the pattern names them
explicitly (or require `delete_file = "controlado"`), with a message.

#### rv03 (a) `censobr_cache()` and `set_censobr_cache_dir()` document the wrong return value

- `censobr_cache()` `@return` (R/cache.R:132) says "A message". It actually returns
  `character(0)` when the cache is empty (:172), otherwise whatever the last `if` yields
  (`NULL`, or `fs::dir_tree()`'s value). Return the file paths invisibly, consistently, and document it.
- `set_censobr_cache_dir()` `@return` (R/cache.R:29) says "A message"; it returns the path invisibly (:69).
- `@param path` (R/cache.R:25) says "defaults to `path = NULL`" but the signature (:44) has no
  default, so `set_censobr_cache_dir()` errors with a missing argument. It also says "an existing
  directory" but existence is never checked. Either add `path = NULL` or fix the text.

#### rv04 (a) Examples and vignette write the user's persistent config; no session-scoped override

`set_censobr_cache_dir()` writes to `R_user_dir("censobr","config")`. Its own example
(R/cache.R:38-42) sets `tempdir()` and then `path = NULL`, so running `example(set_censobr_cache_dir)`
**erases a user's custom cache directory**. `import_microdata22()`'s example and
vignettes/censobr.Rmd:390-424 save and restore it, but leave it pointing at a temp dir if a chunk
errors midway. The root cause is that the only way to redirect the cache is a persistent write.
**Fix:** read an option/env var first in `get_censobr_cache_dir()` (e.g. `censobr.cache_dir` /
`CENSOBR_CACHE_DIR`), and use `withr::local_options()` in examples and vignettes; at minimum make the
`set_censobr_cache_dir()` example restore the previous value, as `import_microdata22()`'s does.

#### rv05 (a) Available years are not documented on the help pages

`man/roxygen/templates/year.R` says only "Year of reference in the format `yyyy`". None of the
`read_*()`, docs or tracts help pages list which years they accept; the user learns by error.
Years differ a lot per function (`R/availability.R:5-24`). **Fix:** per-function year list in
`@param year` or `@details` (can be generated from `.censobr_availability` with inline R in roxygen
so it cannot drift). Same for which years `add_labels = "pt"` supports.

#### rv06 (a) 2022 public-data warning fires on every call and has no class

`warning_microdata22_not_imported()` (R/utils.R:464-481) runs on every 2022 `read_*()` call when the
controlled-access data are absent, which is the normal case for most users, and unlike the 1960
warning (`censobr_warning_1960`, :452) it has no class, so it cannot be muffled selectively.
**Fix:** add `class = "censobr_warning_microdata22"`; consider `.frequency = "once"` (cli/rlang
support it) since the information does not change within a session.

#### rv07 (a) `read_tracts()` has no `columns` argument; dead code left in

Every microdata reader takes `columns` (lazy projection); `read_tracts()` does not, and the
implementation sits commented out at R/read_tracts.R:126-136 (with a `add_labels_mortality` call,
which is wrong for tracts anyway). With `as_data_frame = TRUE` users must collect every column.
**Fix:** add `columns` via the shared template, or delete the commented block and explain the
difference. Other scratch lines (`# year = 2010`, `# type = 'short'` in R/data_dictionary.R:42-43,
R/docs_questionnaire.R:32-34, R/docs_interview_manual.R:28) should go too.

#### rv08 (a) Development version number

DESCRIPTION `Version: 1.0.0` while NEWS.md:1 has a "development version" section with breaking
changes (R >= 4.4.0). Use `1.0.0.9000` so installed dev builds are distinguishable from CRAN
(`pkgdown` `development: mode: auto` in pkgdown/_pkgdown.yml also keys off this).

#### rv09 (a) README: no runnable demonstration, small errors

- "Basic usage" (README.md:61-74) shows a function signature, not a working example. The guide
  asks for a brief demo; a 5-line `read_population(2010, columns=...) |> filter() |> summarise() |>
  collect()` would show the core Arrow promise. Consider README.Rmd (guide recommendation).
- README.md:13 DOI badge links to `...006x` (typo; the citation at :191 has `...006`).
- README.md:90 says it returns an "Arrow table"; it returns an Arrow `Dataset`. Also "are often be".
- README.md:76 uses curly quotes inside a code span (not copy-pasteable).
- No links to the individual vignettes (only the site home, :93); the guide asks for descriptive
  links to each.
- Target audience is never named (researchers in demography, economics, public policy...).

#### rv10 (a) Inconsistent install instructions

README.md:27 runs `utils::remove.packages('censobr')`, which errors when the package is not
installed and is unnecessary for `install_github()`. vignettes/censobr.Rmd:33 installs from
`ref="dev"`, README from the default branch. Pick one; consider an R-universe line.

#### rv11 (b) Intro vignette table is in Portuguese

vignettes/censobr.Rmd:52-140 (headers "Função", "Origem", "Unidade"; cells "Lê os microdados de
pessoas") in an English vignette; documentation.Rmd uses English headers. Also "sytem" at :388.

#### rv12 (b) Top-level package documentation is thin

`?censobr` (R/censobr.R:1-24) is one sentence plus options, and is `@keywords internal`. The guide
asks top-level docs to give an overview of the data (IBGE, census years, data families) and
navigation to the main functions and vignettes ("multiple points of entry").

#### rv13 (b) Argument checking is inconsistent

`assert_logical()` (accepts `NA` and length > 1) is used for flags in most places
(R/read_population.R:59-60, R/read_tracts.R:63-66, R/docs_interview_manual.R:33), while
`merge_households` uses `assert_flag()`. `showProgress` and `cache` are not checked at all in the
`read_*()` microdata readers. `verbose = NA` silently behaves as `FALSE`. Use `assert_flag()` everywhere.
Also: R/read_population.R:71-76 hard-codes a label-year list identical to the availability list,
so the check is dead and contradicts the "single source of truth" in R/availability.R:1-2.

#### rv14 (b) Inconsistent failure returns and error attribution

`read_*()` return `invisible(NULL)` on failure; `data_dictionary()`, `questionnaire()`,
`interview_manual()` return a visible `NULL` (R/data_dictionary.R:125, R/docs_questionnaire.R:72,
R/docs_interview_manual.R:56). Some aborts lack `call = rlang::caller_env()` while their siblings
have it (R/data_dictionary.R:71, R/import_microdata22_controlado.R:103, R/cache.R:155). Error
helpers in R/utils.R:316-428 have no condition classes, so users cannot catch them selectively.

#### rv15 (b) Internal design smells a code reviewer will notice

- `download_file()` and `cache_message()` default their arguments to `parent.frame()$x`
  (R/utils.R:57-62, :273-277): fragile and surprising; every caller passes them explicitly anyway.
- Documentation files (fixed `censo_docs` tag) are stored under `data_release_<tag>/`
  (R/utils.R:74-75), so the stale-cache prune deletes and re-downloads them at every data release.
- `glue` is imported for two path joins (R/utils.R:75, R/import_microdata22_controlado.R) that
  `file.path()`/`fs::path()` already do; dropping it removes an Import.
- `verbose` also decides whether documentation files are opened (R/data_dictionary.R:133), which
  conflates verbosity with a side effect (related to anticipated §2.1).

#### rv16 (b) Tests: structure

Most test files call `skip_on_cran()`/`skip_if_offline()` at file level outside `test_that()`
(e.g. tests/testthat/test_set_censobr_cache_dir.R:2-5); the guide asks for self-contained tests.
Add offline tests for pure helpers not yet covered (`cache_message()`, `censobr_cache()` argument
validation with a `withr` temp cache).

#### Already addressed in quality_reports/ropensci/anticipated.md (mention only)

- Size of `add_labels_*` (§2.3) - a reviewer will still ask; the answer is prepared.
- No `censobr.verbose` option (§2.1); `showProgress` camelCase (§2.2).
- `import_microdata22()` vs `read_*()` verb (§2.4). Note the package also uses verb_object
  (`read_population`) rather than the guide's suggested object_verb; consistent, so fine.
- `invisible(NULL)` on download failure (§2.5); no integrity check on cache hits (§2.6).
- No `codemeta.json` (§2.7).
- Network-dependent tests and CRAN-mode coverage (§1).
- Names shared with other packages: `data_dictionary`, `questionnaire`, `read_population` (§3).
- lintr/goodpractice style noise (§4) - but see rv01: one "dead local" removal was not dead.

---

### Items to fix before submission

| # | Item | File(s) | Effort |
|---|------|---------|--------|
| rv01 | Restore the `dir_name` interpolation (or inline `dirname()`); add offline test of all `cache_message()` branches; re-check other lint removals | R/utils.R:303, tests/testthat/test_internal_helpers.R | S |
| rv02 | `delete_file`: `assert_string`, `fixed = TRUE`, protect `controlado` files | R/cache.R:151-201 | S |
| rv03 | Correct `@return` of `censobr_cache()`/`set_censobr_cache_dir()`; make `censobr_cache()` return paths invisibly; fix `path` default/doc | R/cache.R:25-44, :132-246 | S |
| rv04 | Session-scoped cache override (option/env var); fix `set_censobr_cache_dir()` example that wipes user setting | R/cache.R:38-42, :92-104; vignettes/censobr.Rmd:390-424 | M |
| rv05 | Document available years (and label years) per function | man/roxygen/templates/year.R, R/read_*.R, docs fns | M |
| rv06 | Class (and once-per-session) for the 2022 public-data warning | R/utils.R:464-481 | S |
| rv08 | Bump to `1.0.0.9000` | DESCRIPTION | S |
| rv09 | README: runnable demo, DOI typo, "Arrow table", curly quotes, vignette links, audience | README.md:13, :61-93 | S |
| rv10 | Consistent install instructions | README.md:27, vignettes/censobr.Rmd:33 | S |
| rv07 | `read_tracts()` `columns` arg or remove dead code; strip scratch comments | R/read_tracts.R:126-136 et al. | S-M |
| rv11 | Translate intro vignette table; typo | vignettes/censobr.Rmd:52-140, :388 | S |
| rv12 | Fuller `?censobr` overview | R/censobr.R | S |
| rv13 | `assert_flag()` for all logical args; drop dead label-year check | R/read_*.R, R/docs_*.R | S |
| - | `codemeta.json` (anticipated §2.7) | repo root | S |

### Status after triage (2026-12-17, main session)

- **rv01 fixed** (it was a regression introduced by the Phase 4 lint cleanup, caught before
  commit): `dir_name` is restored in `cache_message()` and all five branches now have an offline
  test in `tests/testthat/test_internal_helpers.R`. Removing the line again reproduces the
  error. The other removed locals were re-checked against cli `{}` use: only
  `datasets_available` in `questionnaire()` was truly dead.
- **rv03 partly fixed**: `set_censobr_cache_dir()` now documents `path = NULL` correctly and
  its `@return` (the path, invisibly). `censobr_cache()`'s return value is still open, because
  fixing it means a behaviour change.
- **rv04 partly fixed**: the `set_censobr_cache_dir()` example saves and restores the user's
  setting. A session-scoped override is still open.
- **rv09 partly fixed**: "Arrow table" is now "Arrow Dataset" in the README and two vignettes.
  The DOI is **not a typo**: `10.1590/dados.2026.69.1.006x` is SciELO's English-version DOI
  and resolves, while `.006` (used in CITATION) is the Portuguese one. The badge label and its
  link could still be made to match.
- Everything else in the table is still open.
- **rv03 now fixed**: `censobr_cache()` returns the remaining cached paths invisibly
  (`character(0)` when empty); documented, NEWS, offline test.
- **rv08 fixed**: version is `1.0.0.9000`.
- **rv04 session-scoped override: deferred by the maintainer (2026-12-17).** Proposed design if a
  reviewer asks: `get_censobr_cache_dir()` checks `getOption("censobr.cache_dir")` first, then the
  config file, then the default; documented with the other `censobr.*` options.
- **rv02 fixed (maintainer's decision, 2026-12-17)**: `delete_file` matches exact file names
  only, accepts several names, rejects `NA`/empty input, and reports names that are not cached.
  A pattern can no longer reach the controlled-access files. The docs and vignettes now use exact
  names; the 2022 vignette builds the list from `censobr_cache()`'s return value. Breaking
  change, noted in NEWS.
- **rv05 fixed**: every function taking `year` lists its years, generated from
  `R/availability.R`. **rv06 and the README demo (rv09): declined by the maintainer.**
  **rv10 fixed** (install instructions). **rv11 fixed** (table translated; two wrong
  availability marks corrected). **codemeta.json added.**
