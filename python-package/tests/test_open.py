import threading
from pathlib import Path

import duckdb
import pytest

import censobr
from censobr import _open
from censobr._open import open_parquet, reading

PUBLIC = "2010_mortality_v1.0.0.parquet"
CONTROLLED = "2022_population.controlado_v1.0.0.parquet"


def temp_folder():
    return duckdb.sql("SELECT current_setting('temp_directory')").fetchall()[0][0]


def test_result_is_used_by_name(parquet, new_duckdb):
    pop = open_parquet(parquet(PUBLIC))  # noqa: F841
    assert duckdb.sql("SELECT sum(a) FROM pop").fetchall() == [(3,)]


def test_folder_with_an_apostrophe(tmp_path, parquet, new_duckdb):
    censobr.set_censobr_cache_dir(tmp_path / "it's São Paulo", verbose=False)
    assert open_parquet(parquet(PUBLIC)).fetchall() == [(0,), (1,), (2,)]


def damaged(kind, good):
    if kind == "text":
        return b"x" * 6000
    if kind == "cut":
        return good[: len(good) // 2]
    if kind == "footer":  # the last 8 bytes are right, and the rest is not
        return b"PAR1" + b"\x07" * (len(good) - 12) + good[-8:]
    return b""


@pytest.mark.parametrize("kind", ["text", "cut", "footer", "empty"])
def test_corrupted_file(parquet, new_duckdb, kind):
    file = parquet(PUBLIC)
    file.write_bytes(damaged(kind, file.read_bytes()))
    with pytest.raises(censobr.CensobrCorruptedFileError, match="has been removed"):
        open_parquet(file)
    assert not file.exists()

    file = parquet(CONTROLLED)
    file.write_bytes(damaged(kind, file.read_bytes()))
    with pytest.raises(censobr.CensobrCorruptedFileError, match="import it again"):
        open_parquet(file)
    assert file.exists()


def test_problem_of_the_connection_never_deletes_a_good_file(parquet, new_duckdb):
    file = parquet(PUBLIC)

    duckdb.execute("BEGIN")
    with pytest.raises(duckdb.Error):
        duckdb.execute("SELECT nothing")
    with pytest.raises(duckdb.Error, match="aborted"), reading([file]):
        open_parquet(file).fetchall()
    duckdb.execute("ROLLBACK")
    assert file.exists()

    duckdb.execute("SET enable_external_access = false")
    with pytest.raises(duckdb.Error):
        open_parquet(file)
    assert file.exists()


def test_closed_connection(parquet, new_duckdb):
    file = parquet(PUBLIC)
    duckdb.default_connection().close()
    assert len(open_parquet(file).fetchall()) == 3


def test_file_that_is_not_there(tmp_path, new_duckdb):
    with pytest.raises(FileNotFoundError):
        open_parquet(tmp_path / "gone.parquet")


def test_unread_result(parquet, new_duckdb):
    file = parquet(PUBLIC)
    duckdb.execute("SELECT * FROM range(1000000)")
    assert duckdb.fetchone() == (0,)
    pop = open_parquet(file)
    with pytest.raises(RuntimeError, match="read its remaining rows"), reading([file]):
        pop.fetchall()
    assert file.exists()
    # the result of the user is still there
    assert duckdb.fetchone() == (1,)
    duckdb.fetchall()
    assert len(pop.fetchall()) == 3


def test_threads_with_a_cursor_each(parquet, new_duckdb):
    pop = open_parquet(parquet(PUBLIC))
    globals()["pop_in_threads"] = pop
    results = []

    def count():
        with duckdb.cursor() as cursor:
            rows = cursor.sql("SELECT count(*) FROM pop_in_threads").fetchall()
            results.append(rows[0][0])

    threads = [threading.Thread(target=count) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert results == [3] * 8


def test_temporary_folder(parquet, new_duckdb):
    file = parquet(PUBLIC)
    assert temp_folder() == _open.DUCKDB_DEFAULT
    open_parquet(file)
    private = temp_folder()
    assert Path(private).name.startswith("censobr_duckdb_")

    # closing the connection brings the default back
    duckdb.default_connection().close()
    assert temp_folder() == _open.DUCKDB_DEFAULT
    open_parquet(file)
    assert temp_folder() == private


def test_temporary_folder_of_the_user(tmp_path, parquet, new_duckdb):
    duckdb.execute(f"SET temp_directory = '{(tmp_path / 'mine').as_posix()}'")
    open_parquet(parquet(CONTROLLED))
    assert temp_folder().endswith("mine")


def test_controlled_data_never_use_the_current_folder(parquet, new_duckdb):
    duckdb.execute("SET lock_configuration = true")
    assert len(open_parquet(parquet(PUBLIC)).fetchall()) == 3
    with pytest.raises(RuntimeError, match="restart Python"):
        open_parquet(parquet(CONTROLLED))
