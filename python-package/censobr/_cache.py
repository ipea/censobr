"""The folder where censobr keeps the files it downloads.

The layout is that of the R package, `data_release_{tag}/{file}`, so both can
use the same folder. Python never touches anything outside the folders named
`data_release_v<x.y.z>`, because the user may have chosen a folder with other files.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import platformdirs

from ._checks import check_bool, check_texts
from ._messages import inform, quoted, show, text_of
from ._options import options
from ._registry import registry

CONTROLLED = "controlado"

#: Folder already checked for files of previous releases in this session
_checked: set[Path] = set()


def default_cache_dir() -> Path:
    return Path(platformdirs.user_cache_dir("censobr", appauthor=False))


def config_file() -> Path:
    return Path(platformdirs.user_config_dir("censobr", appauthor=False), "cache_dir")


def cache_dir() -> Path:
    try:
        chosen = config_file().read_text("utf-8").strip()
    except FileNotFoundError:
        chosen = ""
    return Path(chosen) if chosen else default_cache_dir()


def release_dir() -> Path:
    """Folder of the current data release. It may not exist yet."""
    return cache_dir() / f"data_release_{registry()['data_release']}"


def get_censobr_cache_dir() -> str:
    return cache_dir().as_posix()


def set_censobr_cache_dir(path, verbose) -> str:
    check_bool("verbose", verbose)
    if path is None:
        folder = default_cache_dir()
    elif not isinstance(path, (str, os.PathLike)):
        raise TypeError(f"`path` must be a text or a Path, not {type(path).__name__}.")
    elif not os.fspath(path).strip():
        raise ValueError("`path` is empty. Use `None` for the default directory.")
    else:
        # absolute, because the next session may start in another folder
        folder = Path(os.path.abspath(Path(path).expanduser()))

    if verbose:
        inform("info", "cache_dir", cache_dir=folder.as_posix())

    file = config_file()
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(folder.as_posix() + "\n", "utf-8")
    return folder.as_posix()


def _releases(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted(
        d
        for d in folder.iterdir()
        if re.fullmatch(r"data_release_v[0-9]+\.[0-9]+\.[0-9]+", d.name) and d.is_dir()
    )


def _files(folders: list[Path]) -> list[Path]:
    return [f for d in folders for f in sorted(d.rglob("*")) if f.is_file()]


def _delete(files: list[Path]) -> tuple[list[Path], list[Path]]:
    """Delete files. Returns those deleted, and those still in use."""
    deleted, in_use = [], []
    for file in files:
        try:
            file.unlink(missing_ok=True)
            deleted.append(file)
        except OSError:
            in_use.append(file)
    return deleted, in_use


def _delete_empty(folders: list[Path]) -> None:
    for folder in folders:
        inside = sorted((d for d in folder.rglob("*") if d.is_dir()), reverse=True)
        for d in [*inside, folder]:
            try:
                d.rmdir()  # fails if anything is left inside
            except OSError:
                pass


def _version(name: str) -> tuple[int, ...]:
    return tuple(int(n) for n in name.removeprefix("data_release_v").split("."))


def _size(files: list[Path]) -> str:
    total = float(sum(f.stat().st_size for f in files if f.exists()))
    for unit in ("bytes", "KB", "MB"):
        if total < 1000:
            return f"{total:.0f} {unit}" if unit == "bytes" else f"{total:.1f} {unit}"
        total /= 1000
    return f"{total:.1f} GB"


def delete_old_releases(verbose: bool, automatic: bool = False) -> None:
    """Delete the files of older data releases.

    Files of newer releases stay, because the R package may have put them there.
    Controlled-access files stay, because they cannot be downloaded again. When
    `automatic`, files are deleted only from the default folder of Python.
    """
    if options.keep_old_cache:
        return

    folder = cache_dir()
    current = _version(release_dir().name)
    old = [d for d in _releases(folder) if _version(d.name) < current]

    files = _files(old)
    keep = [f for f in files if CONTROLLED in f.name]
    drop = [f for f in files if CONTROLLED not in f.name]
    names = quoted(sorted({f.parent.name for f in drop}), '"')
    facts = {
        "n": len(drop),
        "size": _size(drop),
        "releases": names,
        "previous": "a previous data release"
        if len({f.parent for f in drop}) == 1
        else "previous data releases",
    }

    if automatic and folder != default_cache_dir():
        if verbose and drop:
            inform("info", "old_not_deleted", **facts)
        return

    deleted, in_use = _delete(drop)
    _delete_empty(old)

    if verbose:
        if deleted:
            inform("success", "old_deleted", **{**facts, "n": len(deleted)})
        if keep:
            kept = quoted(f.as_posix() for f in keep)
            inform("info", "controlled_kept", n=len(keep), keep=kept)
        if in_use:
            inform("warning", "old_files_open", n=len(in_use))


def delete_old_releases_once(verbose: bool) -> None:
    """Once per session and cache folder, after a download or import succeeds."""
    folder = cache_dir()
    if folder not in _checked:
        _checked.add(folder)
        delete_old_releases(verbose, automatic=True)


def _warn_open(files: list[Path]) -> None:
    locked = quoted(f.as_posix() for f in files)
    inform("warning", "files_open", n=len(files), locked=locked)


def _tree(folder: Path, indent: str = "") -> list[str]:
    lines = []
    inside = sorted(folder.iterdir())
    for i, item in enumerate(inside):
        last = i == len(inside) - 1
        lines.append(f"{indent}{'└── ' if last else '├── '}{item.name}")
        if item.is_dir():
            lines += _tree(item, indent + ("    " if last else "│   "))
    return lines


def censobr_cache(list_files, print_tree, delete_file, verbose) -> list[str]:
    check_bool("list_files", list_files)
    check_bool("print_tree", print_tree)
    check_bool("verbose", verbose)
    names = check_texts("delete_file", delete_file)
    if names == []:
        raise ValueError("`delete_file` is empty. Use `None` to delete nothing.")
    if print_tree and not list_files:
        raise ValueError(text_of("print_tree"))

    folder = cache_dir()
    files = _files(_releases(folder))
    if not files:
        if verbose:
            inform("info", "cache_empty")
        return []

    if names == ["old"]:
        delete_old_releases(verbose)
    elif names == ["all"]:
        releases = _releases(folder)
        _, in_use = _delete(files)
        _delete_empty(releases)
        if in_use:
            _warn_open(in_use)
        elif verbose:
            inform("success", "all_deleted", cache_dir=folder.as_posix())
    elif names:
        found = [f for f in files if f.name in names]
        deleted, in_use = _delete(found)
        if deleted and verbose:
            inform("success", "removed", removed=quoted(f.name for f in deleted))
        if in_use:
            _warn_open(in_use)
        cached = {f.name for f in files}
        absent = [name for name in dict.fromkeys(names) if name not in cached]
        if absent and verbose:
            inform("warning", "not_cached", not_cached=quoted(absent))

    releases = _releases(folder)
    files = _files(releases)
    if list_files:
        if verbose:
            inform("info", "cache_files" if files else "cache_empty")
        if print_tree:
            show(folder.as_posix())
            for i, release in enumerate(releases):
                last = i == len(releases) - 1
                show(f"{'└── ' if last else '├── '}{release.name}")
                for line in _tree(release, "    " if last else "│   "):
                    show(line)
        else:
            for file in files:
                show(file.as_posix())
    return [file.as_posix() for file in files]
