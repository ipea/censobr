"""Download data from Brazil's population censuses.

The Python version of the R package censobr: https://github.com/ipea/censobr
"""

from importlib.metadata import version

from ._api import *  # noqa: F403
from ._api import __all__ as _functions
from ._errors import (
    CensobrCorruptedFileError,
    CensobrDownloadError,
    Census1960Warning,
    PublicMicrodataWarning,
)
from ._options import options

__version__ = version("censobr")
__all__ = [
    *_functions,
    "CensobrCorruptedFileError",
    "CensobrDownloadError",
    "Census1960Warning",
    "PublicMicrodataWarning",
    "options",
    "__version__",
]
