# Set custom cache directory for censobr files

Set custom directory for caching files from the censobr package. The
user only needs to run this function once. This set directory is
persistent across R sessions.

## Usage

``` r
set_censobr_cache_dir(path, verbose = TRUE)
```

## Arguments

- path:

  String. The path to an existing directory. Use `path = NULL` to go
  back to the default directory.

- verbose:

  A logical. Whether the function should print informative messages.
  Defaults to `TRUE`.

## Value

The path to the cache directory, invisibly. Called for its side effect
of recording that path for future sessions.

## Details

If you import the 2022 controlled-access microdata with
[`import_microdata22()`](https://ipea.github.io/censobr/dev/reference/import_microdata22.md),
do not set the cache directory inside a cloud-synced or shared folder
(e.g. Dropbox, OneDrive, Google Drive or a network drive): IBGE's terms
of use do not allow these data to be kept where others can reach them.

## See also

Other Cache data:
[`censobr_cache()`](https://ipea.github.io/censobr/dev/reference/censobr_cache.md),
[`get_censobr_cache_dir()`](https://ipea.github.io/censobr/dev/reference/get_censobr_cache_dir.md)

## Examples

``` r

# keep the current setting, to restore it at the end
old_dir <- get_censobr_cache_dir()

# Set custom cache directory
tempd <- tempdir()
set_censobr_cache_dir(path = tempd)
#> ℹ censobr files will be cached at /tmp/RtmpGUNtgV.

# back to the default path
set_censobr_cache_dir(path = NULL)
#> ℹ censobr files will be cached at /home/runner/.cache/R/censobr.

# restore the previous setting
set_censobr_cache_dir(path = old_dir)
#> ℹ censobr files will be cached at /home/runner/.cache/R/censobr.
```
