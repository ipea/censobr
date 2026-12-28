# Manage cached files from the censobr package

Manage cached files from the censobr package

## Usage

``` r
censobr_cache(
  list_files = TRUE,
  print_tree = FALSE,
  delete_file = NULL,
  verbose = TRUE
)
```

## Arguments

- list_files:

  Logical. Whether to print a message with the address of all censobr
  data sets cached locally. Defaults to `TRUE`.

- print_tree:

  Logical. Whether the cache files should be printed in a tree-like
  format. This parameter only works if `list_files = TRUE`. Defaults to
  `FALSE`.

- delete_file:

  Character. The exact name of one or more cached files to delete,
  including the extension, e.g. `"2010_mortality_v1.0.0.parquet"`. Names
  are matched exactly, not as patterns, so a partial name deletes
  nothing. Run `censobr_cache()` to see the names of the cached files.
  Defaults to `NULL`, so that no file is deleted. Two values are read as
  keywords: `delete_file = "all"` deletes all files of censobr,
  including microdata imported with
  [`import_microdata22()`](https://ipea.github.io/censobr/dev/reference/import_microdata22.md),
  and `delete_file = "old"` deletes only the files cached from previous
  data releases.

- verbose:

  A logical. Whether the function should print informative messages.
  Defaults to `TRUE`.

## Value

Invisibly, a character vector with the paths of the files still in the
cache directory, after any deletion. It is empty if the cache is empty.
Messages list the cached files and report what was deleted.

## Details

censobr caches data in a directory versioned by data release, so a new
data release does not read files downloaded from the previous one. Files
from previous releases are deleted automatically after the first
successful download of a session, and can be deleted at any time with
`delete_file = "old"`. Set `options(censobr.keep_old_cache = TRUE)` to
keep them, for example to go on working with an older data release.
Microdata imported with
[`import_microdata22()`](https://ipea.github.io/censobr/dev/reference/import_microdata22.md)
are never deleted automatically, because censobr cannot download them
again.

Other files that you keep in the cache directory are not listed or
deleted. The exception are the folders named after a data release, such
as `data_release_v1.0.0`: they belong to censobr, which can delete any
file in them, so do not save your own files there. Older versions of
censobr saved files directly in the cache directory. These files are
listed, and can be deleted by name or with `delete_file = "all"`, but
not with `delete_file = "old"`.

## See also

Other Cache data:
[`get_censobr_cache_dir()`](https://ipea.github.io/censobr/dev/reference/get_censobr_cache_dir.md),
[`set_censobr_cache_dir()`](https://ipea.github.io/censobr/dev/reference/set_censobr_cache_dir.md)

## Examples

``` r
# list all files cached
censobr_cache(list_files = TRUE)
#> ℹ No censobr files are cached.

# delete a particular file, by its exact name
censobr_cache(delete_file = '2010_mortality_v1.0.0.parquet')
#> ℹ No censobr files are cached.
```
