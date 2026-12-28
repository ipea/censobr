"""Download files into the cache."""

from __future__ import annotations

import os
import time
import uuid
from importlib.metadata import version
from pathlib import Path

import requests
from tqdm import tqdm

from ._cache import delete_old_releases_once, release_dir
from ._checks import check_bool, check_text
from ._errors import CensobrDownloadError
from ._messages import inform, text_of
from ._options import options

MIN_SIZE = 5000  # bytes. Anything smaller is not a real data set
ATTEMPTS = 3
RETRY_STATUS = (429, 503)
MAX_WAIT = 60  # seconds
TIMEOUT = (30, 60)  # seconds to connect, and without receiving anything
UNFINISHED = ".part"


def user_agent() -> str:
    if options.useragent is None:
        return f"censobr-python/{version('censobr')} (+https://github.com/ipea/censobr)"
    check_text("censobr.options.useragent", options.useragent)
    if not options.useragent:
        raise ValueError("`censobr.options.useragent` is empty.")
    return options.useragent


def _wait_time(response: requests.Response, attempt: int) -> float:
    try:
        asked = float(response.headers.get("Retry-After", ""))
    except ValueError:
        asked = 2.0**attempt
    return min(max(asked, 0.0), MAX_WAIT)


def _request(url: str) -> requests.Response:
    """Ask for the file, again if the server is busy."""
    # "identity" asks for the file as it is, so that its size can be compared
    headers = {"User-Agent": user_agent(), "Accept-Encoding": "identity"}
    for attempt in range(1, ATTEMPTS + 1):
        response = requests.get(url, headers=headers, stream=True, timeout=TIMEOUT)
        if response.status_code not in RETRY_STATUS or attempt == ATTEMPTS:
            return response
        response.close()
        time.sleep(_wait_time(response, attempt))
    raise AssertionError("unreachable")


def is_incomplete(actual: int, expected: str | None, encoding: str | None) -> bool:
    if actual < MIN_SIZE:
        return True
    # a compressed answer has another size than the file
    if encoding in (None, "identity") and expected is not None and expected.isdigit():
        return actual != int(expected)
    return False


def _save(url: str, unfinished: Path, name: str, show_progress: bool) -> None:
    try:
        with _request(url) as response:
            if not response.ok:
                raise CensobrDownloadError(text_of("not_available"))
            expected = response.headers.get("Content-Length")
            total = int(expected) if expected and expected.isdigit() else None
            with (
                unfinished.open("wb") as file,
                tqdm(
                    total=total, desc=name, unit="B", unit_scale=True,
                    disable=not show_progress,
                ) as bar,
            ):  # fmt: skip
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    file.write(chunk)
                    bar.update(len(chunk))
            encoding = response.headers.get("Content-Encoding")
    except requests.RequestException as error:
        raise CensobrDownloadError(text_of("download_failed")) from error
    if is_incomplete(unfinished.stat().st_size, expected, encoding):
        raise CensobrDownloadError(text_of("incomplete"))


def replace(unfinished: Path, file: Path, keep_existing: bool = False) -> None:
    """Give a complete file its final name."""
    try:
        if keep_existing:
            # The file was not there when the download began. If it is now,
            # another process has downloaded it and may be reading it already.
            # On Windows, `rename` never replaces a file. Elsewhere it does, and
            # whoever is reading the old one is not disturbed
            os.rename(unfinished, file)
        else:
            os.replace(unfinished, file)
    except FileExistsError:
        pass  # use the file of the other process
    except PermissionError:
        # Windows does not replace a file that is open
        raise PermissionError(
            text_of("file_in_use", filename=file.as_posix())
        ) from None


def delete_abandoned(folder: Path) -> None:
    """Delete what is left of downloads that were killed over a day ago."""
    for file in folder.glob(f"*{UNFINISHED}"):
        try:
            if time.time() - file.stat().st_mtime > 24 * 60 * 60:
                file.unlink()
        except OSError:
            pass


def download_file(url: str, showProgress: bool, cache: bool, verbose: bool) -> Path:
    """Path of the file in the cache, downloaded first if needed.

    A download has a temporary name until it is complete, so a file with its
    final name is always complete, also when two processes download it at the
    same time.
    """
    check_bool("showProgress", showProgress)
    check_bool("cache", cache)

    folder = release_dir()
    file = folder / url.rsplit("/", 1)[1]
    exists = file.is_file()

    if verbose:
        key = {
            (True, True): "read_cached",
            (True, False): "overwrite",
            (False, True): "download_store",
            (False, False): "download_no_cache",
        }[exists, bool(cache)]
        inform("info", key, dir_name=folder.as_posix())

    if exists and cache:
        return file

    folder.mkdir(parents=True, exist_ok=True)
    delete_abandoned(folder)
    unfinished = folder / f"{file.name}.{uuid.uuid4().hex[:12]}{UNFINISHED}"
    try:
        _save(url, unfinished, file.name, showProgress)
        replace(unfinished, file, keep_existing=cache)
    finally:
        # also after Ctrl+C
        unfinished.unlink(missing_ok=True)

    # only now: if the download had failed, the old files would be all there is
    delete_old_releases_once(verbose)
    return file
