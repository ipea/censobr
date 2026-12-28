"""The six `read_*()` functions."""

from __future__ import annotations

from importlib import import_module
from pathlib import Path
from typing import NamedTuple

from . import _arrow, _polars
from ._cache import CONTROLLED, cache_dir, release_dir
from ._checks import check_available, check_bool, check_text, check_texts, check_year
from ._download import download_file
from ._errors import Census1960Warning, PublicMicrodataWarning
from ._labels import column_sql
from ._messages import inform, quoted, text_of, warn
from ._open import open_parquet, open_sql, quote_name, quote_text, reading
from ._registry import labels, registry

LANGUAGES = ("pt",)
OUTPUTS = ("duckdb", "polars", "arrow", "pandas")
#: Packages that are not installed with censobr
OPTIONAL = {"polars": "polars", "arrow": "pyarrow"}

#: Columns that identify a household, as (main table, household table). A
#: household number is only unique within a municipality, except in 2022.
#: Written by hand from R/merge_household.R. The parity tests compare them
PLACE = [("code_state", "code_state"), ("code_muni", "code_muni")]
MERGE_KEYS = {
    1960: [*PLACE, ("censobr_idhousehold", "censobr_idhousehold")],
    1970: [*PLACE, ("id_household", "id_household")],
    2000: [*PLACE, ("V0300", "V0300")],
    2010: [*PLACE, ("V0300", "V0300")],
}
MERGE_KEYS_2022 = {
    "population": [("P0100", "D0100")],
    "mortality": [("M0100", "D0100")],
}
#: The population files of these years already have the household variables
ALREADY_MERGED = (1980, 1991)


class Download(NamedTuple):
    showProgress: bool
    cache: bool
    verbose: bool


def _file_name(year: int, dataset: str, version: str = "") -> str:
    return f"{year}_{dataset}{version}_{registry()['data_release']}.parquet"


def _download(name: str, how: Download) -> Path:
    facts = registry()
    return download_file(f"{facts['download_url']}{facts['data_release']}/{name}", *how)


def _warn_public(dataset: str) -> None:
    keys = ["warning_public_2022", "public_2022_from_r"]
    old = [
        file
        for file in cache_dir().glob(f"data_release_*/2022_{dataset}.{CONTROLLED}_*")
        if file.parent != release_dir()
    ]
    if old:
        keys.append("public_2022_old_import")
    files = quoted(file.as_posix() for file in sorted(old))
    warn(PublicMicrodataWarning, *keys, n=len(old), files=files)


def _microdata_file(year: int, dataset: str, how: Download, warned: bool) -> Path:
    """Path of the file, downloaded if needed.

    `warned` says that the user already knows that 2022 data are public.
    """
    if year != 2022:
        return _download(_file_name(year, dataset), how)

    # The controlled-access data come first, whatever the value of `cache`:
    # they cannot be downloaded, so there is nothing to refresh
    file = release_dir() / _file_name(year, dataset, f".{CONTROLLED}")
    if file.is_file():
        return file
    if not warned:
        _warn_public(dataset)
    return _download(_file_name(year, dataset, ".publico"), how)


def _check_columns(columns: list[str], available: list[str]) -> None:
    known = set(available)
    absent = [name for name in columns if name not in known]
    if absent:
        raise ValueError(
            text_of("columns_absent", n=len(absent), absent=quoted(absent, '"'))
        )


def _source(file: Path) -> str:
    return f"read_parquet({quote_text(file.as_posix())})"


def _check_output(output) -> None:
    check_text("output", output)
    if output not in OUTPUTS:
        options = ", ".join(f'"{option}"' for option in OUTPUTS)
        raise ValueError(f"`output` must be one of {options}, not {output!r}.")
    if output in OPTIONAL:
        try:
            import_module(OPTIONAL[output])
        except ImportError:
            raise ImportError(
                f'`output="{output}"` needs the {OPTIONAL[output]} package. '
                f'Install it with `pip install "censobr[{output}]"`.'
            ) from None


def _say_controlled(files: list[Path], verbose: bool) -> None:
    if verbose and any(CONTROLLED in file.name for file in files):
        inform("info", "controlled_data")


def _result(sql: str, files: list[Path], output: str):
    """A DuckDB relation, a pyarrow table or a pandas data frame."""
    relation = open_sql(sql, files)
    if output == "duckdb":
        return relation
    with reading(files):
        data = relation.to_arrow_table() if output == "arrow" else relation.df()
    if output == "arrow":
        return data
    # DuckDB returns ordered categories, but most of them have no order
    for name, kind in data.dtypes.items():
        if kind == "category":
            data[name] = data[name].cat.as_unordered()
    return data


def _read_microdata(
    dataset: str,
    year,
    columns,
    add_labels,
    output,
    showProgress,
    cache,
    verbose,
    merge_households=False,
):
    # everything that can be checked before a download of hundreds of MB
    year = check_year(year)
    columns = check_texts("columns", columns)
    if columns == []:
        raise ValueError("`columns` is empty. Use `None` to read all columns.")
    _check_output(output)
    check_bool("showProgress", showProgress)
    check_bool("cache", cache)
    check_bool("verbose", verbose)
    check_bool("merge_households", merge_households)
    if add_labels is not None:
        check_text("add_labels", add_labels)
        if add_labels not in LANGUAGES:
            raise ValueError(f'`add_labels` must be "pt" or `None`, not {add_labels!r}.')
    check_available(year, dataset)
    if merge_households:
        if columns is None and dataset == "population":
            raise ValueError(text_of("merge_needs_columns"))
        check_available(year, "merge_households", "merge_years")

    how = Download(showProgress, cache, verbose)
    main = _microdata_file(year, dataset, how, warned=False)
    main_columns = open_parquet(main).columns

    if merge_households and year in ALREADY_MERGED:
        inform("plain", "already_merged")
        merge_households = False

    household_columns: list[str] = []
    files = [main]
    sources = f"{_source(main)} AS main"
    keys: list[tuple[str, str]] = []
    if merge_households:
        if verbose and dataset == "population":
            inform("info", "merging")
        public = CONTROLLED not in main.name
        households = _microdata_file(year, "households", how, warned=public)
        files.append(households)
        keys = MERGE_KEYS_2022[dataset] if year == 2022 else MERGE_KEYS[year]
        # a column that both tables have comes from the main one
        in_main = set(main_columns)
        household_columns = [
            name for name in open_parquet(households).columns if name not in in_main
        ]
        conditions = " AND ".join(
            f"main.{quote_name(a)} = households.{quote_name(b)}" for a, b in keys
        )
        sources += f" LEFT JOIN {_source(households)} AS households ON {conditions}"

    available = [*main_columns, *household_columns]
    if columns is not None:
        _check_columns(columns, available)
    # a column asked for twice comes once, as in R
    names = available if columns is None else list(dict.fromkeys(columns))

    codes = labels(dataset, year) if add_labels else {}
    household_codes = labels("households", year) if add_labels else {}
    in_households = set(household_columns)

    if year == 1960:
        warn(Census1960Warning, "warning_1960")
    _say_controlled(files, verbose)

    if output == "polars":
        data = _polars.scan(main)
        if merge_households:
            wanted = [name for name in names if name in in_households]
            data = _polars.add_households(data, households, keys, wanted)
        return _polars.select(
            data,
            {
                name: (household_codes if name in in_households else codes).get(name)
                for name in names
            },
        )

    if output == "arrow" and add_labels is None and not merge_households:
        return _arrow.scan(main, columns=None if columns is None else names)

    selected = []
    for name in names:
        table, labelled = "main", codes
        if name in in_households:
            table, labelled = "households", household_codes
        selected.append(column_sql(table, name, labelled, output != "duckdb"))
    data = _result(f"SELECT {', '.join(selected)} FROM {sources}", files, output)
    if output == "arrow" and add_labels is None:
        # pyarrow has no lazy merge, so these data are in memory
        return _arrow.in_memory(data)
    return data


def read_population(**arguments):
    return _read_microdata("population", **arguments)


def read_households(**arguments):
    return _read_microdata("households", **arguments)


def read_families(**arguments):
    return _read_microdata("families", **arguments)


def read_mortality(**arguments):
    return _read_microdata("mortality", **arguments)


def read_emigration(**arguments):
    return _read_microdata("emigration", **arguments)


def read_tracts(year, dataset, output, showProgress, cache, verbose):
    year = check_year(year)
    _check_output(output)
    check_bool("showProgress", showProgress)
    check_bool("cache", cache)
    check_bool("verbose", verbose)
    check_available(year, "tracts")

    options = registry()["tracts_datasets"][str(year)]
    if dataset is None:
        raise ValueError(
            text_of("arg_not_declared", arg="dataset", options=quoted(options, ""))
        )
    check_text("dataset", dataset)
    if dataset.lower() not in [option.lower() for option in options]:
        raise ValueError(
            text_of("missing_datasets", datasets_available=", ".join(options))
        )

    how = Download(showProgress, cache, verbose)
    file = _download(_file_name(year, f"tracts_{dataset.lower()}"), how)
    if output in ("polars", "arrow"):
        open_parquet(file)  # says if the file is corrupted
        return (_polars if output == "polars" else _arrow).scan(file)
    return _result(f"SELECT * FROM {_source(file)}", [file], output)
