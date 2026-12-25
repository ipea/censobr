"""Let the user leave out an argument and get the error of censobr."""

from __future__ import annotations

import functools
import inspect


def declare(*names: str):
    """Pass `None` for the arguments in `names` that the user left out.

    `read_tracts(2010)` then says "Please declare the `dataset`" and lists the
    options, as in R, and not that a positional argument is missing. The
    signature still shows these arguments as required.
    """

    def decorator(function):
        signature = inspect.signature(function)

        @functools.wraps(function)
        def wrapper(*args, **kwargs):
            given = signature.bind_partial(*args, **kwargs).arguments
            missing = {name: None for name in names if name not in given}
            return function(*args, **kwargs, **missing)

        return wrapper

    return decorator
