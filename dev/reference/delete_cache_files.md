# Delete files from the cache

[`unlink()`](https://rdrr.io/r/base/unlink.html) reports a failure
instead of throwing, which matters because this also runs inside a
`read_*()` call: a file still open in the session is not an error the
user can act on there.

## Usage

``` r
delete_cache_files(files)
```

## Arguments

- files:

  Character. Paths to the files.

## Value

Character. The files that could not be deleted.
