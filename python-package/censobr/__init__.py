"""Download data from Brazil's population censuses.

The Python version of the R package censobr: https://github.com/ipea/censobr
"""

from importlib.metadata import version

from ._api import *  # noqa: F403
from ._api import __all__ as _functions

__version__ = version("censobr")
__all__ = [*_functions, "__version__"]
