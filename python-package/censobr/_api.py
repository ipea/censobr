"""Public functions of censobr.

Generated from the R package by helpers/export_from_r.R. Do not edit by hand:
change the R code or helpers/python_side.yml, and run the script again.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from . import _impl
from ._declare import declare

if TYPE_CHECKING:
    from pathlib import Path

    import duckdb
    import pandas
    import polars
    import pyarrow.dataset

__all__ = [
    "censobr_cache",
    "data_dictionary",
    "get_censobr_cache_dir",
    "import_microdata22",
    "interview_manual",
    "questionnaire",
    "read_emigration",
    "read_families",
    "read_households",
    "read_mortality",
    "read_population",
    "read_tracts",
    "set_censobr_cache_dir",
]


def censobr_cache(
    list_files: bool = True,
    print_tree: bool = False,
    delete_file: str | list[str] | None = None,
    verbose: bool = True,
) -> list[str]:
    r"""Manage cached files from the censobr package.

    Parameters
    ----------
    list_files : bool
        Whether to print a message with the address of all censobr data sets cached
        locally. Defaults to `True`.
    print_tree : bool
        Whether the cache files should be printed in a tree-like format. This
        parameter only works if `list_files=True`. Defaults to `False`.
    delete_file : str | list[str] | None
        The exact name of one or more cached files to delete, including the
        extension, e.g. `"2010_mortality_v1.0.0.parquet"`. Names are matched
        exactly, not as patterns, so a partial name deletes nothing. Run
        `censobr_cache()` to see the names of the cached files. Defaults to `None`,
        so that no file is deleted. Two values are read as keywords:
        `delete_file="all"` deletes all files of censobr, including microdata
        imported with `import_microdata22()`, and `delete_file="old"` deletes only
        the files cached from previous data releases.
    verbose : bool
        Whether the function should print informative messages. Defaults to `True`.

    Returns
    -------
    `list[str]`

    The paths of the files still in the cache directory, after any deletion. It is
    empty if the cache is empty. Messages list the cached files and report what was
    deleted.

    Notes
    -----
    censobr caches data in a directory versioned by data release, so a new data
    release does not read files downloaded from the previous one. Files from
    previous releases are deleted automatically after the first successful download
    of a session, but only from the default cache directory of the Python package.
    In a directory that you chose, a message says how much space they use. They can
    be deleted at any time with `delete_file="old"`. Set
    `censobr.options.keep_old_cache = True` to keep them, for example to go on
    working with an older data release. Microdata imported with
    `import_microdata22()` are never deleted automatically, because censobr cannot
    download them again.

    Other files that you keep in the cache directory are not listed or deleted. The
    exception are the folders named after a data release, such as
    `data_release_v1.0.0`: they belong to censobr, which can delete any file in
    them, so do not save your own files there. Files that old versions of the R
    package saved directly in the cache directory are not listed or deleted either.

    Examples
    --------
    >>> import censobr
    >>> # list all files cached
    >>> censobr.censobr_cache(list_files=True)
    >>> # delete a particular file, by its exact name
    >>> censobr.censobr_cache(delete_file="2010_mortality_v1.0.0.parquet")
    """
    return _impl.censobr_cache(
        list_files=list_files,
        print_tree=print_tree,
        delete_file=delete_file,
        verbose=verbose,
    )


@declare("year", "dataset")
def data_dictionary(
    year: int,
    dataset: str,
    showProgress: bool = True,
    cache: bool = True,
    verbose: bool = True,
) -> str:
    r"""Data dictionary of Brazil's census data.

    Open on a browser the data dictionary of Brazil's census data.

    Parameters
    ----------
    year : int
        Year of reference in the format `yyyy`. Available years depend on `dataset`:
        for `"microdata"`, 1960, 1970, 1980, 1991, 2000, 2010, 2022; for `"tracts"`,
        1970, 1980, 1991, 2000, 2010, 2022.
    dataset : str
        Character (case insensitive). The type of data dictionary to be opened,
        either `"microdata"` or `"tracts"`. With `"microdata"`, the function opens a
        single Excel file with the data dictionary of all variables of the
        microdata, available for every census since 1960. With `"tracts"`, it opens
        the data dictionary of the census tract-level aggregate data, available
        since 1970.
    showProgress : bool
        Defaults to `True` display download progress bar. The progress bar only
        reflects only the downloading time, not the time to load the data to memory.
    cache : bool
        Whether the function should read the data cached locally, which is much
        faster. Defaults to `True`. The first time the user runs the function,
        `censobr` will download the file and store it locally so that the file only
        needs to be download once. If `False`, the function will download the data
        again and overwrite the local file.
    verbose : bool
        Whether the function should print informative messages. Defaults to `True`.

    Returns
    -------
    `str`

    Returns the path to the downloaded file. When `verbose=True` and the session is
    interactive, the file is also opened.

    Examples
    --------
    >>> import censobr
    >>> censobr.data_dictionary(year=2010, dataset="microdata")
    >>> censobr.data_dictionary(year=2022, dataset="tracts")
    """
    return _impl.data_dictionary(
        year=year,
        dataset=dataset,
        showProgress=showProgress,
        cache=cache,
        verbose=verbose,
    )


def get_censobr_cache_dir() -> str:
    r"""Get path to cache directory for censobr files.

    Get the path to the cache directory currently being used for for the censobr
    files

    Returns
    -------
    `str`

    Path to cache dir

    Examples
    --------
    >>> import censobr
    >>> censobr.get_censobr_cache_dir()
    """
    return _impl.get_censobr_cache_dir()


def import_microdata22(
    zip_path: str | Path,
    verbose: bool = True,
) -> None:
    r"""Import controlled-access microdata of the 2022 census into censobr cache.

    Import controlled-access microdata of the sample component of Brazil's 2022
    Population Census ("dados controlados") from a zip file obtained from IBGE,
    convert the `csv` files it contains into Parquet, and save them in the local
    `censobr` cache directory.

    Unlike the microdata of previous censuses, the 2022 controlled-access microdata
    are distributed by IBGE under controlled access and cannot be redistributed by
    `censobr` directly. Users need to request the data directly from IBGE at
    https://microdados.ibge.gov.br/ and run this function once on the zip file they
    receive from IBGE. From then on, the data are available locally like any other
    data set cached by the censobr package, and no download is attempted.

    One Parquet file is written per table, following the file naming convention used
    by `censobr`:

        Table in the zip file | File written to the cache
        `Domicilios` | `2022_households.controlado_<data release>.parquet`
        `Familia` | `2022_families.controlado_<data release>.parquet`
        `Mortalidade` | `2022_mortality.controlado_<data release>.parquet`
        `Pessoas` | `2022_population.controlado_<data release>.parquet`

    After that the tables sit in the cache and are read from disk, with no further
    processing. censobr never deletes the imported files automatically. When censobr
    updates to a new data release, you need to import the data again, so we strongly
    recommend you store the original `.zip` from IBGE somewhere safe.

    The conversion to Parquet is a local working copy for your own analysis; the
    original zip from IBGE is not modified. The extracted `csv` files are deleted
    when the import finishes. To delete the imported data from your cache, pass the
    exact names of these files to `censobr_cache(delete_file=...)`. See IBGE's
    *Notas metodológicas 03/2026* on the statistical confidentiality of the 2022
    census microdata. Remember that to use the controlled-access microdata you must
    follow the *Termo de Compromisso de Confidencialidade e Responsabilidade* from
    IBGE you must have signed.

    Parameters
    ----------
    zip_path : str | Path
        Path to the local zip file with the controlled-microdata of the 2022 census
        sample saved, as provided by IBGE. The original file is expected to hold one
        subdirectory per state, each containing the `csv` files of the `Domicilios`,
        `Familia`, `Mortalidade` and `Pessoas` tables.
    verbose : bool
        Whether the function should print informative messages. Defaults to `True`.

    Returns
    -------
    `None`

    Returns `None` and prints messages. The function is called for its side effect
    of writing Parquet files to the `censobr` cache directory, whose location can be
    checked with `get_censobr_cache_dir()`.

    Examples
    --------
    >>> import censobr
    >>> censobr.import_microdata22(zip_path="path/to/the/file_from_IBGE.zip")
    >>> population = censobr.read_population(year=2022)
    """
    return _impl.import_microdata22(
        zip_path=zip_path,
        verbose=verbose,
    )


@declare("year")
def interview_manual(
    year: int,
    showProgress: bool = True,
    cache: bool = True,
    verbose: bool = True,
) -> str:
    r"""Interview manual of the data collection of Brazil's censuses.

    Open on a browser the interview manual of the data collection of Brazil's
    censuses

    Parameters
    ----------
    year : int
        Year of reference in the format `yyyy`. Available years: 1960, 1970, 1980,
        1991, 2000, 2010, 2022.
    showProgress : bool
        Defaults to `True` display download progress bar. The progress bar only
        reflects only the downloading time, not the time to load the data to memory.
    cache : bool
        Whether the function should read the data cached locally, which is much
        faster. Defaults to `True`. The first time the user runs the function,
        `censobr` will download the file and store it locally so that the file only
        needs to be download once. If `False`, the function will download the data
        again and overwrite the local file.
    verbose : bool
        Whether the function should print informative messages. Defaults to `True`.

    Returns
    -------
    `str`

    Returns the path to the downloaded file. When `verbose=True` and the session is
    interactive, the file is also opened.

    Examples
    --------
    >>> import censobr
    >>> censobr.interview_manual(year=2010)
    """
    return _impl.interview_manual(
        year=year,
        showProgress=showProgress,
        cache=cache,
        verbose=verbose,
    )


@declare("year", "type")
def questionnaire(
    year: int,
    type: str,
    showProgress: bool = True,
    cache: bool = True,
    verbose: bool = True,
) -> str:
    r"""Questionnaires used in the data collection of Brazil's censuses.

    Open on a browser the questionnaire used in the data collection of Brazil's
    censuses

    Parameters
    ----------
    year : int
        Year of reference in the format `yyyy`. Available years: 1960, 1970, 1980,
        1991, 2000, 2010, 2022.
    type : str
        The type of questionnaire used in the survey, whether the `"long"` one used
        in the sample component of the census, or the `"short"` one, which is
        answered by more households. Options include `["long", "short"]`.
    showProgress : bool
        Defaults to `True` display download progress bar. The progress bar only
        reflects only the downloading time, not the time to load the data to memory.
    cache : bool
        Whether the function should read the data cached locally, which is much
        faster. Defaults to `True`. The first time the user runs the function,
        `censobr` will download the file and store it locally so that the file only
        needs to be download once. If `False`, the function will download the data
        again and overwrite the local file.
    verbose : bool
        Whether the function should print informative messages. Defaults to `True`.

    Returns
    -------
    `str`

    Returns the path to the downloaded file. When `verbose=True` and the session is
    interactive, the file is also opened.

    Examples
    --------
    >>> import censobr
    >>> censobr.questionnaire(year=2010, type="long")
    """
    return _impl.questionnaire(
        year=year,
        type=type,
        showProgress=showProgress,
        cache=cache,
        verbose=verbose,
    )


@declare("year")
def read_emigration(
    year: int,
    columns: str | list[str] | None = None,
    add_labels: str | None = None,
    merge_households: bool = False,
    output: str = "duckdb",
    showProgress: bool = True,
    cache: bool = True,
    verbose: bool = True,
) -> duckdb.DuckDBPyRelation | polars.LazyFrame | pyarrow.dataset.Dataset | pyarrow.Table | pandas.DataFrame:
    r"""Download microdata of emigration records from Brazil's census.

    Download microdata of emigration records from Brazil's census. Data collected in
    the sample component of the questionnaire.

    Parameters
    ----------
    year : int
        Year of reference in the format `yyyy`. Available years: 2010.
    columns : str | list[str] | None
        Names of the columns to keep, as a list or as a single text. The rest of the
        columns are not read. Defaults to `None` and read all columns.
    add_labels : str | None
        Whether the function should add labels to the responses of categorical
        variables. When `add_labels="pt"`, the function adds labels in Portuguese.
        Defaults to `None`.
    merge_households : bool
        Indicate whether the function should merge household variables to the output
        data. Defaults to `False`. If `True`, `columns` can also include the names
        of columns of the households data set that should be kept.
    output : str
        Type of the result: `"duckdb"` (default) for a DuckDB relation, `"polars"`
        for a polars `LazyFrame`, `"arrow"` for a pyarrow `Dataset`, or `"pandas"`
        for a pandas `DataFrame`. The first three allow users to work with
        larger-than-memory data. `"pandas"` loads all of the selected columns to
        memory. So does `"arrow"` with labels, which gives a pyarrow `Table`, or
        with household variables. `"polars"` needs `pip install "censobr[polars]"`,
        and `"arrow"` needs `pip install "censobr[arrow]"`.
    showProgress : bool
        Defaults to `True` display download progress bar. The progress bar only
        reflects only the downloading time, not the time to load the data to memory.
    cache : bool
        Whether the function should read the data cached locally, which is much
        faster. Defaults to `True`. The first time the user runs the function,
        `censobr` will download the file and store it locally so that the file only
        needs to be download once. If `False`, the function will download the data
        again and overwrite the local file.
    verbose : bool
        Whether the function should print informative messages. Defaults to `True`.

    Returns
    -------
    `duckdb.DuckDBPyRelation | polars.LazyFrame | pyarrow.dataset.Dataset |
    pyarrow.Table | pandas.DataFrame`

    A DuckDB relation, a polars `LazyFrame`, a pyarrow `Dataset` (a `Table` with
    labels) or a pandas `DataFrame`, depending on `output`. With labels, a column is
    text in DuckDB, an `Enum` in polars, a dictionary in pyarrow and a category in
    pandas. A `LazyFrame` is a query that has not run yet, and `.collect()` runs it.
    A relation is also a query that has not run yet. Use its variable name in
    `duckdb.sql()`, or its own methods, such as `.filter()`, `.aggregate()` and
    `.df()`. Printing a relation runs the query and shows its first rows. Code with
    several threads needs a `duckdb.cursor()` in each of them. To use tables of your
    own DuckDB database in the same query, open it with `duckdb.sql("ATTACH ...")`.

    Examples
    --------
    >>> import censobr
    >>> emigration = censobr.read_emigration(year=2010, showProgress=False)
    """
    return _impl.read_emigration(
        year=year,
        columns=columns,
        add_labels=add_labels,
        merge_households=merge_households,
        output=output,
        showProgress=showProgress,
        cache=cache,
        verbose=verbose,
    )


@declare("year")
def read_families(
    year: int,
    columns: str | list[str] | None = None,
    add_labels: str | None = None,
    output: str = "duckdb",
    showProgress: bool = True,
    cache: bool = True,
    verbose: bool = True,
) -> duckdb.DuckDBPyRelation | polars.LazyFrame | pyarrow.dataset.Dataset | pyarrow.Table | pandas.DataFrame:
    r"""Download microdata of family records from Brazil's census.

    Download microdata of family records from Brazil's census. Data collected in the
    sample component of the questionnaire.

    Parameters
    ----------
    year : int
        Year of reference in the format `yyyy`. Available years: 2000, 2022.
    columns : str | list[str] | None
        Names of the columns to keep, as a list or as a single text. The rest of the
        columns are not read. Defaults to `None` and read all columns.
    add_labels : str | None
        Whether the function should add labels to the responses of categorical
        variables. When `add_labels="pt"`, the function adds labels in Portuguese.
        Defaults to `None`.
    output : str
        Type of the result: `"duckdb"` (default) for a DuckDB relation, `"polars"`
        for a polars `LazyFrame`, `"arrow"` for a pyarrow `Dataset`, or `"pandas"`
        for a pandas `DataFrame`. The first three allow users to work with
        larger-than-memory data. `"pandas"` loads all of the selected columns to
        memory. So does `"arrow"` with labels, which gives a pyarrow `Table`, or
        with household variables. `"polars"` needs `pip install "censobr[polars]"`,
        and `"arrow"` needs `pip install "censobr[arrow]"`.
    showProgress : bool
        Defaults to `True` display download progress bar. The progress bar only
        reflects only the downloading time, not the time to load the data to memory.
    cache : bool
        Whether the function should read the data cached locally, which is much
        faster. Defaults to `True`. The first time the user runs the function,
        `censobr` will download the file and store it locally so that the file only
        needs to be download once. If `False`, the function will download the data
        again and overwrite the local file.
    verbose : bool
        Whether the function should print informative messages. Defaults to `True`.

    Returns
    -------
    `duckdb.DuckDBPyRelation | polars.LazyFrame | pyarrow.dataset.Dataset |
    pyarrow.Table | pandas.DataFrame`

    A DuckDB relation, a polars `LazyFrame`, a pyarrow `Dataset` (a `Table` with
    labels) or a pandas `DataFrame`, depending on `output`. With labels, a column is
    text in DuckDB, an `Enum` in polars, a dictionary in pyarrow and a category in
    pandas. A `LazyFrame` is a query that has not run yet, and `.collect()` runs it.
    A relation is also a query that has not run yet. Use its variable name in
    `duckdb.sql()`, or its own methods, such as `.filter()`, `.aggregate()` and
    `.df()`. Printing a relation runs the query and shows its first rows. Code with
    several threads needs a `duckdb.cursor()` in each of them. To use tables of your
    own DuckDB database in the same query, open it with `duckdb.sql("ATTACH ...")`.

    Examples
    --------
    >>> import censobr
    >>> families = censobr.read_families(year=2000, showProgress=False)
    """
    return _impl.read_families(
        year=year,
        columns=columns,
        add_labels=add_labels,
        output=output,
        showProgress=showProgress,
        cache=cache,
        verbose=verbose,
    )


@declare("year")
def read_households(
    year: int,
    columns: str | list[str] | None = None,
    add_labels: str | None = None,
    output: str = "duckdb",
    showProgress: bool = True,
    cache: bool = True,
    verbose: bool = True,
) -> duckdb.DuckDBPyRelation | polars.LazyFrame | pyarrow.dataset.Dataset | pyarrow.Table | pandas.DataFrame:
    r"""Download microdata of household records from Brazil's census.

    Download microdata of household records from Brazil's census. Data collected in
    the sample component of the questionnaire.

    Parameters
    ----------
    year : int
        Year of reference in the format `yyyy`. Available years: 1960, 1970, 1980,
        1991, 2000, 2010, 2022.
    columns : str | list[str] | None
        Names of the columns to keep, as a list or as a single text. The rest of the
        columns are not read. Defaults to `None` and read all columns.
    add_labels : str | None
        Whether the function should add labels to the responses of categorical
        variables. When `add_labels="pt"`, the function adds labels in Portuguese.
        Defaults to `None`.
    output : str
        Type of the result: `"duckdb"` (default) for a DuckDB relation, `"polars"`
        for a polars `LazyFrame`, `"arrow"` for a pyarrow `Dataset`, or `"pandas"`
        for a pandas `DataFrame`. The first three allow users to work with
        larger-than-memory data. `"pandas"` loads all of the selected columns to
        memory. So does `"arrow"` with labels, which gives a pyarrow `Table`, or
        with household variables. `"polars"` needs `pip install "censobr[polars]"`,
        and `"arrow"` needs `pip install "censobr[arrow]"`.
    showProgress : bool
        Defaults to `True` display download progress bar. The progress bar only
        reflects only the downloading time, not the time to load the data to memory.
    cache : bool
        Whether the function should read the data cached locally, which is much
        faster. Defaults to `True`. The first time the user runs the function,
        `censobr` will download the file and store it locally so that the file only
        needs to be download once. If `False`, the function will download the data
        again and overwrite the local file.
    verbose : bool
        Whether the function should print informative messages. Defaults to `True`.

    Returns
    -------
    `duckdb.DuckDBPyRelation | polars.LazyFrame | pyarrow.dataset.Dataset |
    pyarrow.Table | pandas.DataFrame`

    A DuckDB relation, a polars `LazyFrame`, a pyarrow `Dataset` (a `Table` with
    labels) or a pandas `DataFrame`, depending on `output`. With labels, a column is
    text in DuckDB, an `Enum` in polars, a dictionary in pyarrow and a category in
    pandas. A `LazyFrame` is a query that has not run yet, and `.collect()` runs it.
    A relation is also a query that has not run yet. Use its variable name in
    `duckdb.sql()`, or its own methods, such as `.filter()`, `.aggregate()` and
    `.df()`. Printing a relation runs the query and shows its first rows. Code with
    several threads needs a `duckdb.cursor()` in each of them. To use tables of your
    own DuckDB database in the same query, open it with `duckdb.sql("ATTACH ...")`.

    1960 Census
    -----------
    The 1960 microdata version available in censobr is a combination of two versions
    of the Demographic Census sample. The 25% sample data from the 1960 Census was
    never fully processed by IBGE - several states did not have their questionnaires
    digitized. Currently, this dataset only has data from 16 states of the
    Federation (and from a contested border region between Minas Gerais and Espirito
    Santo called Serra dos Aimores). Information is missing for the states of the
    former Northern Region, Maranhão, Piaui, Guanabara, Santa Catarina, and Espírito
    Santo. In 1965, IBGE decided to draw a probabilistic sub-sample of approximately
    1.27% of the population, including all units of the federation. With this data,
    IBGE produced several official reports at the time. The data from censobr is the
    combination of these two datasets.

    We pre-processed the 1.27% sample data to ensured data consistency, given the
    original data was partially corrupted. We also created a sample weight variable
    to correct for unbalanced data and to expand te sample to the total population.
    For the data from the 25% sample, the weights expand to the municipal totals.
    Meanwhile, for the data from the 1.27% sample, the weights expand to the state
    totals. Additionally, we constructed a few variables that allow for the
    approximate incorporation of the complex sample design, enabling the proper
    calculation of standard errors and confidence intervals.

    You can read more about the 1960 Census and find a thorough documentation of how
    this dataset was processed on this link
    https://github.com/antrologos/ConsistenciaCenso1960Br.

    Examples
    --------
    >>> import censobr
    >>> households = censobr.read_households(year=2010, showProgress=False)
    """
    return _impl.read_households(
        year=year,
        columns=columns,
        add_labels=add_labels,
        output=output,
        showProgress=showProgress,
        cache=cache,
        verbose=verbose,
    )


@declare("year")
def read_mortality(
    year: int,
    columns: str | list[str] | None = None,
    add_labels: str | None = None,
    merge_households: bool = False,
    output: str = "duckdb",
    showProgress: bool = True,
    cache: bool = True,
    verbose: bool = True,
) -> duckdb.DuckDBPyRelation | polars.LazyFrame | pyarrow.dataset.Dataset | pyarrow.Table | pandas.DataFrame:
    r"""Download microdata of death records from Brazil's census.

    Download microdata of death records from Brazil's census. Data collected in the
    sample component of the questionnaire.

    Parameters
    ----------
    year : int
        Year of reference in the format `yyyy`. Available years: 2010, 2022.
    columns : str | list[str] | None
        Names of the columns to keep, as a list or as a single text. The rest of the
        columns are not read. Defaults to `None` and read all columns.
    add_labels : str | None
        Whether the function should add labels to the responses of categorical
        variables. When `add_labels="pt"`, the function adds labels in Portuguese.
        Defaults to `None`.
    merge_households : bool
        Indicate whether the function should merge household variables to the output
        data. Defaults to `False`. If `True`, `columns` can also include the names
        of columns of the households data set that should be kept.
    output : str
        Type of the result: `"duckdb"` (default) for a DuckDB relation, `"polars"`
        for a polars `LazyFrame`, `"arrow"` for a pyarrow `Dataset`, or `"pandas"`
        for a pandas `DataFrame`. The first three allow users to work with
        larger-than-memory data. `"pandas"` loads all of the selected columns to
        memory. So does `"arrow"` with labels, which gives a pyarrow `Table`, or
        with household variables. `"polars"` needs `pip install "censobr[polars]"`,
        and `"arrow"` needs `pip install "censobr[arrow]"`.
    showProgress : bool
        Defaults to `True` display download progress bar. The progress bar only
        reflects only the downloading time, not the time to load the data to memory.
    cache : bool
        Whether the function should read the data cached locally, which is much
        faster. Defaults to `True`. The first time the user runs the function,
        `censobr` will download the file and store it locally so that the file only
        needs to be download once. If `False`, the function will download the data
        again and overwrite the local file.
    verbose : bool
        Whether the function should print informative messages. Defaults to `True`.

    Returns
    -------
    `duckdb.DuckDBPyRelation | polars.LazyFrame | pyarrow.dataset.Dataset |
    pyarrow.Table | pandas.DataFrame`

    A DuckDB relation, a polars `LazyFrame`, a pyarrow `Dataset` (a `Table` with
    labels) or a pandas `DataFrame`, depending on `output`. With labels, a column is
    text in DuckDB, an `Enum` in polars, a dictionary in pyarrow and a category in
    pandas. A `LazyFrame` is a query that has not run yet, and `.collect()` runs it.
    A relation is also a query that has not run yet. Use its variable name in
    `duckdb.sql()`, or its own methods, such as `.filter()`, `.aggregate()` and
    `.df()`. Printing a relation runs the query and shows its first rows. Code with
    several threads needs a `duckdb.cursor()` in each of them. To use tables of your
    own DuckDB database in the same query, open it with `duckdb.sql("ATTACH ...")`.

    Examples
    --------
    >>> import censobr
    >>> mortality = censobr.read_mortality(year=2010, showProgress=False)
    """
    return _impl.read_mortality(
        year=year,
        columns=columns,
        add_labels=add_labels,
        merge_households=merge_households,
        output=output,
        showProgress=showProgress,
        cache=cache,
        verbose=verbose,
    )


@declare("year")
def read_population(
    year: int,
    columns: str | list[str] | None = None,
    add_labels: str | None = None,
    output: str = "duckdb",
    showProgress: bool = True,
    cache: bool = True,
    verbose: bool = True,
    merge_households: bool = False,
) -> duckdb.DuckDBPyRelation | polars.LazyFrame | pyarrow.dataset.Dataset | pyarrow.Table | pandas.DataFrame:
    r"""Download microdata of population records from Brazil's census.

    Download microdata of population records from Brazil's census. Data collected in
    the sample component of the questionnaire.

    Parameters
    ----------
    year : int
        Year of reference in the format `yyyy`. Available years: 1960, 1970, 1980,
        1991, 2000, 2010, 2022.
    columns : str | list[str] | None
        Names of the columns to keep, as a list or as a single text. The rest of the
        columns are not read. Defaults to `None` and read all columns.
    add_labels : str | None
        Whether the function should add labels to the responses of categorical
        variables. When `add_labels="pt"`, the function adds labels in Portuguese.
        Defaults to `None`.
    output : str
        Type of the result: `"duckdb"` (default) for a DuckDB relation, `"polars"`
        for a polars `LazyFrame`, `"arrow"` for a pyarrow `Dataset`, or `"pandas"`
        for a pandas `DataFrame`. The first three allow users to work with
        larger-than-memory data. `"pandas"` loads all of the selected columns to
        memory. So does `"arrow"` with labels, which gives a pyarrow `Table`, or
        with household variables. `"polars"` needs `pip install "censobr[polars]"`,
        and `"arrow"` needs `pip install "censobr[arrow]"`.
    showProgress : bool
        Defaults to `True` display download progress bar. The progress bar only
        reflects only the downloading time, not the time to load the data to memory.
    cache : bool
        Whether the function should read the data cached locally, which is much
        faster. Defaults to `True`. The first time the user runs the function,
        `censobr` will download the file and store it locally so that the file only
        needs to be download once. If `False`, the function will download the data
        again and overwrite the local file.
    verbose : bool
        Whether the function should print informative messages. Defaults to `True`.
    merge_households : bool
        Indicate whether the function should merge household variables to the output
        data. Defaults to `False`. When `merge_households=True`, it is mandatory to
        pass the `columns` argument to select which columns should be kept.
        `columns` can also include the names of columns of the households data set.
        See the Notes section.

    Returns
    -------
    `duckdb.DuckDBPyRelation | polars.LazyFrame | pyarrow.dataset.Dataset |
    pyarrow.Table | pandas.DataFrame`

    A DuckDB relation, a polars `LazyFrame`, a pyarrow `Dataset` (a `Table` with
    labels) or a pandas `DataFrame`, depending on `output`. With labels, a column is
    text in DuckDB, an `Enum` in polars, a dictionary in pyarrow and a category in
    pandas. A `LazyFrame` is a query that has not run yet, and `.collect()` runs it.
    A relation is also a query that has not run yet. Use its variable name in
    `duckdb.sql()`, or its own methods, such as `.filter()`, `.aggregate()` and
    `.df()`. Printing a relation runs the query and shows its first rows. Code with
    several threads needs a `duckdb.cursor()` in each of them. To use tables of your
    own DuckDB database in the same query, open it with `duckdb.sql("ATTACH ...")`.

    Notes
    -----
    `merge_households=True` is available for every census year the function serves,
    and requires `columns` to be set. For 1980 and 1991 the population microdata
    already include all variables of the household data set, so
    `merge_households=True` has no effect and a message says so. Merging household
    variables into the full population microdata produces about 300 columns and can
    require more than 20GB of memory; naming the columns you need keeps the
    operation fast and light, typically a few seconds. The merge is part of the
    query, and runs when you ask for the result.

    1960 Census
    -----------
    The 1960 microdata version available in censobr is a combination of two versions
    of the Demographic Census sample. The 25% sample data from the 1960 Census was
    never fully processed by IBGE - several states did not have their questionnaires
    digitized. Currently, this dataset only has data from 16 states of the
    Federation (and from a contested border region between Minas Gerais and Espirito
    Santo called Serra dos Aimores). Information is missing for the states of the
    former Northern Region, Maranhão, Piaui, Guanabara, Santa Catarina, and Espírito
    Santo. In 1965, IBGE decided to draw a probabilistic sub-sample of approximately
    1.27% of the population, including all units of the federation. With this data,
    IBGE produced several official reports at the time. The data from censobr is the
    combination of these two datasets.

    We pre-processed the 1.27% sample data to ensured data consistency, given the
    original data was partially corrupted. We also created a sample weight variable
    to correct for unbalanced data and to expand te sample to the total population.
    For the data from the 25% sample, the weights expand to the municipal totals.
    Meanwhile, for the data from the 1.27% sample, the weights expand to the state
    totals. Additionally, we constructed a few variables that allow for the
    approximate incorporation of the complex sample design, enabling the proper
    calculation of standard errors and confidence intervals.

    You can read more about the 1960 Census and find a thorough documentation of how
    this dataset was processed on this link
    https://github.com/antrologos/ConsistenciaCenso1960Br.

    Examples
    --------
    >>> import censobr, duckdb
    >>> pop = censobr.read_population(
    ...     year=2010,
    ...     columns=["abbrev_state", "V0601", "V0010"],
    ...     add_labels="pt",
    ... )
    >>> duckdb.sql(
    ...     "SELECT abbrev_state, V0601, sum(V0010) AS people FROM pop GROUP BY ALL"
    ... ).df()
    """
    return _impl.read_population(
        year=year,
        columns=columns,
        add_labels=add_labels,
        output=output,
        showProgress=showProgress,
        cache=cache,
        verbose=verbose,
        merge_households=merge_households,
    )


@declare("year", "dataset")
def read_tracts(
    year: int,
    dataset: str,
    output: str = "duckdb",
    showProgress: bool = True,
    cache: bool = True,
    verbose: bool = True,
) -> duckdb.DuckDBPyRelation | polars.LazyFrame | pyarrow.dataset.Dataset | pandas.DataFrame:
    r"""Download census tract-level data from Brazil's censuses.

    Download census tract-level aggregate data from Brazil's censuses.

    Parameters
    ----------
    year : int
        Year of reference in the format `yyyy`. Available years: 2000, 2010, 2022.
    dataset : str
        The dataset to be opened. The following options are available for each
        edition of the census:

        2000 Census

        - `["Basico", "Domicilio", "Responsavel", "Pessoa", "Instrucao",
          "Morador"]`.

        2010 Census

        - `["Basico", "Domicilio", "DomicilioRenda", "Responsavel",
          "ResponsavelRenda", "Pessoa", "PessoaRenda", "Entorno"]`.

        2022 Census

        - `["Basico", "Domicilio", "ResponsavelRenda", "Pessoas", "Indigenas",
          "Quilombolas", "Entorno", "Obitos", "Preliminares"]`.

        The `censobr` package exposes all original IBGE census tracts datasets,
        regrouping them into broader themes and appending geographic identifiers so
        that they align seamlessly with `geobr` shapefiles.

        For a complete description of the datasets, themes, and variables, check

        - `data_dictionary(year=2000, dataset="tracts")`,
        - `data_dictionary(year=2010, dataset="tracts")`,
        - `data_dictionary(year=2022, dataset="tracts")`.
    output : str
        Type of the result: `"duckdb"` (default) for a DuckDB relation, `"polars"`
        for a polars `LazyFrame`, `"arrow"` for a pyarrow `Dataset`, or `"pandas"`
        for a pandas `DataFrame`. The first three allow users to work with
        larger-than-memory data. `"pandas"` loads all of the selected columns to
        memory. So does `"arrow"` with labels, which gives a pyarrow `Table`, or
        with household variables. `"polars"` needs `pip install "censobr[polars]"`,
        and `"arrow"` needs `pip install "censobr[arrow]"`.
    showProgress : bool
        Defaults to `True` display download progress bar. The progress bar only
        reflects only the downloading time, not the time to load the data to memory.
    cache : bool
        Whether the function should read the data cached locally, which is much
        faster. Defaults to `True`. The first time the user runs the function,
        `censobr` will download the file and store it locally so that the file only
        needs to be download once. If `False`, the function will download the data
        again and overwrite the local file.
    verbose : bool
        Whether the function should print informative messages. Defaults to `True`.

    Returns
    -------
    `duckdb.DuckDBPyRelation | polars.LazyFrame | pyarrow.dataset.Dataset |
    pandas.DataFrame`

    A DuckDB relation, a polars `LazyFrame`, a pyarrow `Dataset` (a `Table` with
    labels) or a pandas `DataFrame`, depending on `output`. With labels, a column is
    text in DuckDB, an `Enum` in polars, a dictionary in pyarrow and a category in
    pandas. A `LazyFrame` is a query that has not run yet, and `.collect()` runs it.
    A relation is also a query that has not run yet. Use its variable name in
    `duckdb.sql()`, or its own methods, such as `.filter()`, `.aggregate()` and
    `.df()`. Printing a relation runs the query and shows its first rows. Code with
    several threads needs a `duckdb.cursor()` in each of them. To use tables of your
    own DuckDB database in the same query, open it with `duckdb.sql("ATTACH ...")`.

    Examples
    --------
    >>> import censobr
    >>> # a DuckDB relation
    >>> tracts = censobr.read_tracts(year=2022, dataset="Domicilio", showProgress=False)
    >>> # a polars LazyFrame
    >>> tracts = censobr.read_tracts(
    ...     year=2010, dataset="Basico", output="polars", showProgress=False
    ... )
    >>> # a pyarrow Dataset
    >>> tracts = censobr.read_tracts(
    ...     year=2010, dataset="Basico", output="arrow", showProgress=False
    ... )
    >>> # a pandas DataFrame
    >>> tracts = censobr.read_tracts(
    ...     year=2010, dataset="Basico", output="pandas", showProgress=False
    ... )
    """
    return _impl.read_tracts(
        year=year,
        dataset=dataset,
        output=output,
        showProgress=showProgress,
        cache=cache,
        verbose=verbose,
    )


def set_censobr_cache_dir(
    path: str | Path | None,
    verbose: bool = True,
) -> str:
    r"""Set custom cache directory for censobr files.

    Set custom directory for caching files from the censobr package. The user only
    needs to run this function once. This set directory is persistent across Python
    sessions. The Python and the R package can share one directory, if both use the
    same data release.

    Parameters
    ----------
    path : str | Path | None
        The path to an existing directory. Use `path=None` to go back to the default
        directory.
    verbose : bool
        Whether the function should print informative messages. Defaults to `True`.

    Returns
    -------
    `str`

    The path to the cache directory. Called for its side effect of recording that
    path for future sessions.

    Notes
    -----
    If you import the 2022 controlled-access microdata with `import_microdata22()`,
    do not set the cache directory inside a cloud-synced or shared folder (e.g.
    Dropbox, OneDrive, Google Drive or a network drive): IBGE's terms of use do not
    allow these data to be kept where others can reach them.

    Examples
    --------
    >>> import censobr
    >>> censobr.set_censobr_cache_dir("D:/census")
    >>> # go back to the default directory
    >>> censobr.set_censobr_cache_dir(None)
    """
    return _impl.set_censobr_cache_dir(
        path=path,
        verbose=verbose,
    )
