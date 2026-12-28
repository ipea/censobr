# Working with 2022 microdata

## Why the 2022 census is different

For every census up to 2010, the microdata are openly available, and
**{censobr}** downloads them for you already processed. The sample
microdata of the 2022 census are not: IBGE releases them as *dados
controlados*, under controlled access. **{censobr}** is therefore not
allowed to redistribute them, and there is no file for the package to
download on your behalf.

What the package can do is read the file **you** obtained from IBGE and
store it in the local **{censobr}** cache, in the same format and under
the same naming convention as every other census year. That is what
[`import_microdata22()`](https://ipea.github.io/censobr/dev/reference/import_microdata22.md)
is for.

## Step 1. Get the data from IBGE

Request and download the 2022 sample microdata from IBGE at
<https://microdados.ibge.gov.br/>. Download the version of the data
saved in **`.csv`** format.

The file you receive is a single `.zip` holding one subdirectory per
state, each with four tables:

| File in the zip | Content    |
|-----------------|------------|
| `Domicilios`    | households |
| `Familia`       | families   |
| `Mortalidade`   | mortality  |
| `Pessoas`       | population |

## Step 2. Import it

Once you have downloaded the original zip file with the data, you only
need to pass the path to the zip file to
[`import_microdata22()`](https://ipea.github.io/censobr/dev/reference/import_microdata22.md).
Here’s an example using a tiny *fake* data set with the same structure
as the IBGE file.

``` r

library(censobr)

# path to the zip file with the raw data 
fake_zip <- system.file(
  "extdata/microdata_2022_controlado_fake.zip",
  package = "censobr"
  )

censobr::import_microdata22(zip_path = fake_zip)
```

The function unzips the file, read each of the four tables, adds
geography columns following the {geobr} convention, and save the data
sets as `.parquet` files in the **{censobr}** cache directory. Depending
on your machine this takes a few minutes, most of it spent on the
`Pessoas` table.

And the data can be read back with
[censobr](https://github.com/ipea/censobr) using the familiar verbs:

``` r

pop <- censobr::read_population(year = 2022)

fam <- censobr::read_families(year = 2022)

hou <- censobr::read_households(year = 2022)

mor <- censobr::read_mortality(year = 2022)
```

## Keep the original zip file

After that the tables sit in the cache and are read from disk, with no
further processing. The data imported via
[`import_microdata22()`](https://ipea.github.io/censobr/dev/reference/import_microdata22.md)
lives in the cache directory even if censobr updates to a new data
release. This means you only need to import the data **once**.

Nonetheless, we strongly recommend you **store the original `.zip` from
IBGE somewhere safe** in case you need to import that data again.

**Your obligations under IBGE’s terms**. The Parquet files are a local
working copy for your own analysis. IBGE’s terms still apply to this
local copy: do not share or redistribute the files, and do not keep your
cache directory in a cloud-synced or shared folder (e.g. Dropbox,
OneDrive or a network drive). To use the controlled-access microdata you
must follow the *Termo de Compromisso de Confidencialidade e
Responsabilidade* from IBGE you must have signed.

## Deleting the imported data

The imported files are never deleted automatically, not even when
**{censobr}** moves to a new data release. To delete them, for example
when your project ends, run:

``` r

# exact names of the imported files in the cache
cached <- basename(censobr::censobr_cache(list_files = FALSE))
imported <- cached[grepl("controlado", cached, fixed = TRUE)]

censobr::censobr_cache(delete_file = imported)
```
