# Safely use arrow to open a Parquet file

This function handles some failure modes, including if the Parquet file
is corrupted. A corrupted downloaded file is removed, so the next call
downloads it again. A corrupted controlled-access file (`*controlado*`)
is never removed: it cannot be downloaded, only imported again from the
IBGE zip file with
[`import_microdata22()`](https://ipea.github.io/censobr/dev/reference/import_microdata22.md).

## Usage

``` r
arrow_open_dataset(filename)
```

## Arguments

- filename:

  A local Parquet file

## Value

An
[`arrow::Dataset`](https://arrow.apache.org/docs/r/reference/Dataset.html),
or `invisible(NULL)` if the file cannot be opened.
