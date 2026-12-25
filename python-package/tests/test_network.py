"""Small real files, downloaded into a temporary cache."""

import csv
import importlib.util
from pathlib import Path

import duckdb
import pytest

import censobr
from censobr._registry import labels, registry

pytestmark = pytest.mark.network

HERE = Path(__file__).parent


def test_emigration_with_households():
    # rows and people counted in R with the data release v1.0.0
    df = censobr.read_emigration(2010, add_labels="pt", as_data_frame=True)
    assert len(df) == 53777
    assert set(df["V0303"].dropna()) == {"Masculino", "Feminino"}


def test_mortality(capsys):
    deaths = censobr.read_mortality(2010, add_labels="pt")
    assert len(deaths) == 111555
    found = {row[0] for row in duckdb.sql("SELECT DISTINCT V0704 FROM deaths").fetchall()}
    assert found - {None} <= set(labels("mortality", 2010)["V0704"].values())
    capsys.readouterr()
    censobr.read_mortality(2010)
    assert "Reading data cached locally." in capsys.readouterr().err


def test_public_2022():
    with pytest.warns(censobr.PublicMicrodataWarning):
        deaths = censobr.read_mortality(2022, add_labels="pt", columns=["M0150"])
    assert deaths.columns == ["M0150"]


@pytest.mark.parametrize("year, dataset", [(2010, "Basico"), (2022, "Basico")])
def test_tracts(year, dataset):
    tracts = censobr.read_tracts(year, dataset)
    assert len(tracts) > 300_000


def test_documentation():
    path = censobr.data_dictionary(2010, "microdata")
    assert Path(path).read_bytes()[:2] == b"PK"  # an xlsx file is a zip file
    assert Path(censobr.interview_manual(1960)).read_bytes()[:4] == b"%PDF"
    assert Path(censobr.questionnaire(2022, "short")).read_bytes()[:4] == b"%PDF"


def test_real_columns_match_the_data_release():
    path = HERE.parent / "helpers" / "real_columns.py"
    spec = importlib.util.spec_from_file_location("real_columns", path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    with (HERE / "real_columns.csv").open(encoding="utf-8", newline="") as file:
        rows = [tuple(row.values()) for row in csv.DictReader(file)]
    now = [(name, *row) for name, url in helper.files().items()
           for row in helper.columns(url)]  # fmt: skip
    assert rows == now, "run helpers/real_columns.py"
    assert registry()["data_release"]
