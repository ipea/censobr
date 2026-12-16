# Plan: submit censobr to rOpenSci software peer review (rev. 2)

**Status:** APPROVED rev. 2, after 3 adversarial reviews (policy, technical, strategy). **Date:** 2026-12-15
**Copy to:** `quality_reports/plans/2026-12-15_ropensci-submission.md` when approved.

## Context

The maintainer wants censobr peer-reviewed by rOpenSci (https://devguide.ropensci.org/softwarereview_author.html).
The process:

- An editor replies within ~5 business days.
- 1–3 reviewers each have 3 weeks.
- The author has 2 weeks to respond.
- Afterwards the package gets a "peer-reviewed" badge and docs at `docs.ropensci.org/censobr`.

**Facts the plan starts from**, each checked against the repo, GitHub and CRAN:

- **CRAN already has censobr 1.0.0**, a fresh release with breaking changes: integer codes, a
  `merge_households` change and `import_microdata22()`. The Dados 2026 paper is published.
  rOpenSci prefers to review *before* CRAN and before a paper, so reviewers will see a package that
  just changed its API. The submission has to name 1.0.0 as the committed API and explain how any
  breaking changes asked for in review will be handled: a deprecation path, then 2.0.
- **Recent precedents in `ropensci/software-review`:**
  - **ibger** (#787, IBGE aggregate API) was **approved** Oct 2026. It overlaps with censobr and
    is our main comparator. The editor questioned its short commit history; the bot measured
    coverage at 58% against 87% on Codecov.
  - **healthbR** (#751, Brazilian health data) was **put on hold**. The editor asked how much of the
    work was Claude's.
  - **datasusr** (#843) is under review now.
  - **nomisdata** (#733) was closed because of "recent and substantial changes".
- **Moving the repo to the `ropensci` org is the usual route, not a requirement.** The editors'
  guide allows an exception: the package stays at `ipea`, gets listed in `not_transferred.json`,
  and must adopt rOpenSci's Code of Conduct.
- **The "more than download" scope test has to rest on what the package itself does.** That means
  labels, household merges, the versioned cache, lazy Arrow queries and the controlled-data import.
  The harmonisation into Parquet happens in `ipea/censobr_prep_data`, which **has no licence and
  no description**.
- **Editors pause from Dec 18 to Jan 4.** An inquiry posted today is triaged in January.

## Phase 0: Maintainer decisions (recorded 2026-12-15)

1. **Repo location:** stays at `ipea`. Phase 7 takes the not-transferred route: adopt rOpenSci's
   Code of Conduct and get listed in `not_transferred.json`. No URL migration.
2. **Ipea sign-off for a public review thread:** not needed.
3. **`censobr_prep_data` licence and IBGE terms:** DONE. MIT LICENSE (`1e7e2aa`) and EN/PT data-terms README (`ca3f4f2`) are pushed. Drafts are in `ropensci/drafts-terms-ethics-ai.md`.
   Public data: redistribution with credit to IBGE (Decreto 8.777/2016). Controlled 2022 data: IBGE's terms forbid
   modifying, sharing, cloud storage and neutralising traceability. **Open question A, resolved:** the maintainer confirms that IBGE
   policy allows a local Parquet copy (keep a citable record). Committing to the prep repo needs the user's OK.
4. **AI disclosure:** `.claude/`, `CLAUDE.md` and `MEMORY.md` stay public. The user describes the
   AI use as optimising a few functions, bug hunting, and improving coverage. **Still to settle:** the
   repo's own record shows more than that:
   - auditing the `add_labels_*()` value labels against IBGE dictionaries, and fixing some of them
     (`quality_reports/2026-09-12_label-audit-2000-2010-2022.md`: "C1, M2-M7 and M9 [fixed] in this
     session");
   - adapting the labellers to the v0.7.0 integer retype (`session_logs/2026-09-14_add-labels-v070-retype.md`);
   - preparing this submission.

   **Settled (user):** the disclosure includes the label audit. The maintainer personally checked a sample
   of labels across dozens of variables against the dictionaries. Draft in `ropensci/drafts-terms-ethics-ai.md` §4; all claims **confirmed** (incl. AI use in censobr_prep_data).
5. **People:**
   - Submitting author `@rafapereirabr`; co-author `@antrologos`; responder during review `@rafapereirabr`.
   - Daniel Herszenhut is not added to Authors@R.
   - Suggested reviewer: Carol Moreno. Conflict-of-interest check cleared by the user: no
     co-authorship with Rafael or Rogério in the last 3 years, not at Ipea.
   - 2-year maintenance commitment: **confirmed** by the user (tick it on the submission form).
6. ~~JOSS~~: dropped.

## Phase 1: Baseline. Run pkgcheck first

- Add the pkgcheck GitHub Action (`pkgcheck::use_github_action_pkgcheck()`), plus a local run if
  ctags and global are installed.
- Record the real red crosses and the coverage the bot measures. **The Phase 2 checklist is then
  corrected from this output**, not from guesses.
- Known trap: 20 tests are `skip_on_cran()` and download GB-scale files, so expect timeouts or
  coverage far below Codecov's 99%.

## Phase 2: Fixes that pkgcheck and reviewers block on (branch `ropensci-software-review`)

Only blocking items go in this phase. Rule for everything here: **no new API surface and no
breaking change**, to keep churn low (the nomisdata lesson).

**A. Repo hygiene and metadata**

| # | Change | Files |
|---|---|---|
| A1 | `git rm bash.exe.stackdump`. Fix the `.Rbuildignore` pattern `^tests_rafa` → `^tests/tests_rafa$` (scratch currently ships in the tarball). Ignore `*.stackdump`. | `.gitignore`, `.Rbuildignore` |
| A2 | DESCRIPTION: name IBGE as the data publisher and add an IBGE data URL in `<>`. Add a **ROR for Ipea**: it has role `fnd`, so pkgcheck `has_ror` fails today. | `DESCRIPTION` |
| A3 | Rewrite CITATION: the Dados paper as the main entry, `meta$Version`, `person()` objects, a citHeader reminding users to cite IBGE. It currently says v0.4.0 (2023). | `inst/CITATION` |
| A4 | A hand-written **CONTRIBUTING.md**, including the AI-use section. Adopt **rOpenSci's Code of Conduct**: no Contributor Covenant, no tidyverse wording. | `.github/` |
| A5 | Refresh CLAUDE.md: it is stale (says 0.6.0.999, 12 exports, 16 tests, wrong `read_population()` years and merge status). | `CLAUDE.md` |

**B. Safety and correctness**

| # | Change | Files |
|---|---|---|
| B1 | **Isolate the tests from real user state.** Today they run `censobr_cache(delete_file = "all")` and `set_censobr_cache_dir(NULL)` on the real cache and config, which can delete irreplaceable `*controlado*` files. Add `tests/testthat/setup.R` with `withr::local_envvar(R_USER_CACHE_DIR=, R_USER_CONFIG_DIR=)` pointing at temp dirs, using `teardown_env()`. | `tests/testthat/setup.R`, `test_z_censobr_cache.R`, `test_set_censobr_cache_dir.R` |
| B2 | `\dontrun` → `@examplesIf` gated on NOT_CRAN only. The example must **save and restore** the user's cache dir (`old <- get_censobr_cache_dir()`; … `set_censobr_cache_dir(old)`). Never reset it to NULL. | `R/import_microdata22_controlado.R` |
| B3 | `import_microdata22()` hygiene: `on.exit(unlink(temp, recursive = TRUE))` for the extracted controlled data; `cli_abort` instead of `stop()`; assert `zip_path` before `file.exists`; `"\\.csv$"` regex; fix the typos "Unzinping" and "donwload". | same file |
| B4 | Identify the package in requests: `httr2::req_user_agent(paste0("censobr/", packageVersion("censobr"), " (+https://github.com/ipea/censobr)"))`, plus `req_retry(max_tries = 3)`. A single entry point covers every download. | `R/utils.R` (`download_file()` ~:75) |
| B5 | 1960 note: **keep it a warning**, matching the 2022 warning and its test. Convert to `cli::cli_warn(class = "censobr_warning_1960")` with `{.pkg censobr}` so users can muffle it by class. Remove the "ignores verbose" gotcha from CLAUDE.md. | `R/read_population.R`, `R/read_households.R` |
| B6 | Make `@family` names consistent: `questionnaire()` joins "Census documentation", `import_microdata22()` joins the cache or a "Controlled-access data" family. Keep `_pkgdown.yml` in step. | roxygen, `pkgdown/_pkgdown.yml` |
| B7 | `&` → `&&` in scalar `if()` conditions (29 `vector_logic_linter` hits, e.g. `if (year == 2022 & lang == 'pt')`). Found in the Phase 1 baseline. | `R/add_labels_*.R` |
| B8 | Controlled-access data care, per IBGE Notas metodológicas 03/2026: document in `import_microdata22()` / `set_censobr_cache_dir()` that the cache must not be in a cloud-synced or shared folder while it holds controlled data, plus how to delete it. Describe the Parquet copy as a local working copy that IBGE allows; the original zip stays the reference copy. | `R/import_microdata22_controlado.R`, `R/cache.R` |

**C. Tests and CI, so the bot measures what Codecov measures**

| # | Change |
|---|---|
| C1 | Add offline tests for the core paths: small fixture Parquet files in `tests/testthat/fixtures` and/or mocked downloads (`httptest2` or `local_mocked_bindings` on `download_file`). Add `skip_if_offline()` to network tests. Put the GB-scale downloads behind an opt-in env var (`CENSOBR_LONG_TESTS`). |
| C2 | Add one NOT_CRAN=true job to the R-CMD-check matrix. Today all 5 jobs run with `NOT_CRAN: false`, so they run no tests, examples or vignettes. |
| C3 | Re-run pkgcheck. Target: no red crosses, and coverage under the bot of at least 75%. |

**D. Docs that make the case: README, vignettes, AI**

| # | Change |
|---|---|
| D1 | Lifecycle badge → **stable**. Add a repostatus **Active** badge and a pkgcheck badge. |
| D2 | "About the data": IBGE, links to IBGE documentation and terms of use. |
| D3 | **Data provenance:** link the `censobr_prep_data` pipeline, list each release's deviations from IBGE originals (e.g. the 1970 weights), and how integrity is checked. |
| D4 | **Overlap, rewritten:** ibger (rOpenSci, SIDRA aggregates; complementary), sidrar, PNADcIBGE, datazoom.social, basedosdados, geobr (sibling), microdadosBrasil (discontinued). Position censobr as the package for microdata and tract-level data, harmonised, larger-than-memory. |
| D5 | **Ethics and controlled data**, in the README and `vignettes/microdata_2022.Rmd`: IBGE anonymisation plus the re-identification caveat for small-area data; that `import_microdata22()` stores data in the persistent cache (where, for how long, how to delete it); that the cache must never be committed or shared; the terms of the IBGE agreement. |
| D6 | **"Use of generative AI" section** (README → CONTRIBUTING), linking a curated **DESIGN.md** (human-designed API, data contract, how labels were verified) and the agent files, following ibger's DESIGN.md. Uses the facts from Phase 0.4. |
| D7 | NEWS entry for everything above. |

**Deferred to review feedback** (not done now, but answers drafted in `quality_reports/ropensci/anticipated.md`):

- a `censobr.verbose` option (coupled to whether the docs functions open files);
- `showProgress` → snake_case, which needs `lifecycle::deprecate_warn()`;
- the 5,677-line `add_labels_population.R`, which could become code→label lookup tables joined
  lazily;
- `import_*` vs `read_*` naming;
- failed downloads returning `invisible(NULL)` instead of a classed condition (CRAN's
  fail-gracefully policy);
- integrity checks on cache hits;
- codemeta.

## Phase 3: Pre-submission inquiry (can run alongside Phase 2)

- Draft in `quality_reports/ropensci/presubmission.md` using the `B-submit-a-presubmission-inquiry` template.
- Category: **data retrieval only**. Mention geobr interoperability as a feature, not "geospatial data".
- Lead with: published on CRAN at 1.0.0 and in Dados, overlap with ibger, data hosted in the companion
  repo and its licence, the IBGE terms, the controlled-data ethics, the AI disclosure, and the
  ipea-vs-ropensci repo choice.
- Post it after the Phase 1 baseline is green-ish, as editors run the bot on inquiries too.
  Posting **in early January** means it is triaged right after the holiday pause. **You post it.**

## Phase 4: Self-review to reviewer standard

1. Run `pkgcheck`: all green, or each remaining item explained.
2. Run `lintr::lint_package()` and `goodpractice::gp()`. Fix real issues and write a justification
   for the labeller size.
3. Run `urlchecker::url_check()`.
4. Walk the reviewer template (https://devguide.ropensci.org/reviewtemplate.html) item by item and
   save the result to `quality_reports/ropensci/self-review.md`.
5. Run `/r-package-check` in **both** modes (CRAN and NOT_CRAN=true). Target 0 errors, 0 warnings,
   0 notes.

## Phase 5: Full submission

- Draft `quality_reports/ropensci/submission.md` from template A. Keep every `<!--…-->` marker.
- Repo field: the full URL `…/tree/ropensci-software-review` if submitting from the branch.
- Version submitted: 1.0.0.x.
- Paste the full DESCRIPTION.
- Statement of need cites the Dados paper (as evidence of uptake).
- Overlap and ethics answers come from D4 and D5. The AI section links D6.
- Answer "CRAN: yes (on CRAN)", "MEE: no", and agree to the Code of Conduct.
- **You open the issue.** Turn notifications on. Add the "under review" badge once the editor's
  checks pass.

## Phase 6: During review

- Log every comment in `quality_reports/ropensci/review-responses.md` (comment → action → commit).
- Respond within 2 weeks of the last review and link NEWS. Use `@ropensci-review-bot check package`,
  then the bot's command to submit the response.
- Breaking changes go through `lifecycle::deprecate_warn()`. **Never bump the data-release pin**
  as part of review fixes.

## Phase 7: After acceptance

- **If the repo stays at `ipea`:** adopt rOpenSci's Code of Conduct, ask to be added to
  `not_transferred.json`, swap in the peer-reviewed badge.
- ~~Move to `ropensci`~~: not chosen (Phase 0.1).
- Add consenting reviewers as `rev`. Release to CRAN with a NEWS note about the review. Optional:
  an rOpenSci blog post.

## Timeline (realistic, based on precedents)

| When | What |
|---|---|
| Dec 2026 | Phase 0 decisions, Phase 1 baseline, start Phase 2 |
| early Jan 2027 | Post the inquiry (editors are back Jan 4) |
| late Jan 2027 | Full submission |
| Feb–Mar 2027 | Reviews |
| Apr–Jun 2027 | Acceptance (ibger took 3 months from submission) |

## Verification

- pkgcheck Action green. Coverage under the **bot** is at least 75%, not just on Codecov.
- R CMD check 0/0/0 in both modes, **including the new NOT_CRAN=true CI job**. Do not cite the
  CRAN-mode matrix as proof that tests pass.
- Running the test suite leaves the real cache and config untouched. Check: hash
  `get_censobr_cache_dir()` and the config file before and after `devtools::test()`.
- README, CITATION and pkgdown render. `citation("censobr")` shows the Dados paper and 1.0.x.

## Execution notes

- Onboarding check-in mode: pause and report at the end of each phase.
- Every commit, PR, push and public post (inquiry, submission) needs your explicit OK each time.
  Drafts go to disk first.
