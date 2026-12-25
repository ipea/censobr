"""The code behind the public functions in `_api.py`.

A function without code here must be listed in `PARITY.md`, with the reason. The
tests check it.
"""

from __future__ import annotations

from ._cache import (  # noqa: F401
    censobr_cache,
    get_censobr_cache_dir,
    set_censobr_cache_dir,
)
from ._documentation import (  # noqa: F401
    data_dictionary,
    interview_manual,
    questionnaire,
)
from ._import22 import import_microdata22  # noqa: F401
from ._read import (  # noqa: F401
    read_emigration,
    read_families,
    read_households,
    read_mortality,
    read_population,
    read_tracts,
)


def __getattr__(name: str):
    # imported here, because `_api` imports this module
    from . import _api

    if name not in _api.__all__:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    def not_available(**kwargs):
        raise NotImplementedError(
            f"`{name}()` is not available in the Python version of censobr yet."
        )

    return not_available
