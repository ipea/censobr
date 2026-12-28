---
paths:
  - "python-package/**"
  - "R/**/*.R"
  - "NAMESPACE"
---

# Python Package Standards (`python-package/`)

**censobr is one package in two languages.** Users expect the same functions, arguments, data, labels and
messages. R is the source, and Python follows.

## Generated files: never edit by hand

`censobr/_api.py`, `censobr/extdata/registry.json`, `censobr/extdata/labels.csv` and `tests/r_messages.json`
come from `helpers/export_from_r.R`. To change them, change the R code or `helpers/python_side.yml` (types,
examples, and wording that only fits R), and run from the repository root:

```bash
Rscript python-package/helpers/export_from_r.R           # write
Rscript python-package/helpers/export_from_r.R --check   # compare only, as in CI
```

## Rules

- A function without Python code is listed in `PARITY.md` with the reason. A test checks it both ways.
- `output` (`"duckdb"`, `"polars"`, `"arrow"`, `"pandas"`) replaces `as_data_frame` of R, on purpose. It is set
  under `renamed` in `python_side.yml`. `"arrow"` is a pyarrow Dataset (`_arrow.py`), and a Table only with
  `add_labels`. With the household merge, the Dataset is in memory, because pyarrow has no lazy merge.
- `output="polars"` reads the files with polars (`_polars.py`). Never use `relation.pl(lazy=True)`: joining two
  results fails and can block DuckDB's connection.
- `path` and `zip_path` are never in `declared_by_user`: turning a left-out `path` into `None` would silently
  reset the user's cache folder.
- Results use DuckDB's default connection. Results opened on separate cursors cannot be joined with
  `a.join(b)`.
- Never delete `*controlado*` files, or anything in the cache folder outside the `data_release_v<x.y.z>` folders.
- `pyproject.toml` and `uv.lock` change together (`uv lock --project python-package`).

## Commands

Keep the virtual environment outside the repository. Otherwise `R CMD build` copies it and Dropbox syncs it.

```bash
export UV_PROJECT_ENVIRONMENT=<a folder outside the repo>
uv run --project python-package --locked pytest python-package/tests
```

Tests marked `r_parity` need R, and tests marked `network` download files. Neither runs by default. No test
touches the user's real cache or settings.
