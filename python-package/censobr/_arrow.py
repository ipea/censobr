"""Results as a pyarrow `Dataset`, which reads the file only when asked for rows.

A dataset cannot compute labels. With them, the result is a pyarrow `Table`.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pyarrow.dataset


def scan(file: Path, columns: list[str] | None = None) -> pyarrow.dataset.Dataset:
    """A dataset with only `columns`, in this order. Others are never read."""
    import pyarrow
    import pyarrow.dataset

    data = pyarrow.dataset.dataset(file, format="parquet")
    if columns is None:
        return data
    schema = data.schema
    return data.replace_schema(pyarrow.schema([schema.field(name) for name in columns]))


def in_memory(table: pyarrow.Table) -> pyarrow.dataset.Dataset:
    import pyarrow.dataset

    return pyarrow.dataset.dataset(table)
