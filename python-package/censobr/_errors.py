"""Errors and warnings of censobr.

Invalid input raises `ValueError`, or `TypeError` for the wrong type.
"""

from __future__ import annotations


class CensobrDownloadError(ConnectionError):
    """A file could not be downloaded. R shows a message and returns `NULL`."""


class CensobrCorruptedFileError(Exception):
    """A file in the cache cannot be read."""


class Census1960Warning(UserWarning):
    """The 1960 microdata combine two releases of IBGE."""


class PublicMicrodataWarning(UserWarning):
    """The public version of the 2022 microdata is being used."""
