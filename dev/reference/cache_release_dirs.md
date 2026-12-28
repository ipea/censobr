# Directories of data releases in the cache

The cache directory can be any directory the user chose with
[`set_censobr_cache_dir()`](https://ipea.github.io/censobr/dev/reference/set_censobr_cache_dir.md),
so only its subdirectories named exactly `data_release_v<x.y.z>` are
taken as belonging to censobr.

## Usage

``` r
cache_release_dirs(cache_dir)
```

## Arguments

- cache_dir:

  String. Path to the cache directory.

## Value

Character. Paths to the directories.
