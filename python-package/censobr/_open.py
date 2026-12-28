"""Open Parquet files with DuckDB's default connection."""

from __future__ import annotations

import atexit
import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import duckdb

from ._cache import CONTROLLED
from ._errors import CensobrCorruptedFileError
from ._messages import text_of

#: Where DuckDB writes when memory runs short, unless the user chooses a folder:
#: a folder in the current directory, which may be a Dropbox or a git folder
DUCKDB_DEFAULT = ".tmp"

_private: str | None = None


def quote_text(value) -> str:
    """A text inside SQL. A folder name can have an apostrophe."""
    return "'" + str(value).replace("'", "''") + "'"


def quote_name(name: str) -> str:
    """A column name inside SQL."""
    return '"' + name.replace('"', '""') + '"'


def _private_folder() -> str:
    global _private
    if _private is None or not Path(_private).is_dir():
        _private = tempfile.mkdtemp(prefix="censobr_duckdb_")
        atexit.register(shutil.rmtree, _private, ignore_errors=True)
    return _private


def use_private_temp_folder(controlled: bool) -> None:
    """Keep DuckDB's temporary files out of the current directory.

    Checked every time a file is opened: closing the default connection brings
    `.tmp` back. A folder that the user chose is respected.
    """
    # a cursor, because a query on the default connection itself would throw
    # away a result that the user has not read yet
    with duckdb.cursor() as cursor:
        folder = cursor.sql("SELECT current_setting('temp_directory')").fetchall()[0][0]
        if folder != DUCKDB_DEFAULT:
            return
        try:
            cursor.execute(
                f"SET GLOBAL temp_directory = {quote_text(_private_folder())}"
            )
        except duckdb.Error:
            # `.tmp` is already in use, or the user locked the settings
            if controlled:
                raise RuntimeError(text_of("temp_folder", folder=folder)) from None


def _is_readable(file: Path) -> bool:
    """Can another DuckDB connection read the file?"""
    with duckdb.connect(":memory:") as connection:
        try:
            connection.sql(
                f"SELECT * FROM read_parquet({quote_text(file.as_posix())}) LIMIT 1"
            ).fetchall()
            return True
        except duckdb.Error:
            return False


def check_file(file: Path) -> None:
    """Raise an error if the contents of a cached file are corrupted.

    A downloaded file is deleted, so that the next call downloads it again. A
    controlled-access file is kept.
    """
    # an error here (no permission, a disk that is not there) is not corruption
    with file.open("rb") as handle:
        handle.read(1)
    if _is_readable(file):
        return
    if CONTROLLED in file.name:
        raise CensobrCorruptedFileError(
            text_of("corrupted_controlled", filename=file.as_posix())
        )
    file.unlink(missing_ok=True)
    raise CensobrCorruptedFileError(text_of("corrupted"))


@contextmanager
def reading(files: list[Path]) -> Iterator[None]:
    """Explain the errors of DuckDB when censobr opens or reads cached files.

    DuckDB opens a file even if the connection is busy, and only complains when
    rows are read. So anything in censobr that reads rows goes in here too.
    """
    try:
        yield
    except duckdb.Error as error:
        # A problem with the connection of the user must never delete a good
        # file, so the file is judged by another connection
        for file in files:
            check_file(file)
        if type(error).__name__ == "ResourceInUseException":
            raise RuntimeError(text_of("connection_busy")) from error
        raise


def open_sql(sql: str, files: list[Path]) -> duckdb.DuckDBPyRelation:
    """A query over cached files, not run yet, on the default connection."""
    use_private_temp_folder(any(CONTROLLED in file.name for file in files))
    with reading(files):
        return duckdb.sql(sql)


def open_parquet(file: Path) -> duckdb.DuckDBPyRelation:
    return open_sql(
        f"SELECT * FROM read_parquet({quote_text(file.as_posix())})", [file]
    )
