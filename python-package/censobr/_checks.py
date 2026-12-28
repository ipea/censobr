"""Checks of the arguments."""

from __future__ import annotations

from numbers import Real

from ._messages import text_of
from ._registry import registry


def _wrong_type(name: str, expected: str, value) -> TypeError:
    return TypeError(f"`{name}` must be {expected}, not {type(value).__name__}.")


def check_bool(name: str, value) -> None:
    # `bool_` is the type of numpy
    if type(value).__name__ not in ("bool", "bool_"):
        raise _wrong_type(name, "True or False", value)


def check_year(year) -> int | float:
    """The year as a number. The years available are checked later."""
    if year is None:
        raise ValueError(text_of("year_not_declared"))
    if not isinstance(year, Real) or type(year).__name__ in ("bool", "bool_"):
        raise _wrong_type("year", "a number", year)
    return int(year) if year == year // 1 else year


def check_available(year, key: str, message: str = "missing_years") -> None:
    years = registry()["years"][key]
    if year not in years:
        raise ValueError(
            text_of(message, years_available=" ".join(str(y) for y in years))
        )


def check_text(name: str, value) -> None:
    if not isinstance(value, str):
        raise _wrong_type(name, "a text", value)


def check_texts(name: str, value) -> list[str] | None:
    """`None`, one text or several texts, returned as a list."""
    if value is None:
        return None
    if isinstance(value, str):
        return [value]
    if isinstance(value, (dict, bytes)):
        raise _wrong_type(name, "a text or a list of texts", value)
    try:
        values = list(value)
    except TypeError:
        raise _wrong_type(name, "a text or a list of texts", value) from None
    for item in values:
        if not isinstance(item, str):
            raise _wrong_type(name, "a text or a list of texts", item)
    return [str(item) for item in values]
