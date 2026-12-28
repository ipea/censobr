# Design of censobr

This document explains the main design decisions behind **censobr**, and
why they were made. These decisions were made by the package authors.
For how AI tools were used in the package’s development, see the
[contributing
guide](https://ipea.github.io/censobr/dev/CONTRIBUTING.html#use-of-generative-ai).

## Goal

Make every Brazilian population census since 1960 usable with one line
of R code, with the same function arguments, harmonised variables and
geography codes, even on a laptop that cannot hold the data in memory.

## 1. Data are prepared once, outside the package

IBGE’s original files differ from census to census in format
(fixed-width text, csv, Excel), layout, variable names and types.
Converting them is slow and needs care, so it is done once, by an open
pipeline in
[`ipea/censobr_prep_data`](https://github.com/ipea/censobr_prep_data),
and not on each user’s machine. The pipeline publishes one Parquet file
per census year and data set as a GitHub release. censobr itself only
downloads, caches and reads these files.

This keeps the package small and fast, and lets data fixes reach users
without a new package version. The cost is that users rely on the
prepared files, so every change to them is documented in the package
NEWS, and the pipeline code is public.

## 2. A single, explicit data-release pin

`R/onLoad.R` sets one data-release tag (e.g. `v1.0.0`). It decides every
download URL and the name of the cache subdirectory
(`data_release_<tag>`). Changing it is a deliberate release decision:
users then download the new files, and files of older releases are
removed from the cache. The package version and the data release are
separate decisions.

Old releases are removed after the first successful download of a
session, not when the package loads, so a failed download never leaves
users with neither the old files nor the new ones. censobr lists and
deletes only its own files, because the cache can be any folder the user
chose: everything in the `data_release_v<x.y.z>` directories, and the
files that versions up to v0.5.0 saved directly in the cache, recognised
by their exact names. Only releases older than the current one are
removed. Files imported by
[`import_microdata22()`](https://ipea.github.io/censobr/dev/reference/import_microdata22.md)
are never removed automatically, since they cannot be downloaded again.
Users can opt out with `options(censobr.keep_old_cache = TRUE)`.

## 3. Larger than memory by default

The `read_*()` functions return a lazy Arrow `Dataset`, not a
`data.frame`. Users filter, select and summarise with familiar {dplyr}
verbs, and only the result is loaded into memory with `collect()`.
Column selection (`columns`) and value labels (`add_labels`) are applied
lazily too. `as_data_frame = TRUE` is available but opt-in.

Merging household variables into person-level data
(`merge_households = TRUE`) streams the data through DuckDB in a
temporary database and writes the result to a temporary Parquet file, so
that a wide person-level table never has to pass through memory.

## 4. One interface for every census

All `read_*()` functions share the same arguments (`year`, `columns`,
`add_labels`, `as_data_frame`, `showProgress`, `cache`, `verbose`),
documented once in shared roxygen templates. No function assumes a
default year. Which years each data set covers is registered in one
place (`R/availability.R`).

All data sets carry the same geography columns as
[{geobr}](https://github.com/ipea/geobr), so census data can be joined
to official maps directly.

## 5. Value labels are traceable to IBGE’s dictionaries

Categorical variables keep IBGE’s original codes. `add_labels = "pt"`
adds the Portuguese labels from IBGE’s data dictionaries. Every label is
meant to match the dictionary of that census year; regression tests in
`tests/testthat/test_labels_*.R` check the mappings, and audit reports
are kept in `quality_reports/`.

## 6. Controlled-access data stay with the user

The full 2022 sample microdata are released by IBGE only under
controlled access. censobr never downloads or redistributes them.
[`import_microdata22()`](https://ipea.github.io/censobr/dev/reference/import_microdata22.md)
reads the zip file a user obtained from IBGE and writes a local Parquet
copy into that user’s cache, so the data can be read like any other
year. See the [2022 microdata
vignette](https://ipea.github.io/censobr/articles/microdata_2022.html)
for the user’s obligations under IBGE’s terms.

## 7. Fail gracefully when downloads fail

Following CRAN policy, a failed download (no internet, a file missing
from the server, an incomplete file) gives an informative message and
returns `NULL` invisibly, instead of an error. Incomplete downloads are
deleted so they are not mistaken for valid cached files.
