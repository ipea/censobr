# Import controlled-access microdata of the 2022 census into censobr cache

Import controlled-access microdata of the sample component of Brazil's
2022 Population Census ("dados controlados") from a zip file obtained
from IBGE, convert the `csv` files it contains into Parquet, and save
them in the local `censobr` cache directory.

Unlike the microdata of previous censuses, the 2022 controlled-access
microdata are distributed by IBGE under controlled access and cannot be
redistributed by `censobr` directly. Users need to request the data
directly from IBGE at <https://microdados.ibge.gov.br/> and run this
function once on the zip file they receive from IBGE. From then on, the
data are available locally like any other data set cached by the censobr
package, and no download is attempted.

One Parquet file is written per table, following the file naming
convention used by `censobr`:

|                       |                                                     |
|-----------------------|-----------------------------------------------------|
| Table in the zip file | File written to the cache                           |
| `Domicilios`          | `2022_households.controlado_<data release>.parquet` |
| `Familia`             | `2022_families.controlado_<data release>.parquet`   |
| `Mortalidade`         | `2022_mortality.controlado_<data release>.parquet`  |
| `Pessoas`             | `2022_population.controlado_<data release>.parquet` |

After that the tables sit in the cache and are read from disk, with no
further processing. The data imported via `import_microdata22()` lives
in the cache directory even if censobr updates to a new data release.
This means you only need to import the data **once**. Nonetheless, we
strongly recommend you **store the original `.zip` from IBGE somewhere
safe** in case you need to import that data again.

The conversion to Parquet is a local working copy for your own analysis;
the original zip from IBGE is not modified. The extracted `csv` files
are deleted when the import finishes. To delete the imported data from
your cache, pass the exact names of these files to
`censobr_cache(delete_file = ...)`; the vignette
[`vignette("microdata_2022", package = "censobr")`](https://ipea.github.io/censobr/dev/articles/microdata_2022.md)
shows how. See IBGE's *Notas metodológicas 03/2026* on the statistical
confidentiality of the 2022 census microdata. Remember that to use the
controlled-access microdata you must follow the *Termo de Compromisso de
Confidencialidade e Responsabilidade* from IBGE you must have signed.

## Usage

``` r
import_microdata22(zip_path, verbose = TRUE)
```

## Arguments

- zip_path:

  String. Path to the local zip file with the controlled-microdata of
  the 2022 census sample saved, as provided by IBGE. The original file
  is expected to hold one subdirectory per state, each containing the
  `csv` files of the `Domicilios`, `Familia`, `Mortalidade` and
  `Pessoas` tables.

- verbose:

  A logical. Whether the function should print informative messages.
  Defaults to `TRUE`.

## Value

Returns `NULL` invisibly and prints message. The function is called for
its side effect of writing Parquet files to the `censobr` cache
directory, whose location can be checked with
[`get_censobr_cache_dir()`](https://ipea.github.io/censobr/dev/reference/get_censobr_cache_dir.md).

## Examples

``` r
# use a temporary cache dir, so this example does not touch your real cache
old_cache_dir <- censobr::get_censobr_cache_dir()
censobr::set_censobr_cache_dir(fs::path_temp("censobr_example"), verbose = FALSE)

# path to a fake zip file shipped with the package, with the same structure
# as the real one. **The real zip file has to be requested from IBGE**
path_to_zip <- system.file(
  "extdata/microdata_2022_controlado_fake.zip",
  package = "censobr"
)

# import controlled-access microdata 2022
censobr::import_microdata22(zip_path = path_to_zip)
#> ℹ Unzipping files to temporary directory
#> ℹ Saving Domicilios microdata.
#> ℹ Saving Familia microdata.
#> ℹ Saving Mortalidade microdata.
#> ℹ Saving Pessoas microdata.
#> ℹ Finished saving 2022 controlled-microdata to cache dir at: /tmp/RtmpGUNtgV/censobr_example/data_release_v1.0.0

# check files in cache dir
censobr::censobr_cache()
#> ℹ Files currently cached:
#> /tmp/RtmpGUNtgV/censobr_example/data_release_v1.0.0/2022_families.controlado_v1.0.0.parquet
#> /tmp/RtmpGUNtgV/censobr_example/data_release_v1.0.0/2022_households.controlado_v1.0.0.parquet
#> /tmp/RtmpGUNtgV/censobr_example/data_release_v1.0.0/2022_mortality.controlado_v1.0.0.parquet
#> /tmp/RtmpGUNtgV/censobr_example/data_release_v1.0.0/2022_population.controlado_v1.0.0.parquet

# restore your previous cache dir
censobr::set_censobr_cache_dir(old_cache_dir, verbose = FALSE)
```
