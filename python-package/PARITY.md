# Differences from the R package

The functions, arguments, defaults, help text, value labels and census years
come from the R code, through `helpers/export_from_r.R`.

## Functions without code

None. If a function is added in R before its Python code is written, it is
listed here with the reason. The tests check it.

| Function | Reason |
|---|---|

## Different on purpose

| Topic | R | Python |
|---|---|---|
| Failed download, corrupted file | Message and `NULL` | `CensobrDownloadError` or `CensobrCorruptedFileError`, with the same text |
| Files that `censobr_cache()` lists and deletes | Those in the `data_release_v<x.y.z>` folders, and those that R versions 0.3.0 to 0.5.0 saved directly in the cache folder | Only those in the `data_release_v<x.y.z>` folders |
| Older data releases, once per session, after a successful download | Deleted from the cache folder in use | Deleted only from the default folder of Python. In a folder the user chose, a message says how much space they use |
| `set_censobr_cache_dir("data")`, a relative path | Saved as it is | Saved as an absolute path |
| Default cache folder | That of R | That of Python. Use `set_censobr_cache_dir()` to share one |
| `options(censobr.keep_old_cache = TRUE)` | `options()` | `censobr.options.keep_old_cache = True` |
| Lazy result | Arrow Dataset | DuckDB relation. Printing it shows rows, not only column names |
| Type of the result | `as_data_frame = FALSE` or `TRUE` | `output="duckdb"`, `"polars"`, `"arrow"` or `"pandas"` |
| `as_data_frame = TRUE`, `output="pandas"` | tibble, labels as text | pandas DataFrame, labels as unordered categories, in the order of the codes |
| `output="arrow"` | The lazy result is an Arrow Dataset | pyarrow Dataset. With labels, a pyarrow Table, in memory, with the labels as a dictionary. With the household merge, a Dataset in memory |
| `output="polars"` | Does not exist | polars LazyFrame, labels as an Enum, in the order of the codes |
| `columns = character(0)` | A table with no columns | An error |
| 1960 or 2022 warning | At every call | Once for each line of code, as Python does |
| Household merge | Written to a temporary file | Part of the query, with nothing written |
| `import_microdata22()`, csv files on disk | All tables at once | One table at a time |
| `import_microdata22()`, no csv file for a table | An error while reading, after saving the tables before it | An error before saving anything |
