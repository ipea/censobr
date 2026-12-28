import os
import tempfile
import warnings
import zipfile
from pathlib import Path

import duckdb
import pytest

import censobr
from censobr import _cache, _import22
from censobr._registry import registry

DATASETS = {"population": 210, "households": 64, "families": 31, "mortality": 25}


def make_zip(path, change=None, tables=None, extra=()):
    """A zip file like the one of IBGE, with two states and three rows each."""
    facts = registry()["import_2022"]
    with zipfile.ZipFile(path, "w") as archive:
        for table, dataset in facts["tables"].items():
            if tables is not None and table not in tables:
                continue
            for state in (22, 35):
                types = facts["column_types"][dataset]
                rows = [list(types)]
                for i in range(3):
                    row = {
                        name: {"float64": "1.5", "string": f"F00{i}"}.get(kind, str(i))
                        for name, kind in types.items()
                    }
                    prefix = _import22.PREFIXES[dataset]
                    row[f"{prefix}0010"] = "2" if state == 22 else "3"
                    row[f"{prefix}0020"] = str(state)
                    row[f"{prefix}0070"] = ""
                    row[f"{prefix}0090"] = f"{state}00001001"  # above 2^31
                    if change:
                        change(table, state, i, row)
                    rows.append(list(row.values()))
                    rows[0] = list(row)
                text = "\r\n".join(";".join(row) for row in rows) + "\r\n"
                archive.writestr(f"{state}/{table}_{state}_controlado.csv", text)
        for name in extra:
            archive.writestr(name, "x")
    return path


@pytest.fixture
def own_temp(tmp_path, monkeypatch, new_duckdb):
    """A temporary folder of the test, to see what is left in it."""
    folder = tmp_path / "temp"
    folder.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(folder))
    return folder


def left(folder):
    return [p for p in folder.rglob("*") if p.is_file() or "microdata" in p.name]


def test_import(tmp_path, own_temp, capsys):
    path = make_zip(tmp_path / "ibge.zip", extra=["__MACOSX/._x", ".DS_Store"])
    assert censobr.import_microdata22(path) is None
    err = capsys.readouterr().err
    assert "Unzipping files" in err
    assert "Saving Pessoas microdata." in err
    assert _cache.release_dir().as_posix() in err
    assert left(own_temp) == []
    assert len(list(_cache.release_dir().iterdir())) == 4

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        for dataset, n in DATASETS.items():
            read = getattr(censobr, f"read_{dataset}")
            data = read(2022, verbose=False)
            assert len(data) == 6
            assert len(data.columns) == n + 12
        families = censobr.read_families(2022, verbose=False)
    row = families.filter("code_state = 22").limit(1).df().iloc[0]
    assert row["name_state"] == "Piauí"
    assert row["abbrev_state"] == "PI"
    assert row["name_region"] == "Nordeste"
    assert row["code_weighting"] == 2200001001
    assert row["F0101"].startswith("F00")
    assert families.columns[:3] == ["code_region", "name_region", "code_state"]


def test_columns_are_found_by_name(tmp_path, own_temp):
    # one state has its columns in another order
    def change(table, state, i, row):
        if state == 35:
            for name in ("P0150", "P0160"):
                if name in row:
                    row[name] = row.pop(name)

    def other(table, state, i, row):
        if "P0150" in row:
            row["P0150"], row["P0160"] = "1", "7"
        change(table, state, i, row)

    censobr.import_microdata22(make_zip(tmp_path / "a.zip", other), verbose=False)
    pop = censobr.read_population(2022, columns=["P0150", "P0160"], verbose=False)
    assert set(pop.fetchall()) == {(1, 7)}


@pytest.mark.parametrize(
    "arguments, text",
    [
        ({"extra": ["11/Pessoas.txt"]}, "saved in `.csv` format"),
        ({"tables": ["Pessoas", "Familia"]}, "these tables: Domicilios, Mortalidade"),
    ],
)
def test_wrong_zip(tmp_path, own_temp, arguments, text):
    with pytest.raises(ValueError, match=text):
        censobr.import_microdata22(make_zip(tmp_path / "a.zip", **arguments))
    assert not _cache.release_dir().exists()
    assert left(own_temp) == []


def test_not_a_zip(tmp_path):
    with pytest.raises(FileNotFoundError, match="no file at"):
        censobr.import_microdata22(tmp_path / "a.zip")
    (tmp_path / "a.zip").write_bytes(b"x" * 100)
    with pytest.raises(ValueError, match="not a zip file"):
        censobr.import_microdata22(str(tmp_path / "a.zip"))
    with pytest.raises(TypeError, match="`zip_path`"):
        censobr.import_microdata22(1)


def test_error_does_not_show_the_data(tmp_path, own_temp):
    def change(table, state, i, row):
        if table == "Pessoas" and i == 1:
            row["P0150"] = "abc"
            row["P0160"] = "987654"

    with pytest.raises(ValueError, match="population data could not") as error:
        censobr.import_microdata22(make_zip(tmp_path / "a.zip", change), verbose=False)
    assert "(column P0150, line 3)" in str(error.value)
    assert "987654" not in str(error.value)
    assert "abc" not in str(error.value)
    assert error.value.__cause__ is None
    assert left(own_temp) == []
    names = [file.name for file in _cache.release_dir().iterdir()]
    assert not any("population" in name or name.endswith(".part") for name in names)


def test_stopped_by_the_user(tmp_path, own_temp, monkeypatch):
    def stop(*args):
        raise KeyboardInterrupt

    monkeypatch.setattr(_import22, "_table_sql", stop)
    with pytest.raises(KeyboardInterrupt):
        censobr.import_microdata22(make_zip(tmp_path / "a.zip"), verbose=False)
    assert left(own_temp) == []
    assert list(_cache.release_dir().iterdir()) == []


def test_old_releases_are_deleted_after_the_import(
    tmp_path, own_temp, monkeypatch, cached
):
    def stop(*args):
        raise KeyboardInterrupt

    old = cached("a.parquet", release="v0.6.0")
    path = make_zip(tmp_path / "a.zip")
    with monkeypatch.context() as patch:
        patch.setattr(_import22, "_table_sql", stop)
        with pytest.raises(KeyboardInterrupt):
            censobr.import_microdata22(path, verbose=False)
    assert old.exists()
    censobr.import_microdata22(path, verbose=False)
    assert not old.exists()


def test_folders_left_behind(tmp_path, own_temp):
    old = own_temp / f"{_import22.FOLDER_PREFIX}old"
    recent = own_temp / f"{_import22.FOLDER_PREFIX}recent"
    for folder in (old, recent):
        folder.mkdir()
        (folder / "a.csv").write_text("x")
    os.utime(old, (0, 0))
    censobr.import_microdata22(make_zip(tmp_path / "a.zip"), verbose=False)
    assert not old.exists()
    assert recent.exists()


def test_import_again(tmp_path, own_temp):
    path = make_zip(tmp_path / "a.zip")
    censobr.import_microdata22(path, verbose=False)
    before = censobr.read_mortality(2022, verbose=False)
    assert len(before) == 6
    # with a result still open
    censobr.import_microdata22(path, verbose=False)
    assert len(censobr.read_mortality(2022, verbose=False)) == 6
    assert duckdb.sql("SELECT count(*) FROM before").fetchall() == [(6,)]
    assert Path(censobr.get_censobr_cache_dir()).is_dir()
