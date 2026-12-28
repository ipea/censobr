"""Facts and labels exported from the R package."""

from __future__ import annotations

import csv
import json
from functools import lru_cache
from importlib.resources import files

#: Code used in `labels.csv` for the label of every code that is not listed
ANY_OTHER_CODE = "*"


@lru_cache(maxsize=None)
def registry() -> dict:
    """Data release, years, data sets, and the layout of the 2022 import."""
    text = files("censobr").joinpath("extdata/registry.json").read_text("utf-8")
    return json.loads(text)


@lru_cache(maxsize=None)
def labels(dataset: str, year: int) -> dict[str, dict[int | str, str]]:
    """Labels of one data set, as `{variable: {code: label}}`."""
    found: dict[str, dict[int | str, str]] = {}
    path = files("censobr").joinpath("extdata/labels.csv")
    with path.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if row["dataset"] == dataset and row["year"] == str(year):
                code = row["code"]
                key = code if code == ANY_OTHER_CODE else int(code)
                found.setdefault(row["variable"], {})[key] = row["label"]
    return found
