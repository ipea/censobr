import os
import sys
from pathlib import Path

import pytest

import censobr
from censobr import _cache


def test_default_folder(tmp_path):
    assert censobr.get_censobr_cache_dir() == (tmp_path / "default").as_posix()


def test_real_folders_are_not_those_of_r(monkeypatch):
    monkeypatch.undo()
    cache, config = _cache.default_cache_dir(), _cache.config_file()
    assert "censobr" in cache.parts
    assert "R" not in cache.parts[-3:]
    # deleting the cache must not delete the settings
    assert cache not in config.parents


def test_choose_a_folder(tmp_path, capsys):
    chosen = tmp_path / "São Paulo's data"
    result = censobr.set_censobr_cache_dir(chosen)
    assert result == censobr.get_censobr_cache_dir() == chosen.as_posix()
    assert f"will be cached at '{chosen.as_posix()}'" in capsys.readouterr().err
    assert not chosen.exists()  # as in R

    censobr.set_censobr_cache_dir(None, verbose=False)
    assert censobr.get_censobr_cache_dir() == (tmp_path / "default").as_posix()
    assert capsys.readouterr().err == ""


def test_relative_folder_is_remembered_as_absolute(tmp_path, monkeypatch):
    censobr.set_censobr_cache_dir("data", verbose=False)
    (tmp_path / "other").mkdir()
    monkeypatch.chdir(tmp_path / "other")
    assert Path(censobr.get_censobr_cache_dir()) == tmp_path / "data"


def test_bad_folder():
    with pytest.raises(ValueError, match="empty"):
        censobr.set_censobr_cache_dir("")
    with pytest.raises(TypeError, match="`path` must be"):
        censobr.set_censobr_cache_dir(1)


def test_empty_cache(capsys):
    assert censobr.censobr_cache() == []
    assert "No censobr files are cached" in capsys.readouterr().err
    assert censobr.censobr_cache(delete_file="all", verbose=False) == []
    assert capsys.readouterr().err == ""


def test_list(cached, capsys):
    file = cached("2010_mortality_v1.0.0.parquet")
    assert censobr.censobr_cache() == [file.as_posix()]
    out, err = capsys.readouterr()
    assert out == ""
    assert "Files currently cached:" in err
    assert file.as_posix() in err

    censobr.censobr_cache(print_tree=True)
    assert "    └── 2010_mortality_v1.0.0.parquet" in capsys.readouterr().err

    assert censobr.censobr_cache(list_files=False) == [file.as_posix()]
    assert capsys.readouterr().err == ""
    with pytest.raises(ValueError, match="list_files=True"):
        censobr.censobr_cache(list_files=False, print_tree=True)


def test_delete_by_exact_name(cached, capsys):
    a, b = cached("2010_mortality_v1.0.0.parquet"), cached("2010_emigration_v1.0.0.parquet")
    assert len(censobr.censobr_cache(delete_file="2010")) == 2
    assert "Not cached: '2010'" in capsys.readouterr().err
    left = censobr.censobr_cache(delete_file=[a.name, "other"])
    assert left == [b.as_posix()]
    err = capsys.readouterr().err
    assert f"Removed '{a.name}'." in err
    assert "Not cached: 'other'" in err


def test_all_leaves_other_files_alone(tmp_path, cached, capsys):
    chosen = tmp_path / "census"
    censobr.set_censobr_cache_dir(chosen, verbose=False)
    cached("a.parquet")
    cached("b.parquet", release="v0.6.0")
    # the last one was saved by an old version of the R package
    others = [
        chosen / "thesis.docx",
        chosen / "data_release" / "x.csv",
        chosen / "data_release_v1.0.0_backup" / "x.csv",
        chosen / "2010_tracts_Basico_v0.5.0.parquet",
    ]
    for other in others:
        other.parent.mkdir(exist_ok=True)
        other.write_text("mine")

    # they are not listed, and cannot be deleted by name
    assert len(censobr.censobr_cache()) == 2
    censobr.censobr_cache(delete_file="thesis.docx")
    assert censobr.censobr_cache(delete_file="all") == []
    assert all(other.read_text() == "mine" for other in others)
    assert not (chosen / "data_release_v1.0.0").exists()
    assert not (chosen / "data_release_v0.6.0").exists()
    assert "All censobr files" in capsys.readouterr().err


def test_old_releases(cached, capsys):
    current = cached("a.parquet")
    old = cached("a.parquet", release="v0.6.0")
    controlled = cached("2022_population.controlado_v0.7.0.parquet", release="v0.7.0")
    beside = cached("a.parquet", release="v0.7.0")
    newer = cached("a.parquet", release="v1.10.0")
    unknown = cached("a.parquet", release="test")

    _cache.delete_old_releases_once(verbose=True)
    assert not old.parent.exists()
    assert not beside.exists()
    assert all(f.exists() for f in (current, controlled, newer, unknown))
    err = capsys.readouterr().err
    assert "Deleted 2 files (12.0 KB) cached from previous data releases" in err
    assert "Kept 1 file of controlled-access microdata" in err

    # once per session
    again = cached("a.parquet", release="v0.6.0")
    _cache.delete_old_releases_once(verbose=True)
    assert again.exists()
    # but always when asked
    censobr.censobr_cache(delete_file="old")
    assert not again.exists()


def test_old_releases_in_a_chosen_folder(tmp_path, cached, capsys):
    censobr.set_censobr_cache_dir(tmp_path / "shared", verbose=False)
    old = cached("a.parquet", release="v0.6.0")
    _cache.delete_old_releases_once(verbose=True)
    assert old.exists()
    err = capsys.readouterr().err
    assert '1 file (6.0 KB) from a previous data release: "data_release_v0.6.0"' in err
    censobr.censobr_cache(delete_file="old", verbose=False)
    assert not old.exists()


def test_keep_old_cache(cached):
    old = cached("a.parquet", release="v0.6.0")
    censobr.options.keep_old_cache = True
    _cache.delete_old_releases_once(verbose=True)
    censobr.censobr_cache(delete_file="old")
    assert old.exists()
    with pytest.raises(AttributeError):
        censobr.options.keep_old_cahce = True


@pytest.mark.skipif(sys.platform != "win32", reason="only Windows locks open files")
def test_file_still_open(cached, capsys):
    file = cached("a.parquet")
    with file.open("rb"):
        assert censobr.censobr_cache(delete_file="all") == [file.as_posix()]
    err = capsys.readouterr().err
    assert "1 file could not be removed because it is" in err
    assert f"this Python session: '{file.as_posix()}'. Restart Python" in err


def test_folder_as_r_leaves_it(tmp_path, cached):
    # R writes the path with forward slashes and one line end
    chosen = tmp_path / "shared"
    _cache.config_file().parent.mkdir(parents=True)
    _cache.config_file().write_bytes(chosen.as_posix().encode() + b"\r\n")
    file = cached("2010_mortality_v1.0.0.parquet", folder=chosen)
    assert censobr.censobr_cache(verbose=False) == [file.as_posix()]
    assert os.path.samefile(censobr.get_censobr_cache_dir(), chosen)
