"""Settings for the current session, as `options()` in R."""

from __future__ import annotations


class Options:
    """Settings of censobr. They last until Python is closed.

    keep_old_cache : bool
        Keep the files of previous data releases. Defaults to `False`.
    useragent : str | None
        How downloads identify themselves to the server. Defaults to `None`,
        which sends the name and version of censobr.
    """

    __slots__ = ("keep_old_cache", "useragent")

    def __init__(self) -> None:
        self.keep_old_cache: bool = False
        self.useragent: str | None = None

    def __repr__(self) -> str:
        return (
            f"censobr.options(keep_old_cache={self.keep_old_cache!r}, "
            f"useragent={self.useragent!r})"
        )


options = Options()
