"""The files exported from R are complete, and Python can use them."""

import csv
import inspect
import json
import re
from pathlib import Path

import pytest

import censobr
from censobr import _api, _impl
from censobr._registry import ANY_OTHER_CODE, labels, registry

HERE = Path(__file__).parent
MICRODATA = ["population", "households", "families", "mortality", "emigration"]


def test_all_functions_are_public():
    assert len(_api.__all__) == 13
    for name in _api.__all__:
        assert callable(getattr(censobr, name))


@pytest.mark.parametrize("name", _api.__all__)
def test_help_text(name):
    doc = inspect.getdoc(getattr(censobr, name))
    for part in ("Returns\n-------", "Examples\n--------"):
        assert part in doc
    for argument in inspect.signature(getattr(censobr, name)).parameters:
        assert re.search(rf"^{argument} : ", doc, re.MULTILINE)


def test_signature_is_the_one_of_r():
    # written by hand on purpose: `merge_households` comes last here, and
    # fourth in read_mortality(), as in R. `output` is `as_data_frame` in R
    population = inspect.signature(censobr.read_population).parameters
    assert list(population) == [
        "year", "columns", "add_labels", "output", "showProgress",
        "cache", "verbose", "merge_households",
    ]  # fmt: skip
    assert population["year"].default is inspect.Parameter.empty
    assert population["columns"].default is None
    assert population["output"].default == "duckdb"
    assert population["showProgress"].default is True
    assert population["merge_households"].default is False
    assert list(inspect.signature(censobr.read_mortality).parameters)[3] == (
        "merge_households"
    )


def test_missing_arguments(monkeypatch):
    received = {}
    monkeypatch.setitem(vars(_impl), "read_tracts", received.update)
    censobr.read_tracts(2010)
    assert received["year"] == 2010
    assert received["dataset"] is None

    # left out, `path` must never become None: that would reset the cache folder
    with pytest.raises(TypeError, match="path"):
        censobr.set_censobr_cache_dir()
    with pytest.raises(TypeError, match="zip_path"):
        censobr.import_microdata22()
    # a misspelled argument is still an error
    with pytest.raises(TypeError, match="yaer"):
        censobr.read_population(yaer=2010)


def test_functions_without_code_are_recorded():
    text = (HERE.parent / "PARITY.md").read_text("utf-8")
    rows = re.findall(r"^\| `(\w+)` \| (.*?) *\|$", text, re.MULTILINE)
    assert all(reason for _, reason in rows)
    recorded = {name for name, _ in rows}
    without_code = {name for name in _api.__all__ if name not in vars(_impl)}
    assert without_code - recorded == set(), "write the code or add it to PARITY.md"
    assert recorded - without_code == set(), "has code now: delete it from PARITY.md"


def test_registry():
    facts = registry()
    assert re.fullmatch(r"v\d+\.\d+\.\d+", facts["data_release"])
    assert facts["docs_release"] == "censo_docs"
    for name in _api.__all__:
        if name.startswith("read_"):
            assert facts["years"][name.removeprefix("read_")]
    assert set(facts["tracts_datasets"]) == {str(y) for y in facts["years"]["tracts"]}
    assert set(facts["import_2022"]["column_types"]) == {
        "households", "families", "mortality", "population",
    }  # fmt: skip


def test_labels():
    # every data set and year that R reads has labels
    for dataset in MICRODATA:
        for year in registry()["years"][dataset]:
            assert labels(dataset, year), (dataset, year)
    assert labels("population", 2010)["V0601"][2] == "Feminino"
    assert labels("households", 2000)["V0210"][ANY_OTHER_CODE] == "Não"


def test_each_code_has_one_label():
    path = Path(censobr.__file__).parent / "extdata" / "labels.csv"
    with path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    keys = [(r["dataset"], r["year"], r["variable"], r["code"]) for r in rows]
    assert len(keys) == len(set(keys))
    assert all(row["label"].strip() for row in rows)


def test_messages():
    messages = json.loads((HERE / "r_messages.json").read_text("utf-8"))
    assert all(("text" in m) != ("code" in m) for m in messages)
    texts = [text for m in messages for text in m.get("text", [])]
    assert "Reading data cached locally." in texts
