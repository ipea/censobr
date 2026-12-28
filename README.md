# censobr: Download Data from Brazil's Population Census <img align="right" src="man/figures/logo.png?raw=true" alt="logo" width="180">

[![CRAN
   status](https://www.r-pkg.org/badges/version/censobr)](https://CRAN.R-project.org/package=censobr)
[![CRAN/METACRAN Total
   downloads](https://cranlogs.r-pkg.org/badges/grand-total/censobr?color=blue)](https://CRAN.R-project.org/package=censobr) [![Codecov test
coverage](https://codecov.io/gh/ipea/censobr/branch/main/graph/badge.svg)](https://app.codecov.io/gh/ipea/censobr?branch=main)
[![Lifecycle:
     stable](https://img.shields.io/badge/lifecycle-stable-brightgreen.svg)](https://lifecycle.r-lib.org/articles/stages.html#stable)
[![Project Status: Active – The project has reached a stable, usable state and is being actively developed.](https://www.repostatus.org/badges/latest/active.svg)](https://www.repostatus.org/#active)
[![R-CMD-check](https://github.com/ipea/censobr/actions/workflows/R-CMD-check.yaml/badge.svg?branch=main)](https://github.com/ipea/censobr/actions?query=branch%3Amain)
[![pkgcheck](https://github.com/ipea/censobr/actions/workflows/pkgcheck.yaml/badge.svg?branch=main)](https://github.com/ipea/censobr/actions/workflows/pkgcheck.yaml)
[![Paper](https://img.shields.io/badge/DOI-10.1590%2Fdados--2026--69--1--006-blue)](https://doi.org/10.1590/dados.2026.69.1.006x)


**{censobr}** is an R package to download data from Brazil's Population Census. It provides a very simple and efficient way to download and read the data sets and documentation of all the population censuses taken in and after 1960 in the country. The package is built on top of the [Arrow platform](https://arrow.apache.org/docs/r/), which allows users to work with larger-than-memory census data using [{dplyr} familiar functions](https://arrow.apache.org/docs/r/articles/arrow.html#analyzing-arrow-data-with-dplyr).



## Installation

```R
# install from CRAN
install.packages("censobr")

# or use the development version with latest features
utils::remove.packages('censobr')
remotes::install_github("ipea/censobr")
library(censobr)
```


## Basic usage

The package currently includes 6 main functions to download & read census data:

1. `read_population()`
2. `read_households()`
3. `read_mortality()`
4. `read_families()`
5. `read_emigration()`
6. `read_tracts()`

**{censobr}** also includes a few support functions to help users navigate the documentation Brazilian censuses, providing convenient information on data variables and methodology:

7. `data_dictionary()`
8. `questionnaire()`
9. `interview_manual()`

Finally, the package includes three functions to help users manage the data cached locally.

10. `censobr_cache()` 
11. `set_censobr_cache_dir()`
12. `get_censobr_cache_dir()`

And one function to bring in the controlled-access microdata of the 2022 census, which users obtain directly from IBGE (see [below](#controlled-access-microdata-of-the-2022-census)):

13. `import_microdata22()`


The syntax of all **{censobr}** functions to read data operate on the same logic so it becomes intuitive to download any data set using a single line of code. Like this:

```
read_population(
  year,             # year of reference
  columns,          # select columns to read
  add_labels,       # add labels to categorical variables
  merge_households, # bring in household-level variables
  as_data_frame,    # return an Arrow DataSet or a data.frame
  showProgress,     # show download progress bar
  cache,            # cache data for faster access later
  verbose           # whether to print informative messages
  )
```

***Note:*** all data sets in **{censobr}** are enriched with geography columns following the name standards of the [{geobr} package](https://github.com/ipea/geobr/) to help data manipulation and integration with spatial data from {geobr}. The added columns are: `c(‘code_muni’, ‘code_state’, ‘abbrev_state’, ‘name_state’, ‘code_region’, ‘name_region’, ‘code_weighting’)`.

### Data cache

The first time the user runs a function, **{censobr}** will download the file and store it locally. This way, the data only needs to be downloaded once. When the `cache` parameter is set to `TRUE` (Default), the function will read the cached data, which is much faster. 

- `censobr_cache()`: can be used to list and/or delete data files cached locally
- `set_censobr_cache_dir()`: can be used to set custom cache directory for **{censobr}** files
- `get_censobr_cache_dir()`: returns the path of the cache directory in use



## Larger-than-memory Data

Microdata of Brazilian census are often too big to load in users' RAM memory. To avoid this problem, **{censobr}** will by default return an [Arrow Dataset](https://arrow.apache.org/docs/r/articles/arrow.html#tabular-data-in-arrow), which can be analyzed like a regular `data.frame` using the `dplyr` package without loading the full data to memory.


More info in the package [vignette](https://ipea.github.io/censobr/).


## About the data

Brazil's Population Census (*Censo Demográfico*) is carried out roughly every ten 
years by the Brazilian Institute of Geography and Statistics ([IBGE](https://www.ibge.gov.br/)), 
the national statistical office. The original files are available from IBGE's 
[microdata portal](https://microdados.ibge.gov.br/) and [file server](https://ftp.ibge.gov.br/Censos/), 
but they come in different formats, layouts and variable names from census to census.

**{censobr}** gives access to:

- **Microdata** of the census sample, for people, households, families, deaths 
and emigrants, from 1960 to 2022 (availability varies by year; see each function's 
documentation);
- **Census tract data**, for 2000, 2010 and 2022;
- **Documentation**: data dictionaries, questionnaires and interview manuals.


### Data provenance

The data sets read by **{censobr}** are prepared from IBGE's original public files 
by an open pipeline in the [`ipea/censobr_prep_data`](https://github.com/ipea/censobr_prep_data) 
repository. It harmonises column names and types across census years, adds geography 
columns compatible with [{geobr}](https://github.com/ipea/geobr/), fixes documented 
inconsistencies, and saves each data set as a Parquet file in a versioned data 
release. The changes in each data release are listed in the package 
[NEWS](https://ipea.github.io/censobr/news/index.html). These files are not official 
IBGE products, and results may differ slightly from IBGE's published tables.

IBGE's public census data can be freely reused and redistributed provided IBGE is 
credited as the source (Brazil's Open Data Policy, [Decreto nº 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm)). 
**If you use data from {censobr}, please cite IBGE as the original source of the data**, 
as well as the package (see the Credits section below). See the [data terms of use](https://github.com/ipea/censobr_prep_data#data-licence-and-terms-of-use).


## Controlled-access microdata of the 2022 census

For 2022, IBGE releases the full sample microdata only under controlled access, 
so **{censobr}** cannot download or redistribute it. Researchers request the data 
from IBGE at [microdados.ibge.gov.br](https://microdados.ibge.gov.br/) and must 
sign IBGE's *Termo de Compromisso de Confidencialidade e Responsabilidade*. Once 
you have the zip file from IBGE, `import_microdata22()` converts it into a local 
Parquet copy in your **{censobr}** cache, and the `read_*()` functions then use 
it. See the [2022 microdata vignette](https://ipea.github.io/censobr/articles/microdata_2022.html).


## Data ethics and privacy

**{censobr}** only gives access to data that IBGE has released, and does not try 
to identify individuals or households. The public microdata were de-identified by 
IBGE before release.


## Contributing to censobr

Contributions are welcome. Please read the [contributing guide](.github/CONTRIBUTING.md) 
before opening an issue or a pull request. Everyone taking part in this project 
agrees to follow the [rOpenSci Code of Conduct](https://ropensci.org/code-of-conduct/).

**Use of generative AI.** The maintainers have used an AI coding assistant in 
parts of the package's development, including checking value labels against IBGE's 
data dictionaries. Every change was reviewed by the maintainers. See the 
[contributing guide](.github/CONTRIBUTING.md#use-of-generative-ai) for what it was 
used for and how it was checked, and [DESIGN.md](DESIGN.md) for the package's design decisions.

#### Faster dependency builds (optional)

Setting up a development environment means installing the packages used by the test suite and by `devtools`, and some of them (notably `duckdb` and `arrow`) compile C++ code from source, which can take a long time on Linux. Two settings speed this up a lot. Neither is required by the package itself. The commands below are for Linux; macOS and Windows are covered further down.

##### Linux

**1. Parallel compilation.** By default `make` compiles one file at a time. Create `~/.R/Makevars` and tell it to use several cores (leave one or two free; each `duckdb` compile job can use 1-2 GB of memory):

```make
MAKEFLAGS = -j6
```

**2. Compiler cache with [ccache](https://ccache.dev/).** `ccache` stores compiled objects, so reinstalling or updating a package you have already built takes seconds. Install it (e.g. `sudo apt install ccache`), then point R at it in the same `~/.R/Makevars`. Take the compiler names from `R CMD config CC`, `CXX`, `CXX17` and `CXX20`, since they differ between systems:

```make
CC    = ccache x86_64-linux-gnu-gcc
CXX   = ccache x86_64-linux-gnu-g++ -std=gnu++20
CXX17 = ccache x86_64-linux-gnu-g++
CXX20 = ccache x86_64-linux-gnu-g++
```

Optionally, set the cache size and make R's timestamped headers cacheable in `~/.config/ccache/ccache.conf`:

```ini
max_size = 10G
compression = true
sloppiness = include_file_ctime,include_file_mtime,time_macros
```

Do not add the `ccache` lines before `ccache` is installed, otherwise every package compilation fails. Use `ccache -s` to check the hit rate, and remove the lines (or the file) to go back to the default toolchain. These settings apply to every R package you install, not only **{censobr}**.

##### macOS

CRAN provides precompiled binaries for macOS, so you only need this when a package has to be built from source (for example when a binary is not yet available for your R version). The steps are the same as on Linux, with a different compiler and installer. You need the Xcode command line tools (`xcode-select --install`).

```bash
brew install ccache        # Homebrew
```

Then in `~/.R/Makevars`, using the compilers reported by `R CMD config CC` and `R CMD config CXX` (usually `clang` and `clang++`):

```make
MAKEFLAGS = -j6

CC    = ccache clang
CXX   = ccache clang++
CXX17 = ccache clang++
CXX20 = ccache clang++
```

Use `sysctl -n hw.ncpu` to see how many cores you have. If R was installed from CRAN and you use Homebrew's `ccache`, make sure `ccache` is on the `PATH` seen by R (`Sys.which("ccache")`); on Apple Silicon it lives in `/opt/homebrew/bin`.

##### Windows

CRAN also provides binaries for Windows, so this is only needed for packages built from source. Source builds require [Rtools](https://cran.r-project.org/bin/windows/Rtools/) matching your R version. The user-level file is `Makevars.ucrt` (R 4.2 and later; `Makevars.win` on older versions) inside the `.R` folder of your home directory, i.e. `%USERPROFILE%\Documents\.R\Makevars.ucrt`, or `~/.R/Makevars.ucrt` as seen from R (check with `path.expand("~")`).

```make
MAKEFLAGS = -j6
```

To add `ccache`, install it inside Rtools from the Rtools shell (`pacman -S mingw-w64-ucrt-x86_64-ccache`) or with a package manager such as `scoop install ccache`, and make sure it is on the `PATH` that R uses (`Sys.which("ccache")`). Then prefix the compilers reported by `R CMD config CC` and `R CMD config CXX` in the same file, for example:

```make
CC  = ccache gcc
CXX = ccache g++
```

Use `Sys.getenv("NUMBER_OF_PROCESSORS")` to see how many cores you have.

> The macOS and Windows instructions follow the documentation of R, Rtools and ccache but were not tested by the maintainers. If a step does not work on your system, please open an issue.

-----

#### **Related projects**

As far as we know, **{censobr}** is the only R package that gives harmonised access to the census **microdata** and **census tract data** of every Brazilian census since 1960, with their documentation, in a format that works with larger-than-memory data. Other R packages give access to IBGE data, and complement **{censobr}**:

- [{geobr}](https://github.com/ipea/geobr/): official spatial data sets of Brazil, our sister package. **{censobr}** data use {geobr} geography codes, so the two can be joined directly.
- [{ibger}](https://docs.ropensci.org/ibger/) and [{sidrar}](https://CRAN.R-project.org/package=sidrar): aggregate tables from IBGE's SIDRA API, including census tables. Use them for published aggregates; use **{censobr}** for microdata, census tract data and custom tabulations.
- [{PNADcIBGE}](https://CRAN.R-project.org/package=PNADcIBGE): microdata of IBGE's continuous household survey (PNAD Contínua), not the census.
- [{datazoom.social}](https://CRAN.R-project.org/package=datazoom.social): several Brazilian social surveys.
- [{basedosdados}](https://CRAN.R-project.org/package=basedosdados): client for the Base dos Dados data lake, which hosts many Brazilian public data sets in Google BigQuery and needs a Google Cloud account.
- [microdadosBrasil](https://github.com/lucasmation/microdadosBrasil) used to read the microdata of several Brazilian public data sets, but it has been discontinued.

#### **Similar packages for other countries**

- Bolivia: [censosbo](https://lab-tecnosocial.github.io/censosbo/)
- Canada: [cancensus](https://mountainmath.github.io/cancensus/)
- Chile: [censo2017](https://docs.ropensci.org/censo2017/)
- US: [tidycensus](https://walker-data.com/tidycensus/)
- World: [ipumsr](https://tech.popdata.org/ipumsr/)


## Credits <a href="https://www.ipea.gov.br"><img align="right" src="man/figures/ipea_logo.png" alt="IPEA" width="300" /></a>

Original Census data is collected by the Brazilian Institute of Geography and 
Statistics (IBGE). The **{censobr}** package is developed by a team at the 
Institute for Applied Economic Research (Ipea), Brazil. When you use data from 
**{censobr}**, please cite IBGE as the source of the data (e.g. "Fonte: IBGE, 
Censo Demográfico 2010") and cite the package. In R, `citation("censobr")` gives 
the reference below:

- Pereira, R. H., & Barbosa, R. J. (2026). {censobr}: Fácil Acesso aos Dados dos Censos Demográficos Brasileiros. Dados, 69(1), e20240150. https://doi.org/10.1590/dados.2026.69.1.006


```

@article{pereira2026censobr,
  title={$\{$censobr$\}$: F{\'a}cil Acesso aos Dados dos Censos Demogr{\'a}ficos Brasileiros},
  author={Pereira, Rafael HM and Barbosa, Rog{\'e}rio Jer{\^o}nimo},
  journal={Dados},
  volume={69},
  number={1},
  pages={e20240150},
  year={2026},
  url = "https://doi.org/10.1590/dados.2026.69.1.006",
  publisher={SciELO Brasil}
}
```




