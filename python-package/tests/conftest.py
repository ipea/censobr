import duckdb
import pytest

import censobr
from censobr import _cache, _open, _registry


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """No test touches the user's cache, settings or current directory."""
    monkeypatch.setattr(_cache, "default_cache_dir", lambda: tmp_path / "default")
    monkeypatch.setattr(
        _cache, "config_file", lambda: tmp_path / "config" / "cache_dir"
    )
    monkeypatch.setattr(_cache, "_checked", set())
    monkeypatch.setattr(censobr.options, "keep_old_cache", False)
    monkeypatch.setattr(censobr.options, "useragent", None)
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def new_duckdb():
    """A default connection that no other test has used."""
    duckdb.default_connection().close()
    yield
    duckdb.default_connection().close()


@pytest.fixture
def cached(tmp_path):
    """Write a file into the cache, by default in the current data release."""

    def write(name, release=None, folder=None, content=b"x" * 6000):
        release = release or _registry.registry()["data_release"]
        file = (folder or _cache.cache_dir()) / f"data_release_{release}" / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(content)
        return file

    return write


@pytest.fixture
def parquet(cached):
    """Write a small Parquet file into the cache."""

    def write(name, sql="SELECT i AS a FROM range(3) t(i)"):
        file = cached(name)
        with duckdb.connect() as con:
            con.execute(f"COPY ({sql}) TO {_open.quote_text(file)} (FORMAT parquet)")
        return file

    return write
