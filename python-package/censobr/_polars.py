"""Results as a polars `LazyFrame`, read by polars itself.

Not `relation.pl(lazy=True)`: it reads through the connection of DuckDB, so a
join of two results fails, and may leave the connection blocked.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from ._registry import ANY_OTHER_CODE

if TYPE_CHECKING:
    import polars


def _label(name: str, codes: dict[int | str, str]) -> polars.Expr:
    """The label of each code. A code without a label becomes null, as in R."""
    import polars as pl

    listed = {code: label for code, label in codes.items() if code != ANY_OTHER_CODE}
    labels = pl.col(name).replace_strict(
        list(listed),
        list(listed.values()),
        default=codes.get(ANY_OTHER_CODE),
        return_dtype=pl.Enum(list(dict.fromkeys(codes.values()))),
    )
    # a missing value stays missing
    return pl.when(pl.col(name).is_not_null()).then(labels).alias(name)


def scan(file: Path) -> polars.LazyFrame:
    import polars as pl

    return pl.scan_parquet(file, glob=False)


def add_households(
    main: polars.LazyFrame, file: Path, keys: list[tuple[str, str]], columns: list[str]
) -> polars.LazyFrame:
    """Add `columns` of the household file. Rows without a household stay."""
    ours, theirs = zip(*keys, strict=True)
    households = scan(file).select(list(dict.fromkeys([*theirs, *columns])))
    return main.join(
        households, left_on=ours, right_on=theirs, how="left", coalesce=False
    )


def select(
    data: polars.LazyFrame, columns: dict[str, dict[int | str, str] | None]
) -> polars.LazyFrame:
    """Keep `columns`, with the labels of those that have any."""
    import polars as pl

    return data.select(
        [_label(name, codes) if codes else pl.col(name) for name, codes in columns.items()]
    )
