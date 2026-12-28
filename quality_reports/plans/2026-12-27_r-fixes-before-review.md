# Fix five R problems before PR #93 is merged

**Status:** APPROVED, 2026-12-27, after two rounds of adversarial review

## Context

Building the Python version showed problems in the R package. All were checked again on `ropensci-software-review` at
`8b2270d`, the head of [PR #93](https://github.com/ipea/censobr/pull/93). They should be fixed before the merge,
because the review branch is frozen after it.

| Issue | In this plan? |
|---|---|
| 1. `delete_file = "all"` deletes users' own files | Yes. The only one that can cause harm today |
| 2. Imported 2022 files ignored after a new data release | No. Done with the next data release (decided 2026-12-27). Design below |
| 3. The cleanup deletes newer data releases | Yes, small |
| 4. A push to `main` cancels pkgcheck on the review branch | Yes, small |
| 5. rOpenSci texts | The maintainer's decision. Suggested text below |
| 6. Help mentions `merge_households` where it does not exist | Yes, small |
| 7. Labels for 1960 columns that do not exist | Yes, small |
| 8. DOI link | Dropped. It was right: `006x` opens the English page of the article |

## Where the work happens

- New local branch in this worktree: `git switch --no-track -c fix-cache-before-review origin/ropensci-software-review`.
  No Python code goes into it.
- After approval: fetch; check that the remote is still at `8b2270d` and that the worktree `ropensci-review-plan-bcac19`,
  which has the review branch checked out, is clean; run `git merge --ff-only fix-cache-before-review` there; push.
- Each commit, the fast-forward, the push and the edit of the PR description need a yes.
- The data release pin (`v1.0.0`) and the package version do not change.

## Changes

### Issue 1. `censobr_cache()` leaves other files alone (`R/cache.R`)

New internal function `cache_files()`, used for listing and for deletion by name and with `"all"`. It returns:

- all files in folders named `data_release_v<x.y.z>` directly in the cache folder; and
- files directly in the cache folder with one of the exact names below. censobr 0.3.0 to 0.5.0 saved files there when
  the user chose a folder, and 0.5.0 stored that choice permanently. Without this, they would vanish from the list.

```
<year>_{population,households,families,mortality,deaths,emigration}_v<x.y.z>.parquet
<year>_tracts_<table>_v<x.y.z>.parquet
<year>_dictionary_microdata_<data set>.html      <year>_dictionary_tracts.pdf
<year>_questionnaire_{long,short}.pdf            <year>_interview_manual.pdf
```

`<year>` is a census year, and `<table>` and `<data set>` are known names. No wildcards: a user's
`2010_dictionary_notes.xlsx` or `2010_population_clean_v0.3.0.parquet` must not match.

- `"all"` deletes these files and the emptied release folders. The cache folder stays.
- The help and NEWS say that release folders belong to censobr, so anything a user saves inside one can be deleted, and
  that `"all"` includes imported 2022 microdata.
- Messages: "All censobr files in the following cache directory have been deleted: {cache_dir}" (the text of the Python
  version) and "No censobr files are cached."
- `print_tree = TRUE` prints one release folder at a time, then the other files. With nothing left it prints nothing,
  because `fs::dir_tree(character(0))` is an error.
- Deletion by name: call `gc()` first, as `"all"` does, then check. Today, on Windows, it says "Removed" for an open file
  that was not deleted. Files that remain are always reported, also with `verbose = FALSE`, with their full path.
- One small internal function deletes files and returns those that remain, so that tests can imitate a file in use.

### Issue 3. The cleanup deletes only older releases (`delete_old_cache_dirs()` in `R/cache.R`)

- Keep only folders named `data_release_v<x.y.z>` first, then compare with `numeric_version()`, and delete only lower
  versions. An odd folder name then can neither stop a download nor be deleted.
- `"old"` does not touch files directly in the cache folder, as today. The help says so.

### Issue 4. pkgcheck (`.github/workflows/pkgcheck.yaml`)

- `github.ref` in place of `github.head_ref`, which is empty on a push. No other workflow has the problem.

### Issue 6. Help of `read_households()` and `read_families()`

- Move the sentence about `merge_households` from `man/roxygen/templates/columns.R` to `merge_households.R` (used by
  `read_mortality()` and `read_emigration()`) **and** to the text that `read_population()` has of its own.
- Run `devtools::document()`.

### Issue 7. Unused 1960 labels

- Remove the blocks for `censobr_source`, `censobr_urban`, `censobr_diag_households` and `censobr_diag_persons` from
  `R/add_labels_population.R` and `R/add_labels_households.R`, and correct the comments.

### Texts

- `NEWS.md`: the sentence in line 6 that `"all"` and `"old"` "work as before" becomes false. Rewrite the item, under
  "Breaking changes".
- Help of `delete_old_cache_dirs()` ("matched by equality"), `DESIGN.md` section 2, `CLAUDE.md` (lines 58, 69 and
  357-361), `MEMORY.md` (lines 28-31).
- `quality_reports/ropensci/drafts-terms-ethics-ai.md`, line 96: `delete_file = "controlado"` deletes nothing now.
- Description of PR #93: it has the same "work as before" sentence. I will propose the new text.
- `CLAUDE.md`, data-release contract: "Do not change the pin before issue 2 is done", with the design below.

## Tests (offline)

Move `setup_fake_cache()` and `use_fake_cache()` to `tests/testthat/helper-cache.R`. Put the new tests in
`test_internal_helpers.R`, which is not skipped, so they also run on Windows and macOS.

**Must fail on the current code**

1. A user's files outside release folders survive `"all"` and deletion by a name they share with a censobr file, and are
   not listed. The cache folder survives `"all"`.
2. With the pin set to `v1.9.0` in the test, `v1.10.0` survives the cleanup.
3. A folder with only the user's files gives "No censobr files are cached".
4. Deletion by name reports a file that remains. One test imitates it on every system, and one uses a really open file, on
   Windows only.

**Must pass before and after:** older releases are deleted; `"all"` deletes every release and imported files; each exact
name in the list above is listed and deleted; `print_tree = TRUE` works after `"all"`.

**Only for the new code:** similar names that are not censobr's are kept; an odd folder name does not stop the cleanup.
Two tests that use `data_release_test` get a real version name.

## Verification

1. `devtools::document()` changes only the expected files in `man/`, and not `NAMESPACE`.
2. `devtools::check()` in both modes, in the background: `cran = FALSE` with `NOT_CRAN = "true"`, and `cran = TRUE` with
   `NOT_CRAN = "false"`. Goal: 0 errors, 0 warnings, 0 notes. **Both with `R_USER_CACHE_DIR` and `R_USER_CONFIG_DIR` set
   to new temporary folders.** Only the tests have their own cache. Without this, the examples would use the
   maintainer's real cache, and one of them deletes the 2010 mortality file.
3. No removed 1960 column in `R/`, and no `merge_households` in the two help pages.
4. After an approved push: all checks of PR #93 pass. pkgcheck takes 65 to 80 minutes.

## Order

1. Issues 1 and 3 with their tests and texts. Run the tests, report, and ask to commit: "Protect users' files and newer
   data releases in the cache".
2. Issues 4, 6 and 7 with their texts. Run both checks, report, and ask to commit: "Fix help pages, unused 1960 labels and
   pkgcheck".
3. Ask to update the review branch and push.

## Design of issue 2, for the next data release

Decided: R reuses the old import, so that "import once" stays true. Nothing is lost by waiting, because the current
version always finds the imports made for its own release.

1. One function chooses **one release** for all tables: the current one if it has any imported file, otherwise the most
   recent compatible older one that has any. Tables of two imports are never mixed.
2. Compatible means: from a fixed "oldest compatible release" (`v1.0.0`) up to the current one. The maintainer raises it
   when the format of the imported files changes. No files are compared.
3. A message, shown once also with `merge_households = TRUE`, says which release is used.
4. The import writes four temporary files, whose names contain `controlado` and do not start with a dot, so that the
   cleanup code in the vignette finds them. When all are complete it deletes the old files, checks, and renames. Files
   left by a crash are removed at the next import.
5. After deleting an import by name, say if imports of other releases remain.

## For the maintainer: "The API has not changed"

Line 177 of `quality_reports/ropensci/presubmission.md` conflicts with NEWS. Suggested text: "No function or argument
was removed or renamed. The breaking changes are the requirement of R >= 4.4.0 and safer deletion in
`censobr_cache()`."

## Later, not in this plan: the Python branches

1. Merge PR #93 with a merge commit, not squash or rebase, because the Python branches start from `8b2270d`.
2. Bring the new `main` into the Python work before its first pull request. `python-parity.yaml` compares with the R code
   of `main`, so `python-phase-1` alone would fail.
3. `python_side.yml`: remove the replacements that no longer match (the `merge_households` sentence, and "cache directory
   has been deleted"). Then export from R, and add the new R messages to `_messages.py`.
4. `_cache.py`: recognise the same files directly in the cache folder, and only folders named `data_release_v<x.y.z>`.
5. `PARITY.md`: remove line 19 after step 4, and edit line 20. Python still cleans automatically only its own folder.
   `vignettes/articles/python.qmd`: R deletes only older releases.
6. With the next data release: the same design for issue 2, in `_read.py` and `_import22.py`.

## What the reviews changed

- **Round 1:** dropped issue 8; kept the files of old versions in the list; kept the text in `read_population()`; shared test
  helpers; tests that can really fail; the NEWS sentence.
- **Round 2:** moved issue 2 to the next data release, with a simpler and safer design; exact file names instead of
  wildcards; the checks no longer touch the maintainer's real cache; two commits that can be separated; tests that run
  on Windows; missing steps for Python.
- **Not accepted:** "only 0.5.0 saved files directly in a chosen folder". Versions 0.3.0 to 0.4.1 did too, for one session.
