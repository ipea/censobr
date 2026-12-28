# censobr for Python

Download microdata, census tract data and documentation of Brazil's population
censuses, from 1960 to 2022. This is the Python version of the R package
[censobr](https://github.com/ipea/censobr), with the same functions and data, and
almost the same arguments.

**This is a test version.** Functions may still change before version 0.1.0.

## Installation

```bash
pip install censobr
```

It needs Python 3.11 or newer.

## Example

The population of Brazil in 2010, by state and sex:

```python
import censobr
import duckdb

pop = censobr.read_population(
    year=2010,
    columns=["abbrev_state", "V0601", "V0010"],
    add_labels="pt",
)

duckdb.sql("""
    SELECT abbrev_state, V0601 AS sex, sum(V0010) AS people
    FROM pop
    GROUP BY ALL
    ORDER BY ALL
""").df()
```

The first call downloads the file (822 MB) and keeps it for the next ones.
`V0601` is sex and `V0010` is the sample weight. To see what each variable
means, use `censobr.data_dictionary(2010, "microdata")`.

`read_*()` functions return a [DuckDB](https://duckdb.org/docs/stable/clients/python/overview)
relation: a query that has not run yet. This way, you can work with data larger
than the memory of your computer. The argument `output` gives other types:

| `output` | Result | In memory? |
|---|---|---|
| `"duckdb"` (default) | DuckDB relation | No, until you call e.g. `.df()` |
| `"polars"` | polars `LazyFrame` | No, until you call `.collect()` |
| `"arrow"` | pyarrow `Dataset` | No, until you call e.g. `.to_table()` |
| `"arrow"` with `add_labels` | pyarrow `Table` | Yes, so choose `columns` to keep it small |
| `"pandas"` | pandas `DataFrame` | Yes, so choose `columns` to keep it small |

With `output="arrow"` and `merge_households=True`, the data are always in memory.

Two of these options need another package: `pip install "censobr[polars]"` or
`pip install "censobr[arrow]"`.

## Functions

| | |
|---|---|
| Microdata | `read_population()`, `read_households()`, `read_families()`, `read_mortality()`, `read_emigration()` |
| Census tracts | `read_tracts()` |
| Documentation | `data_dictionary()`, `questionnaire()`, `interview_manual()` |
| Files on your computer | `censobr_cache()`, `set_censobr_cache_dir()`, `get_censobr_cache_dir()` |
| Controlled-access data of 2022 | `import_microdata22()` |

Differences from R are listed in
[PARITY.md](https://github.com/ipea/censobr/blob/main/python-package/PARITY.md).

For more examples, with R and Python side by side, see the
[article on the website](https://ipea.github.io/censobr/dev/articles/python.html).

## Citation

If you use censobr, please cite:

> Pereira, R. H. M., & Barbosa, R. J. (2026). censobr: Fácil Acesso aos Dados dos
> Censos Demográficos Brasileiros. *Dados*, 69(1), e20240150.
> <https://doi.org/10.1590/dados.2026.69.1.006>

Please also cite IBGE as the source of the data, e.g. "Fonte: IBGE, Censo
Demográfico 2010".

censobr is developed by a team at the Institute for Applied Economic Research
(Ipea), Brazil.
