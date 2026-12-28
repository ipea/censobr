"""Turn the labels exported from R into SQL."""

from __future__ import annotations

from ._open import quote_name, quote_text
from ._registry import ANY_OTHER_CODE


def label_sql(column: str, codes: dict[int | str, str], categories: bool) -> str:
    """A `CASE` expression with the label of each code.

    `column` is SQL already. A code without a label becomes `NULL`, as in R. With
    `categories`, the result is an ENUM, which becomes a pandas category or an
    Arrow dictionary, and takes far less memory than text.
    """
    whens = " ".join(
        f"WHEN {code} THEN {quote_text(label)}"
        for code, label in codes.items()
        if code != ANY_OTHER_CODE
    )
    sql = f"CASE {column} {whens} END"
    if ANY_OTHER_CODE in codes:
        # a missing value stays missing
        other = quote_text(codes[ANY_OTHER_CODE])
        sql = f"CASE WHEN {column} IS NOT NULL THEN coalesce({sql}, {other}) END"
    if categories:
        names = ", ".join(quote_text(label) for label in dict.fromkeys(codes.values()))
        sql = f"CAST({sql} AS ENUM ({names}))"
    return sql


def column_sql(table: str, name: str, codes: dict, categories: bool) -> str:
    """One column after `SELECT`, with its labels if it has any in `codes`."""
    sql = f"{table}.{quote_name(name)}"
    if name in codes:
        sql = label_sql(sql, codes[name], categories)
    return f"{sql} AS {quote_name(name)}"
