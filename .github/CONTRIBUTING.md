# Contributing to censobr

Thank you for your interest in improving **censobr**! This document explains how to report problems,
suggest changes and submit code. Everyone taking part in this project agrees to follow our
[Code of Conduct](CODE_OF_CONDUCT.md).

You are welcome to write issues and pull requests in English or Portuguese.

## Reporting a bug or asking a question

Open an [issue](https://github.com/ipea/censobr/issues). For a bug, please include:

- a minimal reproducible example, ideally made with the [reprex](https://reprex.tidyverse.org/) package;
- the output of `sessionInfo()` and your `censobr` version (`packageVersion("censobr")`);
- the census `year` and function involved.

Many problems come from an interrupted download leaving a corrupt file in the local cache. Before
reporting a bug, try deleting the cached file with `censobr_cache(delete_file = "<file name>")` and
running your code again.

**Problems with the data itself** (wrong values, wrong labels, missing variables) are especially
welcome. Please tell us the year, data set and variable, and, if you can, point to the page of the
IBGE data dictionary or questionnaire that shows the correct value.

## Proposing a change

For anything bigger than a typo, please open an issue first so we can agree on the approach before
you spend time on it.

1. Fork the repository and create a branch from `main`.
2. Make your change. If it is user-facing, add a bullet to `NEWS.md` under the development version.
3. Add or update tests in `tests/testthat/`.
4. Run the checks described below.
5. Open a pull request that links the issue.

## Development notes

- **Documentation is generated.** `man/` and `NAMESPACE` are produced by
  [roxygen2](https://roxygen2.r-lib.org/). Edit the roxygen comments in `R/` and run
  `devtools::document()`; never edit `man/*.Rd` or `NAMESPACE` by hand.
- **Tests and examples download data.** Most tests download files from GitHub Releases and are
  skipped on CRAN. To run them all, set `NOT_CRAN=true`:

  ```r
  devtools::check(cran = FALSE, env_vars = c(NOT_CRAN = "true"))
  ```

- **Keep the data lazy.** `read_*()` functions return an Arrow `Dataset` by default, so users can
  work with data larger than memory. Do not add steps that silently load data into memory.
- **The data release is a separate decision.** The data files come from releases of
  [`ipea/censobr_prep_data`](https://github.com/ipea/censobr_prep_data), pinned in `R/onLoad.R`.
  Changing that pin re-downloads every user's cache, so it is decided by the maintainers at release
  time. Please do not change it in a pull request.
- **Value labels must be traceable.** Changes to `add_labels_*()` must match the IBGE data
  dictionary for that census year; please cite it in your pull request.
- **The Python package follows the R code.** The functions, help text and value labels in
  `python-package/` are generated from the R package. If you change `R/` or the help pages, run this from
  the root of the repository and commit the files it changes. You only need R, with the packages dplyr,
  jsonlite and yaml:

  ```
  Rscript python-package/helpers/export_from_r.R
  ```

  If the change also needs new Python code, we can write it in your pull request.
- **Style.** Follow the existing code style, use `<-` for assignment, and use
  [cli](https://cli.r-lib.org/) for messages, warnings and errors.

## Use of generative AI

Since August 2026, censobr's maintainers have used an AI coding assistant (Anthropic's Claude, via
Claude Code) for parts of the package's development. The configuration and instructions given to
the assistant are public in this repository: [`CLAUDE.md`](../CLAUDE.md), [`MEMORY.md`](../MEMORY.md)
and [`.claude/`](../.claude/). Reports from its work are in [`quality_reports/`](../quality_reports/).
The assistant was used to:

- optimise a few internal functions and look for bugs;
- improve test coverage, by writing additional unit and regression tests;
- check the value labels of `add_labels_*()` against IBGE's data dictionaries for every census
  year, and fix the mismatches it found. Each fix is covered by a regression test in
  `tests/testthat/test_labels_*.R`; the audit reports are in `quality_reports/`;
- adapt the labellers when categorical columns changed from text to integer codes in data release
  v0.7.0;
- prepare the package's submission to rOpenSci software peer review;
- assist with the data-preparation pipeline in
  [`ipea/censobr_prep_data`](https://github.com/ipea/censobr_prep_data), whose assistant
  configuration is also public in that repository.

The package design, the API, the data pipeline and the data-release policy were designed by the
human authors. Every AI-assisted change was reviewed by the maintainer before it was merged. For the
value labels in particular, the maintainer personally checked a sample of labels for several dozen
variables against the IBGE data dictionaries.

**If you use AI tools in a contribution,** please say so in your pull request, describe what they
were used for, and confirm that you have reviewed and tested the result yourself. You are
responsible for every line you submit.
