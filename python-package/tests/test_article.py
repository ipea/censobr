"""Run the Python code of the website article, about 1 GB of downloads.

To keep the downloads between runs, set CENSOBR_TEST_CACHE to a folder used only
for tests, as in the R package.
"""

import os
import re
from pathlib import Path

import pytest

from censobr import _cache

pytestmark = pytest.mark.article

ARTICLE = Path(__file__).parents[2] / "vignettes" / "articles" / "python.qmd"


def python_code():
    """The Python blocks, except those that cannot run on another computer."""
    text = ARTICLE.read_text("utf-8")
    assert text.count("```{.python .no-run}") == 2
    return re.findall(r"^```python\n(.*?)^```", text, re.MULTILINE | re.DOTALL)


def test_code_of_the_article(monkeypatch, new_duckdb):
    folder = os.environ.get("CENSOBR_TEST_CACHE")
    if folder:
        monkeypatch.setattr(_cache, "default_cache_dir", lambda: Path(folder))
    blocks = python_code()
    assert len(blocks) >= 9
    # one after the other, as someone who follows the article would do
    shared = {"__name__": "article"}
    for block in blocks:
        exec(compile(block, "python.qmd", "exec"), shared)

    # the same numbers as in R, with the data release v1.0.0
    assert round(shared["by_sex"]["people"].sum()) == 190_755_799
    assert round(shared["rio"]["people"][0]) == 15_989_929
    assert round(shared["by_sex_polars"]["people"].sum()) == 190_755_799
    assert round(shared["rent"]["rent"][0], 2) == 478.18
    assert shared["largest"]["abbrev_state"].tolist() == ["SP", "MG", "RJ"]
    assert shared["by_sewage"]["V0207"].isna().sum() == 1
    # `dropna=False` keeps the deaths without information on sewage
    known = shared["total"][shared["total"].index.notna()]
    assert round(shared["total"].sum() - known.sum()) == 23_863


def test_code_fits_the_columns():
    longest = max(len(line) for block in python_code() for line in block.splitlines())
    assert longest <= 48
