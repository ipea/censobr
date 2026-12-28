"""The same calls in R and in Python give the same data, messages and errors.

R runs once, for all calls, on made-up files. It needs `Rscript` and the
packages that censobr uses. Run with `pytest -m r_parity`.
"""

import json
import os
import re
import subprocess
import warnings
from pathlib import Path

import duckdb
import made_up
import pandas
import polars
import pyarrow
import pyarrow.dataset
import pyarrow.parquet
import pytest
import yaml

import censobr
from censobr import _cache, _messages
from censobr._open import quote_text
from censobr._registry import registry

pytestmark = pytest.mark.r_parity

HERE = Path(__file__).parent
FACTS = registry()
FAKE_ZIP = (
    HERE.parents[1] / "inst" / "extdata" / "microdata_2022_controlado_fake.zip"
).as_posix()
#: Folders that Python uses in place of those that R uses in the same call
IN_PYTHON = {"imported-r": "imported-again", "imported-python": "imported-r"}
MICRODATA = ["population", "households", "families", "mortality", "emigration"]


def _name(dataset, year):
    return f"{year}_{dataset}{'.publico' if year == 2022 else ''}"


def _calls():
    """Every call, as {id: (cache folder, function, arguments)}."""
    calls = {}

    def add(call, folder, function, **arguments):
        calls[call] = (folder, function, {"showProgress": False, **arguments})

    for dataset in MICRODATA:
        for year in FACTS["years"][dataset]:
            call = f"{dataset}-{year}"
            add(call, "public", f"read_{dataset}", year=year)
            add(f"{call}-pt", "public", f"read_{dataset}", year=year, add_labels="pt")

    # all columns of both tables, in another order
    columns = made_up.real_columns()
    for year in FACTS["years"]["merge_households"]:
        both = {**columns[_name("population", year)], **columns[_name("households", year)]}
        if year in (1980, 1991):
            both = columns[_name("population", year)]
        for language in (None, "pt"):
            add(
                f"merge-population-{year}-{language}", "public", "read_population",
                year=year, columns=sorted(both, key=str.lower), add_labels=language,
                merge_households=True,
            )  # fmt: skip
    for dataset, year in (("mortality", 2010), ("mortality", 2022), ("emigration", 2010)):
        for language in (None, "pt"):
            add(
                f"merge-{dataset}-{year}-{language}", "public", f"read_{dataset}",
                year=year, add_labels=language, merge_households=True,
            )  # fmt: skip
    add(
        "merge-some", "public", "read_mortality", year=2010, add_labels="pt",
        columns=["V0201", "V0704", "V0201"], merge_households=True, verbose=False,
    )  # fmt: skip

    for year, datasets in FACTS["tracts_datasets"].items():
        for dataset in datasets:
            add(
                f"tracts-{year}-{dataset}", "public", "read_tracts",
                year=int(year), dataset=dataset,
            )  # fmt: skip

    for dataset in ("population", "households", "families", "mortality"):
        add(
            f"controlled-{dataset}", "controlled", f"read_{dataset}",
            year=2022, add_labels="pt",
        )  # fmt: skip
    own = made_up.controlled_columns
    add(
        "controlled-merge", "controlled", "read_population", year=2022, add_labels="pt",
        columns=list({**own("population"), **own("households")}), merge_households=True,
    )  # fmt: skip

    add("data-frame", "public", "read_mortality", year=2010, as_data_frame=True,
        add_labels="pt", verbose=False)  # fmt: skip

    for function, key in (("data_dictionary", "microdata"), ("data_dictionary", "tracts")):
        for year in FACTS["years"][f"dictionary_{key}"]:
            add(f"{function}-{key}-{year}", "public", function, year=year, dataset=key)
    for year in FACTS["years"]["questionnaire"]:
        for kind in ("long", "short"):
            add(f"questionnaire-{year}-{kind}", "public", "questionnaire", year=year,
                type=kind)  # fmt: skip
    for year in FACTS["years"]["interview_manual"]:
        add(f"manual-{year}", "public", "interview_manual", year=year)

    # each language imports the 2022 data, and then reads what the other wrote
    calls["import"] = ("imported-r", "import_microdata22", {"zip_path": FAKE_ZIP})
    for dataset in FACTS["import_2022"]["tables"].values():
        add(f"imported-{dataset}", "imported-python", f"read_{dataset}", year=2022)

    # errors
    for dataset in ("microdata", "tracts", "x", "Families", *MICRODATA):
        add(f"bad-year-dictionary-{dataset}", "public", "data_dictionary", year=1950,
            dataset=dataset)  # fmt: skip
    add("no-dictionary", "public", "data_dictionary", year=2010)
    add("no-type", "public", "questionnaire", year=2010)
    add("bad-type", "public", "questionnaire", year=2010, type="x")
    add("bad-year-questionnaire", "public", "questionnaire", year=1950, type="long")
    add("bad-year-manual", "public", "interview_manual", year=1950)
    add("no-year", "public", "read_population")
    for dataset in MICRODATA:
        add(f"bad-year-{dataset}", "public", f"read_{dataset}", year=2005)
    add("bad-year-tracts", "public", "read_tracts", year=2005, dataset="Basico")
    add("no-dataset", "public", "read_tracts", year=2010)
    for year in FACTS["years"]["tracts"]:
        add(f"bad-dataset-{year}", "public", "read_tracts", year=year, dataset="x")
    add("one-absent", "public", "read_population", year=2010, columns=["zz", "V0601"])
    add("absent", "public", "read_population", year=2010, columns=["a", "b", "c"])
    add("absent-merge", "public", "read_population", year=2010, columns=["a", "b"],
        merge_households=True)  # fmt: skip
    add("merge-no-columns", "public", "read_population", year=2010,
        merge_households=True)  # fmt: skip
    return calls


CALLS = _calls()


@pytest.fixture(scope="module")
def folders(tmp_path_factory):
    root = tmp_path_factory.mktemp("parity")
    for name in made_up.real_columns():
        made_up.write(root / "public", name)
    for dataset in ("population", "households", "families", "mortality"):
        made_up.write_controlled(root / "controlled", dataset)
    release = root / "public" / f"data_release_{FACTS['data_release']}"
    years = FACTS["years"]["questionnaire"]
    for name in (
        *(f"{year}_dictionary_microdata.xlsx" for year in years),
        *(f"{year}_dictionary_tracts.pdf" for year in years if year != 2022),
        "2022_dictionary_tracts.xlsx",
        *(f"{year}_questionnaire_{kind}.pdf" for year in years for kind in ("long", "short")),
        *(f"{year}_interview_manual.pdf" for year in years),
    ):  # fmt: skip
        (release / name).write_bytes(b"x" * 6000)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(_cache, "cache_dir", lambda: root / "imported-python")
        censobr.import_microdata22(FAKE_ZIP, verbose=False)
    return root


@pytest.fixture(scope="module")
def r_answers(folders):
    calls = [
        {"id": call, "cache": (folders / folder).as_posix(), "fun": function,
         "args": {k: v for k, v in arguments.items() if v is not None}}
        for call, (folder, function, arguments) in CALLS.items()
    ]  # fmt: skip
    (folders / "calls.json").write_text(json.dumps(calls), "utf-8")
    (folders / "out").mkdir()
    # R never sees the cache or the settings of the user
    env = os.environ | {
        "R_USER_CACHE_DIR": str(folders / "r-cache"),
        "R_USER_CONFIG_DIR": str(folders / "r-config"),
    }
    command = ["Rscript", HERE / "parity.R", HERE.parents[1], folders / "calls.json",
               folders / "out"]  # fmt: skip
    result = subprocess.run(command, env=env, capture_output=True, check=False)
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
    answers = json.loads((folders / "out" / "answers.json").read_text("utf-8"))
    return {answer["id"]: answer for answer in answers}


def _flat(text):
    """The text without symbols and line ends, which cli chooses."""
    return re.sub(r"\s+", " ", re.sub(r"(^|\n| )[iℹ!✔✖] ", " ", text)).strip()


def _as_python(text):
    """What R says, with the replacements listed in python_side.yml."""
    side = yaml.safe_load((HERE.parent / "helpers" / "python_side.yml").read_text("utf-8"))
    for rule in side["messages"]["replacements"]:
        text = text.replace(rule["r"], rule["python"])
    return _flat(text)


def _in_python(arguments):
    """`as_data_frame` is `output` in Python."""
    arguments = dict(arguments)
    if arguments.pop("as_data_frame", False):
        arguments["output"] = "pandas"
    return arguments


@pytest.mark.parametrize("call", CALLS)
def test_same_as_r(call, folders, r_answers, capsys, monkeypatch, new_duckdb):
    folder, function, arguments = CALLS[call]
    in_r = r_answers[call]
    in_python = IN_PYTHON.get(folder, folder)
    monkeypatch.setattr(_cache, "cache_dir", lambda: folders / in_python)

    result, error = None, None
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            result = getattr(censobr, function)(**_in_python(arguments))
        except (ValueError, TypeError) as raised:
            error = str(raised)

    said = [_flat(line) for line in capsys.readouterr().err.splitlines()]
    only_python = _flat(_messages.text_of("controlled_data"))
    assert [line for line in said if line != only_python] == [
        _as_python(line).replace(folder, in_python) for line in in_r["messages"]
    ]

    # R warns twice for a merged 1960 table, and ends the 2022 warning in
    # another way, so only the main text is compared
    def main_texts(texts):
        return list(dict.fromkeys(_flat(t).split(". ")[0] for t in texts))

    assert main_texts(str(w.message) for w in caught) == main_texts(in_r["warnings"])

    assert (error is None) == ("error" not in in_r), (error, in_r.get("error"))
    if error is not None:
        assert _flat(error) == _as_python(in_r["error"])
        return
    if isinstance(result, str) or result is None:
        assert result == in_r.get("path")
        return
    _assert_same_data(result, folders / "out" / f"{call}.parquet")


@pytest.mark.parametrize("output", ["polars", "arrow"])
@pytest.mark.parametrize(
    "call", [c for c, (_, function, _) in CALLS.items() if function.startswith("read_")]
)
def test_other_outputs_same_as_r(call, output, folders, r_answers, monkeypatch, new_duckdb):
    if "error" in r_answers[call]:
        pytest.skip("an error in R, compared above")
    folder, function, arguments = CALLS[call]
    monkeypatch.setattr(
        _cache, "cache_dir", lambda: folders / IN_PYTHON.get(folder, folder)
    )
    arguments = _in_python(arguments) | {"output": output, "verbose": False}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = getattr(censobr, function)(**arguments)
    if output == "arrow":
        labelled = arguments.get("add_labels") is not None
        assert isinstance(result, pyarrow.Table) == labelled
        result = result if labelled else result.to_table()
    _assert_same_data(result, folders / "out" / f"{call}.parquet")


def _assert_same_data(result, file):
    with duckdb.connect() as connection:
        if not isinstance(result, pandas.DataFrame):
            python_file = file.with_suffix(".python")
            if isinstance(result, polars.LazyFrame):
                # an Enum is text in R
                enums = [c for c, t in result.collect_schema().items() if t == polars.Enum]
                result = result.with_columns(polars.col(enums).cast(polars.String))
                result.collect().write_parquet(python_file)
            elif isinstance(result, pyarrow.Table):
                pyarrow.parquet.write_table(result, python_file)
            else:
                result.write_parquet(python_file.as_posix())
            source = f"read_parquet({quote_text(python_file.as_posix())})"
        else:
            # a pandas category is text in R
            result = result.astype(
                {c: object for c, t in result.dtypes.items() if t == "category"}
            )
            connection.register("data_frame", result)
            source = "data_frame"
        r_source = f"read_parquet({quote_text(file.as_posix())})"

        def describe(table):
            rows = connection.sql(f"DESCRIBE SELECT * FROM {table}").fetchall()
            return [row[:2] for row in rows]

        assert describe(source) == describe(r_source)
        for a, b in ((source, r_source), (r_source, source)):
            extra = connection.sql(
                f"SELECT * FROM {a} EXCEPT ALL SELECT * FROM {b} LIMIT 1"
            ).fetchall()
            assert extra == [], f"rows in {a} that are not in {b}"
        counts = [
            connection.sql(f"SELECT count(*) FROM {table}").fetchall()[0][0]
            for table in (source, r_source)
        ]
        assert counts[0] == counts[1] > 0
