# Plan: a Python version of censobr, in the same repository

Status: APPROVED on 25 December 2026. Third draft, revised after five independent reviews.

## Context

censobr exists only in R. Our sister packages geobr and geocodebr already serve R and Python users
from a single repository. You asked for a plan to do the same here: one repository, the same
functions, arguments, documentation, cache, messages and warnings, and one website that shows both
languages side by side, as geocodebr does.

**Outcome.** `pip install censobr` gives Python users the same 13 functions, reading the same files.
What both packages must agree on is either exported from the R code or compared with it in CI, so a
change in R cannot silently leave Python behind.

**Where things stand**

- R v1.0.0 is on CRAN. PR #93 is still open and changes part of the API, so Python copies the API as it
  will be after that PR.
- Nothing has been submitted to rOpenSci yet. The draft schedule has the inquiry in early January 2027
  and acceptance between April and June.
- The name `censobr` is still free on PyPI.

## Decisions

**Made by you**

| Question | Decision |
|---|---|
| Folders | Python starts now in `python-package/`. R stays at the repo root until rOpenSci accepts it, then moves to `r-package/` |
| What `read_*()` returns | A DuckDB relation: a query that has not run yet, like R's Arrow Dataset. `output="polars"` returns a polars LazyFrame, `output="arrow"` a pyarrow Dataset (a Table with labels) and `output="pandas"` a pandas DataFrame (changed on 2026-12-27; it was `as_data_frame=True`) |
| Argument names | The same as in R, including `showProgress` |
| Cache | Each package has its own default folder, with the same subfolders and file names, so one folder can serve both |
| Value labels | The R code stays the source and does not change. A script exports the labels for Python, so PR #83 is not needed |

**Defaults I propose** (say so at approval if you want something else)

1. PR #93 is merged before the Python work starts.
2. rOpenSci reviews the `ropensci-software-review` branch, while Python goes into `main`. After PR #93, that
   branch takes only the changes they ask for and urgent fixes. Their guide asks authors not to change a
   package under review, and encourages a branch with this same name. Our R checks already run on it.
3. Python 3.11 and DuckDB 2.0.1, or newer. DuckDB 2.0 changed how relations behave, and Python 3.10 reached
   end of life in October 2026.
4. Python has its own version numbers. Only test versions (0.1.0a1 and so on) go to PyPI until the
   reviewers' comments on the R functions are settled. `pip install censobr` installs them as long as no
   final version exists.
5. A failed download raises an error in Python, as in both sister packages. R shows a message and returns
   `NULL` because of CRAN policy.
6. Until acceptance, the website gets one article with R and Python side by side. The five vignettes
   become Quarto files when the R package moves.

## Four R problems to decide before PR #93 is merged

The reviews found these in the R package. The review branch is frozen after PR #93, so this is the time to
decide. Whatever you choose, Python will not copy the first three.

| Problem | Smallest fix |
|---|---|
| `censobr_cache(delete_file = "all")` deletes the whole folder the user chose, with any other files in it. **The CRAN version does this too** | Delete only the `data_release_*` folders |
| After the next data release, R will not find 2022 files that were already imported, although the help says importing once is enough. It falls back to the public data, with a warning | Correct the help, and say in the warning that a file from an older release was found and must be imported again |
| Once per session, R deletes every other data release, including newer ones that Python may have put in a shared folder | Delete only older ones |
| A push to `main` cancels a pkgcheck run on the review branch | In `pkgcheck.yaml`, use `github.ref` instead of `github.head_ref` |

## What we take from geobr and geocodebr

| Topic | What they do | censobr |
|---|---|---|
| Data release | geocodebr types it in both languages and CI compares the two | Exported from R, never typed twice |
| Help text and arguments | geobr copies both by hand, with a test on names and order | Generated from the R code and help pages |
| Parity tests | geocodebr runs both packages and compares results, using the real cache | Same idea, plus labels, merges and messages, in a temporary cache |
| Vignettes | geocodebr shows R and Python side by side; the Python code is never run | Same layout, and CI runs the Python code |
| Publishing | geocodebr publishes from a `python-v*` tag, with no stored password | Same, plus your approval |

Files to reuse from geocodebr: the workflows `python-check.yaml`, `python-parity.yaml` and
`python-publish-pypi.yaml`, the structure of `python-package/tests/test_r_python_parity.py` (not its cache
set-up, which uses the real cache), and `cache.py` and `download_cnefe.py` as starting points.

## How the two packages stay in step

The R code is the source. One R script, `python-package/helpers/export_from_r.R`, reads it and writes four
files into `python-package/`:

| File | What it holds | Read from |
|---|---|---|
| `censobr/_api.py` | The 13 public functions: names, arguments, defaults and help text. Each one calls hand-written code | `NAMESPACE`, `R/`, `man/*.Rd` |
| `censobr/extdata/registry.json` | Data release, tag of the documentation files, years per dataset, tract datasets, state and region names, column types of the 2022 import | `R/onLoad.R`, `R/availability.R`, `R/read_tracts.R`, `R/data_dictionary.R`, `R/import_microdata22_controlado.R` |
| `censobr/extdata/labels.csv` | One row per dataset, year, variable, code and label | `R/add_labels_*.R` |
| `tests/r_messages.json` | The text of all messages, warnings and errors in the R code (about 50) | `R/` |

CI runs the script on every pull request that touches the R code, its help pages or the Python package.
If a file would change, CI fails and prints the command to run. Contributors only need R for this.

- **Functions and help text.** Arguments and defaults cannot differ from R, because the script copies
  them. What R cannot tell Python goes into one small hand-written file, `helpers/python_side.yml`: the types
  of arguments and results, the Python wording for text that only fits R, and the examples. The script
  stops if the R text behind a replacement has changed. I tested this on PR #93: all 13 functions come out
  as valid Python.
- **Labels.** The script collects the variables and codes written in each `add_labels_*()` function, calls
  the function on a table with those codes, an unknown code and a missing value, and reads the answers. It
  stops if a label in the R code never comes out. Tested on PR #93: 19 dataset-years, 579 variables, 3,903
  code–label pairs, and 22 variables where every other code becomes "Não". It also picked up a new code that
  I added to an R function.
- **Messages** are written by hand in Python. A test compares every one with `r_messages.json` and accepts only
  the replacements listed in `python_side.yml`.
- **Merge keys** are also written by hand. The parity tests compare every merge year with R.

**After launch, when something changes in R**

| Change in R | What it takes in Python |
|---|---|
| A label, a year, a tract dataset, a default or help text | Run the script and commit the files |
| A message | The same, and change the Python text. A test fails until they match |
| The data release | Run the script and release both packages close together |
| A new argument or function | The script adds it to `_api.py`. Write the code behind it, or record the gap and the reason in `python-package/PARITY.md`. A test fails until one of the two is done |
| A merge key or a reading step | Change the Python code. The parity tests show the difference |

## Behaviour

The 13 functions: `read_population`, `read_households`, `read_families`, `read_mortality`,
`read_emigration`, `read_tracts`, `data_dictionary`, `questionnaire`, `interview_manual`,
`censobr_cache`, `set_censobr_cache_dir`, `get_censobr_cache_dir`, `import_microdata22`.

```r
library(dplyr)

pop <- censobr::read_population(
  year = 2010, columns = c("abbrev_state", "V0601", "V0010"), add_labels = "pt"
)
pop |> group_by(abbrev_state, V0601) |> summarise(people = sum(V0010)) |> collect()
```

```python
import censobr, duckdb

pop = censobr.read_population(
    year=2010, columns=["abbrev_state", "V0601", "V0010"], add_labels="pt"
)
duckdb.sql("SELECT abbrev_state, V0601, sum(V0010) AS people FROM pop GROUP BY ALL").df()
```

**Same as R**

| Topic | Behaviour |
|---|---|
| Arguments | Same names, order and defaults. `read_population(merge_households=True)` also requires `columns`. A single name can be plain text: `columns="V0601"` |
| Memory | Data are loaded only with `output="pandas"`, or `"arrow"` with labels or the household merge. Column selection, labels and the household merge are part of the query |
| Cache | Same `data_release_{tag}/` folders and file names. The chosen folder is remembered between sessions. `*controlado*` files are never deleted automatically |
| `censobr_cache()` | `delete_file` takes exact file names, `"all"` or `"old"`. Returns the paths of the files left |
| Corrupted file | A downloaded file is removed, and the user is told to run the function again. A `*controlado*` file is kept, and the user is told to import it again. A file counts as corrupted only if a separate DuckDB connection cannot read it either, so a problem with the user's connection never deletes a good file |
| Options | `censobr.options.keep_old_cache` and `censobr.options.useragent` |
| Download | Progress bar when `showProgress=True`, up to 3 attempts for errors 429 and 503, same check for incomplete files |
| Messages | Same text and same `verbose` rules, sent to stderr so they never mix with results. Where R shows R code, Python shows the Python equivalent |
| Warnings | 1960 data and 2022 public version, as Python warnings. `verbose=False` does not hide them, as in R |
| Invalid input | censobr's own error texts, as `ValueError`, also when `year`, `dataset` or `type` is left out. Leaving out `path` or `zip_path` gives Python's usual error, as it gives R's usual error in R. An argument of the wrong type raises `TypeError` |
| 2022 controlled data | Used first when it is in the cache, otherwise the public version with a warning. In Python, the warning also says if a file from an older data release was found and must be imported again. Each language can read a file imported in the other, if both use the same folder and data release |
| Documentation files | Path returned. The file opens only with `verbose=True` in an interactive session |

**Different on purpose**

| Topic | R | Python | Why |
|---|---|---|---|
| Lazy result | Arrow Dataset with dplyr | DuckDB relation, with SQL or its own methods; `output="polars"` gives polars | On the 2022 public population file (21.5 million rows), a labelled count took 86 MB of extra memory in DuckDB and 1.1 GB in polars |
| Showing a result | Column names and types | The first rows, after running the query | DuckDB works this way. Rows shown in a notebook are saved in the notebook file, so a message says so when controlled data are read |
| Result in memory | tibble, labels as text | pandas DataFrame, labels as categories | For 10 labelled columns of the same file, I estimate 25 GB at the peak as text and 0.7 GB as categories, from a test with 4 million rows |
| Failed download or corrupted file | Message and `NULL` | Error with the same text | Proposed default 5 |
| `delete_file="all"` | Deletes the whole cache folder | Deletes only the `data_release_*` folders in it | The user may keep other files there |
| Old releases, once per session | Deletes every release except its own, in any cache folder | Deletes only older ones, and only in its own default folder. Elsewhere it says how much space they use and how to delete them | R may be using the same folder |
| Household merge | Writes a temporary file | Stays part of the query. If memory runs out, DuckDB says so when the query runs | No temporary file. Opening the merged 2022 population file took 0.04 s in my test |
| Repeated warnings | At every call, and twice for a merged 1960 read | Once per line of code | Python's standard behaviour |

**Sharing one cache folder between R and Python** (goes into the Python help text and article)

- Point both packages to it with `set_censobr_cache_dir()`. Until then, Python does not see a 2022 file
  imported in R. The Python warning about the public version says this too.
- Keep both packages on the same data release. Otherwise R may delete the files of the other one, unless
  `options(censobr.keep_old_cache = TRUE)` is set in R.
- Never use a cloud-synced folder for controlled data. The R help already says this.

## Repository

```
censobr/
├── R/  man/  tests/  vignettes/  DESCRIPTION ...   # R package, stays here for now
├── python-package/
│   ├── pyproject.toml  uv.lock  README.md  CHANGELOG.md  PARITY.md  LICENSE
│   ├── censobr/          # the package; _api.py and extdata/ are generated
│   ├── helpers/          # export_from_r.R, python_side.yml
│   └── tests/
├── vignettes/articles/   # python.qmd, for the website only
└── .github/workflows/    # three new Python workflows
```

**While rOpenSci reviews the package**

- Changes to R are made on the review branch. To bring one into `main`, I start a short branch from `main`,
  merge the review branch into it, run the export, update Python, and open the pull request.
- `main` is never merged into the review branch, because that would add Python to it.
- An urgent CRAN fix also starts on the review branch. A new data release waits until the review is over.

**Python pull requests never touch** `R/`, `man/`, `tests/`, `DESCRIPTION`, `NAMESPACE` or the five
vignettes. **They do change these files outside `python-package/`:**

- `.Rbuildignore`: add `^python-package$` and `^vignettes/articles$`, so CRAN never receives these files.
- `.gitignore`: add `.venv/`, `dist/`, `__pycache__/`, `.pytest_cache/`. It already ignores any folder
  called `docs`, so the Python package must not have one.
- `.gitattributes`: fixed line endings for the generated files. Otherwise Windows and Linux would
  produce different files and CI would report false changes.
- R workflows (`R-CMD-check`, `R-CMD-check-CRAN`, `test-coverage`, `pkgcheck`): skip changes that only
  touch `python-package/`. pkgcheck alone takes 70 to 80 minutes. `main` has no required checks, so a
  skipped workflow blocks nothing.
- `pkgdown.yaml`: add the `quarto` R package, and skip changes that do not affect the website.
  `pkgdown/_pkgdown.yml`: add a Python menu.
- `codecov.yml` and `test-coverage.yaml`: separate `r` and `python` coverage, as in geocodebr.
- `README.md`: R and Python badges and a Python section, with the first version on PyPI.
- `.github/CONTRIBUTING.md`: include the Python package in the statement on AI use, and tell R contributors
  the one command to run.
- `CLAUDE.md` and `.claude/rules/`: a Python section, and geobr's `cross-language-parity.md` and
  `python-package-conventions.md`, adapted.

**Practical points**

- Keep the Python virtual environment outside the repo (`UV_PROJECT_ENVIRONMENT`). Otherwise `R CMD build`
  copies it before dropping ignored files, and Dropbox syncs it. geobr's has 6,731 files (318 MB).
- R keeps `v1.0.0` tags and `NEWS.md`. Python uses `python-v0.1.0` tags and its own `CHANGELOG.md`, and its
  GitHub releases are not marked "Latest".

## Inside the Python package

| Module | Job | R counterpart |
|---|---|---|
| `_api.py` (generated) | The 13 public functions | `NAMESPACE`, `man/` |
| `_registry.py` | Reads `registry.json` | `R/availability.R`, `R/onLoad.R` |
| `_cache.py` | Cache functions, old releases | `R/cache.R` |
| `_download.py` | Download, retries, progress bar | `download_file()` in `R/utils.R` |
| `_messages.py`, `_errors.py` | Texts, warning and error classes | `R/utils.R` |
| `_labels.py` | Turns `labels.csv` into SQL `CASE` expressions | `R/add_labels_*.R` |
| `_read.py` | The six readers and the household merge | `R/read_*.R`, `open_censobr_data()`, `R/merge_household.R` |
| `_documentation.py` | Dictionary, questionnaire, manual | `R/data_dictionary.R`, `R/docs_*.R` |
| `_import22.py` | `import_microdata22()` | `R/import_microdata22_controlado.R` |

- **Readers** build one SQL text over the file paths and pass it to DuckDB:

  ```sql
  SELECT <requested columns, with labels>
  FROM (SELECT <columns and key> FROM read_parquet('…population…')) AS main
  LEFT JOIN (SELECT <key and columns not in main, with labels>
             FROM read_parquet('…households…')) AS hh
    ON main.P0100 = hh.D0100
  ```

  Columns that exist in both tables come from the main table only, as in R. The keys per census are those
  in `R/merge_household.R`. Paths and names are quoted, because a folder name can contain an apostrophe.
- **Connection.** The result uses DuckDB's default connection, which is what makes
  `duckdb.sql("… FROM pop")` work. The help text explains two cases, and tests cover them:
  - Code with several threads needs one `duckdb.cursor()` per thread. On DuckDB 2.0.1, 115 of 120 queries
    failed when eight threads shared one connection, and none failed with a cursor each.
  - People with their own DuckDB database attach it to the default connection with `ATTACH`.

  A third case gets its own error message. If the user ran `duckdb.execute()` and has not read all the rows,
  DuckDB 2.0 refuses to open anything else on that connection, so `read_*()` would fail with a DuckDB error.
  censobr explains it and says to read the remaining rows first.
- **Temporary files.** When memory runs short, DuckDB writes to a `.tmp` folder in the current directory,
  which may be a Dropbox or git folder. censobr points it to a private temporary folder whenever it
  opens a file and finds the default, unless the user has chosen one. Once is not enough: closing the
  default connection brings `.tmp` back. DuckDB cannot switch once `.tmp` is in use. In that case,
  censobr refuses to open controlled data and asks the user to restart Python.
- **Downloads** go to a temporary name, different for each process, and are renamed only when complete.
- **2022 import.** On a connection of its own, with a private temporary folder for DuckDB and for the
  unzipped csv files: read them with the exported column types, add the geography columns in the same order
  as R, write Parquet under a temporary name, rename it, and delete the folder. The next import also removes
  folders left behind by a session that was killed.
- **Dependencies**: `duckdb>=2.0.1,<3`, `pandas>=2.2`, `platformdirs>=4.0`, `requests>=2.31`, `tqdm>=4.66`. The
  optional `censobr[polars]` adds `polars>=1.0` and `censobr[arrow]` adds `pyarrow>=15.0`, for `output`. Build with
  hatchling and uv, as in geocodebr.

## Documentation and website

- **Until acceptance**: `vignettes/articles/python.qmd` shows R and Python side by side: install, read,
  filter and summarise, labels, household merge, census tracts, documentation files, sharing one cache
  folder, and how to cite censobr and IBGE. It also covers two habits from R that give other numbers in
  Python: weighted means with missing values, and missing labels in pandas `groupby()`. pkgdown publishes
  the article, but it is not part of the R package.
- **Address**: PR #93 gives R a development version number, so pkgdown publishes `main` under
  `ipea.github.io/censobr/dev/`. The Python article appears there first, and on the main site with the next
  R release. Until then, README and PyPI link to the `/dev/` address.
- **Layout**: start from `r-package/vignettes/busca_por_cep.qmd` in geocodebr. Its code blocks need sideways
  scrolling at laptop width, so here they stack below 1200 px, with code lines under 60 characters.
- **PyPI page**: `python-package/README.md`, with the reference to cite.

## Tests and CI

| Tests | What they cover |
|---|---|
| Offline (default) | Python only, on small files made by the tests: input checks, messages, cache, old releases, failed and interrupted downloads, corrupted files, threads, temporary files |
| `r_parity` | The same call in both languages, also offline: columns, types, rows, values, labels, messages, warnings and errors, for all 19 dataset-years, every merge year and all tract datasets, plus the 2022 import with `inst/extdata/microdata_2022_controlado_fake.zip` |
| `network` | Downloads of small real files: 2010 emigration (0.9 MB) and mortality (2 MB), 2022 public mortality (5.5 MB), 2010 and 2022 tracts (6 to 12 MB). Also checks that `real_columns.csv` matches the data release |

- **Made-up files for `r_parity`.** Real files are too large for CI: the smallest population file has
  340 MB. The tests write small files with the real names into a temporary cache, and both packages read
  them from there. Column names, order and types come from `tests/real_columns.csv`, a list read from the
  headers of the 42 real files (a few hundred KB each). The rows hold every labelled code, an unknown code,
  missing values, and household numbers repeated across municipalities, so a wrong label or merge key
  changes the result.
- **The user's cache and settings are never touched.** R runs with `R_USER_CACHE_DIR` and
  `R_USER_CONFIG_DIR` set to temporary folders, as in `tests/testthat/setup.R` on PR #93. Python tests
  replace the function that returns those folders.

| Workflow | Runs on | What it does |
|---|---|---|
| `python-check.yaml` | Python changes | Offline tests on Linux (Python 3.11 to 3.15), Windows and macOS (oldest and newest), coverage, and one job with the oldest dependencies allowed, outside the lock file |
| `python-parity.yaml` | Changes in `R/`, `man/`, `NAMESPACE`, `DESCRIPTION`, `inst/extdata/` or `python-package/` | Runs the export script and fails on differences, then the `r_parity` and `network` tests |
| The same workflow | Changes in the article, weekly, and before each release | Also runs the Python code of the article (about 1 GB of downloads), with the newest dependencies |
| `python-publish-pypi.yaml` | A `python-v*` tag | Checks that version and tag match, tests, builds, waits for your approval, publishes |

## Phases

Phases 1 to 5 are one pull request each. I stop and report after each phase. Nothing is committed, pushed,
tagged or published without your yes.

**Phase 0. Before coding.** You decide on the four R problems above and take the steps listed near the end. I
draft the new wording on AI use and on the Python package for `CONTRIBUTING.md` and the rOpenSci inquiry. After
PR #93 is merged, I start a branch from `main`, save this plan under a dated name and open a session log.

**Phase 1. Structure, export and first CI.** Create `python-package/`, the root changes, the export script,
`python-check.yaml` and the export check. The DuckDB tests that were to come first are done (see Risks).
*Done when* the export gives the numbers above, and the same files on Windows and Linux; a different label, a
new code and a different message in R each make CI fail with a clear explanation; and the R check still gives
0 errors, 0 warnings and 0 notes, with no Python files in the R tarball.

**Phase 2. Cache, download, messages and errors.**
*Done when* offline tests pass, including an interrupted download, two processes downloading the same file,
a corrupted file of each kind, a good file behind a closed connection, a file still open on Windows, a cache
folder with other files in it, and one laid out as R leaves it.

**Phase 3. Readers, labels and household merge,** with their parity tests.
*Done when* `r_parity` passes for all dataset-years, merge years and tract datasets, a different merge key
makes it fail, and the check on real files under Verification passes.

**Phase 4. Documentation functions and 2022 import, then a first test version.**
*Done when* R reads a file imported in Python, and the reverse, and `PARITY.md` lists no function without code.
I then add the publishing workflow and a short README, and propose test version 0.1.0a1 on PyPI, which also
secures the name.

**Phase 5. Article, examples and README.**
*Done when* the article opens at `ipea.github.io/censobr/dev/articles/python.html`, and CI has run all of its
Python code.

**Phase 6. Release 0.1.0,** once the rOpenSci comments on the R functions are settled.
*Done when* `pip install censobr` in a clean environment runs the README example.

**Phase 7. After rOpenSci accepts.**

- Move the R package to `r-package/` with `git mv`, in one commit with no other change, which keeps the history
  of each file. Do it just before a CRAN release: `install_github("ipea/censobr")` stops working, and the
  README on CRAN must show the new command, `install_github("ipea/censobr", subdir = "r-package")`.
- Give `r-package/` its own `README.md`, because CRAN and pkgdown only look inside the package folder. Point
  the "Source" links in `_pkgdown.yml` to it. geobr did not, and its links are broken.
- Update the R workflows, codecov, `codemeta.json` and the R path in `export_from_r.R`. The pkgcheck GitHub
  Action does not accept a subfolder, so its workflow must first copy the R files to the root of the runner.
- Convert the five vignettes to Quarto, side by side, once `R CMD check` passes with them. 235 CRAN packages
  already use Quarto vignettes, but geocodebr's CRAN version does not yet.

## Risks

| Risk | What we do |
|---|---|
| DuckDB 2.0 is two months old, and my first tests used 1.5.5 | Repeated on 2.0.1 on 25 December 2026, and the design holds. Two details changed, both under "Inside the Python package": the unread `duckdb.execute()` result and the temporary folder |
| rOpenSci reviewers ask for changes in the R functions | Python has only test versions until then, and follows by the route described under Repository |
| Column types change in a new data release, as they did in v0.7.0 | The `network` test compares `real_columns.csv` with the release |
| Someone takes the PyPI name before phase 4 | Registering a publisher does not reserve it. If you want it sooner, we can publish a first test version earlier |
| R contributors do not know Python | They run one R command. For the rest, we update Python in their pull request |

## Verification

1. **R is unaffected.** Run `devtools::check()` in both modes described in `CLAUDE.md`: 0 / 0 / 0. List the
   contents of the built tarball: no Python files.
2. **Generated files are current.** `Rscript python-package/helpers/export_from_r.R` leaves `git diff` empty.
3. **Tests.** `uv run --project python-package pytest python-package/tests -m r_parity`, and the same for the
   `network` and offline tests.
4. **Real files,** by hand before each release (6.5 GB, downloaded once). The 2010 population table would take
   22 GB in R, so both packages count instead of loading tables: rows, and how often each label appears in
   each labelled column, with and without the merge. The weighted population totals must be 94,461,969 (1970,
   `V054`), 119,011,052 (1980, `V604`), 146,815,212 (1991, `V7301`), 169,872,856 (2000, `P001`) and
   190,755,799 (2010, `V0010`).
5. **Clean install.** Build the package, install it in a new environment outside the repo, run the README
   example, import the fake 2022 zip into a temporary cache, and read that cache from R.
6. **Failure cases.** No internet, interrupted download, corrupted file, missing `year`, unknown column, and
   an old release folder. Compare the messages with R.
7. **Website.** Read the article at laptop and phone width.

## Steps only you can take

- Decide on the four R problems.
- Merge PR #93 and keep its branch. Give rOpenSci the address of that branch,
  `github.com/ipea/censobr/tree/ropensci-software-review`. The draft inquiry points to `main` today.
- Approve the new wording on AI use and on the Python package before you post the inquiry. The draft lists
  what the AI assistant did, and would be incomplete.
- Decide how to answer PR #83 (labels in YAML files), which this plan makes unnecessary. I will not post
  anything there.
- On PyPI, register `ipea/censobr` and `python-publish-pypi.yaml` as a trusted publisher. On GitHub, create a
  `pypi` environment that requires your approval.
- Confirm with the co-authors how they want to be listed in the Python package.
- After acceptance, open the pull request that adds censobr and its subfolder to rOpenSci's list of packages
  hosted elsewhere (`not_transferred.json`).

## Not in this plan

- conda-forge, labels in English, and changes to the R functions other than the four fixes above.
- A separate Python reference on the website. The R pages describe the same functions, arguments and
  defaults, and `help()` shows the text in Python. Neither sister package has one.
- A setting to use another DuckDB connection. `ATTACH` covers the common case; add it if users ask.
- A trial on TestPyPI. Test version 0.1.0a1 is already a trial.
