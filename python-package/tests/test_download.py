import http.server
import multiprocessing
import os
import sys
import threading
import time

import pytest

import censobr
from censobr import _cache, _download
from censobr._download import download_file

BODY = bytes(range(256)) * 400  # 102,400 bytes


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.seen.append(self.headers.get("User-Agent"))
        name = self.path.rsplit("/", 1)[1]
        n = len(self.server.seen)
        if name == "missing.parquet":
            return self.send_error(404)
        if name == "busy.parquet" or (name == "retry.parquet" and n < 3):
            self.send_response(503)
            self.send_header("Retry-After", "0")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        body = b"tiny" if name == "tiny.parquet" else BODY
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if name == "cut.parquet":
            self.wfile.write(body[:9000])
            self.close_connection = True
        else:
            if name == "slow.parquet":
                time.sleep(1)
            self.wfile.write(body)


@pytest.fixture
def server():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.seen = []
    server.url = f"http://127.0.0.1:{server.server_port}/"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def get(server, name="ok.parquet", showProgress=False, cache=True, verbose=True):
    return download_file(server.url + name, showProgress, cache, verbose)


def test_download_then_cache(server, capsys):
    file = get(server)
    assert file.read_bytes() == BODY
    assert file.parent == _cache.release_dir()
    assert "Downloading data and storing it locally" in capsys.readouterr().err

    file.write_bytes(b"local copy")
    assert get(server).read_bytes() == b"local copy"
    assert "Reading data cached locally." in capsys.readouterr().err
    assert len(server.seen) == 1

    assert get(server, cache=False).read_bytes() == BODY
    assert "Overwriting data cached locally." in capsys.readouterr().err
    assert [f.name for f in file.parent.iterdir()] == ["ok.parquet"]


def test_messages_and_progress(server, capsys):
    get(server, cache=False)
    assert "Setting 'cache=True' is strongly recommended" in capsys.readouterr().err
    get(server, "other.parquet", verbose=False)
    assert capsys.readouterr().err == ""
    get(server, "third.parquet", verbose=False, showProgress=True)
    out, err = capsys.readouterr()
    assert "third.parquet" in err
    assert out == ""
    with pytest.raises(TypeError, match="`cache`"):
        get(server, cache=None)


def test_user_agent(server):
    get(server)
    assert server.seen[-1].startswith("censobr-python/")
    censobr.options.useragent = "mine"
    get(server, cache=False)
    assert server.seen[-1] == "mine"
    censobr.options.useragent = ""
    with pytest.raises(ValueError, match="useragent"):
        get(server, cache=False)


@pytest.mark.parametrize(
    "name, requests, text",
    [
        ("missing.parquet", 1, "not available at the source"),
        ("busy.parquet", 3, "not available at the source"),
        ("cut.parquet", 1, "Download failed"),
        ("tiny.parquet", 1, "incomplete"),
    ],
)
def test_failed_download(server, name, requests, text):
    with pytest.raises(censobr.CensobrDownloadError, match=text):
        get(server, name)
    assert len(server.seen) == requests
    assert list(_cache.release_dir().iterdir()) == []


def test_failed_download_keeps_the_old_copy(server, cached):
    old = cached("missing.parquet")
    with pytest.raises(censobr.CensobrDownloadError):
        get(server, "missing.parquet", cache=False)
    assert old.exists()


def test_old_releases_are_deleted_after_the_download(server, cached):
    old = cached("a.parquet", release="v0.6.0")
    for name in ("missing.parquet", "cut.parquet", "tiny.parquet"):
        with pytest.raises(censobr.CensobrDownloadError):
            get(server, name)
        assert old.exists()

    # reading a file of the cache does not delete them either
    cached("here.parquet")
    get(server, "here.parquet")
    assert old.exists()

    # the next download of the same session works, and deletes them
    assert get(server).exists()
    assert not old.exists()


def test_retry(server):
    assert get(server, "retry.parquet").read_bytes() == BODY
    assert len(server.seen) == 3


def test_no_connection(server):
    server.shutdown()
    server.server_close()
    with pytest.raises(censobr.CensobrDownloadError, match="internet connection"):
        get(server)


def test_stopped_by_the_user(server, monkeypatch):
    def stop(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(_download, "is_incomplete", stop)
    with pytest.raises(KeyboardInterrupt):
        get(server)
    assert list(_cache.release_dir().iterdir()) == []


def test_killed_downloads_are_cleaned_up_later(server, cached):
    old, recent = cached("a.parquet.111.part"), cached("a.parquet.222.part")
    os.utime(old, (0, 0))
    get(server)
    assert not old.exists()
    assert recent.exists()  # may belong to a download that is running


def test_is_incomplete():
    assert _download.is_incomplete(4999, None, None)
    assert _download.is_incomplete(6000, "6001", None)
    assert not _download.is_incomplete(6000, "6000", None)
    assert not _download.is_incomplete(6000, "3000", "gzip")
    assert not _download.is_incomplete(6000, None, None)


def _in_another_process(url, folder, barrier):
    from pathlib import Path

    _cache.default_cache_dir = lambda: Path(folder)
    _cache.config_file = lambda: Path(folder, "no config")
    barrier.wait()
    file = download_file(url + "slow.parquet", False, True, False)
    sys.exit(0 if file.read_bytes() == BODY else 1)


def test_two_processes_download_the_same_file(server, tmp_path):
    context = multiprocessing.get_context("spawn")
    barrier = context.Barrier(2)
    folder = tmp_path / "default"
    args = (server.url, str(folder), barrier)
    both = [context.Process(target=_in_another_process, args=args) for _ in range(2)]
    for process in both:
        process.start()
    for process in both:
        process.join(60)
    assert [process.exitcode for process in both] == [0, 0]
    assert [f.name for f in folder.rglob("*") if f.is_file()] == ["slow.parquet"]


@pytest.mark.skipif(sys.platform != "win32", reason="only Windows locks open files")
def test_replace_a_file_that_is_open(server):
    file = get(server)
    with file.open("rb"):
        with pytest.raises(PermissionError, match="another program is using the old one"):
            get(server, cache=False)
    assert file.read_bytes() == BODY
    assert [f.name for f in file.parent.iterdir()] == ["ok.parquet"]
