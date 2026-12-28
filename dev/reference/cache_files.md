# Files of censobr in the cache

Files in the directories of data releases, and files that older versions
saved directly in the cache directory. censobr v0.3.0 to v0.5.0 did so
when the user chose a directory, and v0.5.0 stored that choice
permanently. Those are recognised by their exact names, because the user
can have other files in the same place. No version after v0.5.0 does
this, so the names below never have to be updated.

## Usage

``` r
cache_files(cache_dir)
```

## Arguments

- cache_dir:

  String. Path to the cache directory.

## Value

Character. Paths to the files.
