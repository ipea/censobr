"""Import the controlled-access microdata of 2022 from the zip file of IBGE.

These data are confidential. The csv files exist only while their table is
being converted, in a private temporary folder, and DuckDB writes there too.
"""

from __future__ import annotations

import os
import re
import shutil
import tempfile
import time
import uuid
import zipfile
from pathlib import Path, PurePosixPath

import duckdb

from ._cache import CONTROLLED, delete_old_releases_once, release_dir
from ._checks import check_bool
from ._download import UNFINISHED, delete_abandoned, replace
from ._labels import label_sql
from ._messages import inform, text_of
from ._open import quote_name, quote_text
from ._registry import registry

FOLDER_PREFIX = "censobr_microdata_2022_"
TYPES = {"int32": "INTEGER", "int64": "BIGINT", "float64": "DOUBLE", "string": "VARCHAR"}
PREFIXES = {"households": "D", "families": "F", "mortality": "M", "population": "P"}
#: Columns with names come from the codes in these ones
NAMES_FROM = {
    "name_region": "code_region",
    "abbrev_state": "code_state",
    "name_state": "code_state",
}


def _delete_left_behind() -> None:
    """Delete the folders of imports that were killed over a day ago."""
    for folder in Path(tempfile.gettempdir()).glob(f"{FOLDER_PREFIX}*"):
        try:
            if time.time() - folder.stat().st_mtime > 24 * 60 * 60:
                shutil.rmtree(folder, ignore_errors=True)
        except OSError:
            pass


def _csv_files(archive: zipfile.ZipFile) -> dict[str, list[str]]:
    """Names of the csv files of each table inside the zip file."""
    names = []
    for name in archive.namelist():
        path = PurePosixPath(name)
        hidden = path.name.startswith(".") or "__MACOSX" in path.parts
        if not name.endswith("/") and not hidden:
            names.append(name)
    if any(not name.lower().endswith(".csv") for name in names):
        raise ValueError(text_of("not_csv"))

    found = {
        table: [name for name in names if table in PurePosixPath(name).name]
        for table in registry()["import_2022"]["tables"]
    }
    absent = [table for table, files in found.items() if not files]
    if absent:
        raise ValueError(text_of("table_absent", tables=", ".join(absent)))
    return found


def _header(file: Path) -> tuple[str, ...]:
    with file.open(encoding="utf-8-sig") as lines:
        return tuple(name.strip().strip('"') for name in next(lines, "").split(";"))


def _table_sql(files: list[Path], dataset: str) -> str:
    """Read the csv files, with the column types of the layout of IBGE.

    The columns are found by name in the header of each file, not by position.
    """
    facts = registry()["import_2022"]
    types = facts["column_types"][dataset]
    by_header: dict[tuple[str, ...], list[Path]] = {}
    for file in files:
        by_header.setdefault(_header(file), []).append(file)

    parts = []
    for header, same in by_header.items():
        columns = ", ".join(
            f"{quote_text(name)}: '{TYPES[types.get(name, 'string')]}'"
            for name in header
        )
        paths = ", ".join(quote_text(file.as_posix()) for file in same)
        parts.append(
            f"SELECT * FROM read_csv([{paths}], columns = {{{columns}}}, "
            "delim = ';', quote = '\"', header = true, nullstr = '', "
            "auto_detect = false)"
        )
    source = " UNION ALL BY NAME ".join(parts)

    codes = facts["geography"]["columns"]
    prefix = PREFIXES[dataset]
    geography = []
    for name, number in codes.items():
        if name in NAMES_FROM:
            column = quote_name(prefix + codes[NAMES_FROM[name]])
            labels = {int(code): label for code, label in facts["geography"][name].items()}
            sql = label_sql(column, labels, categories=False)
        else:
            sql = quote_name(prefix + number)
        geography.append(f"{sql} AS {quote_name(name)}")
    return f"SELECT {', '.join(geography)}, * FROM ({source})"


def _where(error: str) -> str:
    """Where DuckDB failed. The rest of its message has rows of the csv file,
    which are confidential and could end up in a notebook or an email."""
    column = re.search(r'Error when converting column "(\w+)"', error)
    line = re.search(r"CSV Error on Line: (\d+)", error)
    found = [f"column {column[1]}"] if column else []
    found += [f"line {line[1]}"] if line else []
    return ", ".join(found) or error.split(":")[0]


def _convert(files: list[Path], dataset: str, target: Path, folder: Path) -> None:
    settings = {
        "temp_directory": (folder / "duckdb").as_posix(),
        # with 12 threads, the 210 columns of Pessoas took 4 GB of memory and no
        # less time. With 4, they took 1.4 GB
        "threads": min(4, os.cpu_count() or 1),
    }
    unfinished = target.with_name(f"{target.name}.{uuid.uuid4().hex[:12]}{UNFINISHED}")
    try:
        with duckdb.connect(":memory:", config=settings) as connection:
            connection.execute(
                f"COPY ({_table_sql(files, dataset)}) "
                f"TO {quote_text(unfinished.as_posix())} "
                "(FORMAT parquet, COMPRESSION zstd)"
            )
        replace(unfinished, target)
    except duckdb.Error as error:
        raise ValueError(
            text_of("csv_error", dataset=dataset, where=_where(str(error)))
        ) from None
    finally:
        unfinished.unlink(missing_ok=True)


def import_microdata22(zip_path, verbose) -> None:
    if not isinstance(zip_path, (str, os.PathLike)):
        raise TypeError(
            f"`zip_path` must be a text or a Path, not {type(zip_path).__name__}."
        )
    check_bool("verbose", verbose)
    zip_path = Path(zip_path).expanduser()
    if not zip_path.is_file():
        raise FileNotFoundError(text_of("no_zip", zip_path=zip_path.as_posix()))
    if not zipfile.is_zipfile(zip_path):
        raise ValueError(text_of("not_zip", zip_path=zip_path.as_posix()))

    _delete_left_behind()
    # only this user can open a folder made by mkdtemp()
    folder = Path(tempfile.mkdtemp(prefix=FOLDER_PREFIX))
    try:
        with zipfile.ZipFile(zip_path) as archive:
            if verbose:
                inform("info", "unzipping")
            found = _csv_files(archive)

            destination = release_dir()
            destination.mkdir(parents=True, exist_ok=True)
            delete_abandoned(destination)

            for table, names in found.items():
                if verbose:
                    inform("info", "saving_table", table=table)
                dataset = registry()["import_2022"]["tables"][table]
                files = []
                for i, name in enumerate(names):
                    # a name of our own, so that nothing is written elsewhere
                    file = folder / f"{table}_{i}.csv"
                    with archive.open(name) as source, file.open("wb") as copy:
                        shutil.copyfileobj(source, copy, 1024 * 1024)
                    files.append(file)
                release = registry()["data_release"]
                target = destination / f"2022_{dataset}.{CONTROLLED}_{release}.parquet"
                _convert(files, dataset, target, folder)
                for file in files:
                    file.unlink()
    finally:
        shutil.rmtree(folder, ignore_errors=True)

    if verbose:
        inform("info", "import_finished", cache_dir=destination.as_posix())
    # only after the new files have been saved, as in download_file()
    delete_old_releases_once(verbose)
