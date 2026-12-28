import sys
import warnings
from pathlib import Path

import duckdb
import made_up
import pandas
import polars
import pyarrow
import pyarrow.dataset
import pytest

import censobr
from censobr import _cache, _open, _polars, _read
from censobr._labels import label_sql
from censobr._registry import labels, registry

QUIET = {"showProgress": False, "verbose": False}


@pytest.fixture
def data(new_duckdb, monkeypatch):
    """Write made-up files into the cache. A download would fail."""

    def no_download(*args, **kwargs):
        raise AssertionError("tried to download")

    monkeypatch.setattr("censobr._download._save", no_download)

    def write(*names):
        for name in names:
            made_up.write(_cache.cache_dir(), name)

    return write


def test_lazy_result_with_labels(data):
    data("2010_population")
    pop = censobr.read_population(
        2010, columns=["abbrev_state", "V0601"], add_labels="pt", **QUIET
    )
    assert isinstance(pop, duckdb.DuckDBPyRelation)
    assert pop.columns == ["abbrev_state", "V0601"]
    rows = duckdb.sql("SELECT V0601, count(*) FROM pop GROUP BY 1").fetchall()
    assert {label for label, _ in rows} == {"Masculino", "Feminino", "Ignorado", None}
    assert duckdb.sql("SELECT 1 FROM pop WHERE V0601 = 'typo'").fetchall() == []


def test_columns(data):
    data("2010_mortality")
    one = censobr.read_mortality(2010, columns="V0704", **QUIET)
    assert one.columns == ["V0704"]
    # in the order asked for, and once each, as in R
    two = censobr.read_mortality(2010, columns=["V0704", "V0300", "V0704"], **QUIET)
    assert two.columns == ["V0704", "V0300"]
    everything = censobr.read_mortality(2010, **QUIET)
    assert everything.columns == list(made_up.real_columns()["2010_mortality"])

    with pytest.raises(ValueError, match='Columns "v0704" and "x" not found'):
        censobr.read_mortality(2010, columns=["v0704", "V0300", "x"], **QUIET)
    with pytest.raises(ValueError, match="empty"):
        censobr.read_mortality(2010, columns=[], **QUIET)


def test_data_frame(data):
    data("2010_mortality")
    df = censobr.read_mortality(2010, add_labels="pt", output="pandas", **QUIET)
    assert isinstance(df, pandas.DataFrame)
    assert len(df) == made_up.MAIN_ROWS
    sex = df["V0704"].cat
    assert list(sex.categories) == list(labels("mortality", 2010)["V0704"].values())
    assert not sex.ordered
    lazy = censobr.read_mortality(2010, add_labels="pt", **QUIET).df()
    assert df["V0704"].astype(object).equals(lazy["V0704"].astype(object))


def test_polars(data):
    data("2010_mortality")
    lazy = censobr.read_mortality(2010, add_labels="pt", output="polars", **QUIET)
    assert isinstance(lazy, polars.LazyFrame)
    sex = list(labels("mortality", 2010)["V0704"].values())
    assert lazy.collect_schema()["V0704"] == polars.Enum(sex)
    df = lazy.collect()
    assert df.height == made_up.MAIN_ROWS
    expected = censobr.read_mortality(2010, add_labels="pt", output="pandas", **QUIET)
    assert df["V0704"].null_count() == expected["V0704"].isna().sum() > 0
    # sorted in the order of the codes, not of the alphabet
    assert df["V0704"].drop_nulls().unique().sort().to_list() == sex


def test_arrow_with_labels(data):
    data("2010_mortality")
    table = censobr.read_mortality(2010, add_labels="pt", output="arrow", **QUIET)
    assert isinstance(table, pyarrow.Table)
    assert table.num_rows == made_up.MAIN_ROWS
    sex = table.column("V0704")
    assert pyarrow.types.is_dictionary(sex.type)
    assert not sex.type.ordered
    codes = labels("mortality", 2010)["V0704"].values()
    assert set(sex.to_pylist()) == {*codes, None}
    # also when none of the columns has labels
    table = censobr.read_mortality(
        2010, columns="V0300", add_labels="pt", output="arrow", **QUIET
    )
    assert isinstance(table, pyarrow.Table)


def test_arrow_without_labels(data):
    data("2010_mortality", "2010_households", "2010_tracts_basico")
    how = {"output": "arrow", **QUIET}
    on_disk = pyarrow.dataset.FileSystemDataset
    everything = censobr.read_mortality(2010, **how)
    assert isinstance(everything, on_disk)
    assert everything.schema.names == list(made_up.real_columns()["2010_mortality"])
    two = censobr.read_mortality(2010, columns=["V0704", "V0300", "V0704"], **how)
    assert isinstance(two, on_disk)
    assert two.schema.names == ["V0704", "V0300"]
    assert two.to_table().equals(everything.to_table(columns=["V0704", "V0300"]))
    assert isinstance(censobr.read_tracts(2010, "Basico", **how), on_disk)
    # DuckDB reads it by the name of the variable
    assert duckdb.sql("SELECT count(*) FROM two").fetchall() == [(made_up.MAIN_ROWS,)]

    merged = censobr.read_mortality(
        2010, columns=["V0704", "V0201"], merge_households=True, **how
    )
    assert isinstance(merged, pyarrow.dataset.Dataset)
    assert merged.schema.names == ["V0704", "V0201"]
    assert merged.count_rows() == made_up.MAIN_ROWS


def test_polars_results_can_be_joined(data):
    data("2010_mortality", "2010_households")
    how = {"output": "polars", **QUIET}
    m = censobr.read_mortality(2010, columns=["V0300", "V0704"], **how)
    h = censobr.read_households(2010, columns=["V0300", "V0201"], **how)
    # a query of DuckDB that the user has not read yet does not matter
    duckdb.execute("SELECT * FROM range(1000000)")
    duckdb.fetchone()
    for _ in range(5):
        assert m.join(h, on="V0300").collect().height > 0
    assert len(duckdb.fetchall()) == 999_999


def test_polars_in_a_folder_with_brackets(tmp_path, monkeypatch):
    file = made_up.write(tmp_path / "a[1]", "2010_mortality")
    assert _polars.scan(file).select(polars.len()).collect().item() == made_up.MAIN_ROWS


def test_output(data, monkeypatch):
    for read in (
        lambda output: censobr.read_mortality(2010, output=output),
        lambda output: censobr.read_tracts(2010, "Basico", output=output),
    ):
        with pytest.raises(ValueError, match='one of "duckdb", "polars", "arrow"'):
            read("dplyr")
        with pytest.raises(TypeError, match="`output` must be a text"):
            read(True)
        with monkeypatch.context() as patch:
            # as if they were not installed. Nothing is downloaded
            patch.setitem(sys.modules, "polars", None)
            patch.setitem(sys.modules, "pyarrow", None)
            for output in ("polars", "arrow"):
                with pytest.raises(ImportError, match=rf"censobr\[{output}\]"):
                    read(output)


def test_labels_in_sql():
    codes = {1: "it's", 2: "same", 3: "same"}
    sql = label_sql("a", codes, categories=True)
    rows = duckdb.sql(f"SELECT {sql} FROM (VALUES (1),(2),(3),(4),(NULL)) t(a)")
    assert rows.fetchall() == [("it's",), ("same",), ("same",), (None,), (None,)]
    sql = label_sql("a", {1: "Sim", "*": "Não"}, categories=False)
    rows = duckdb.sql(f"SELECT {sql} FROM (VALUES (1),(4),(NULL)) t(a)")
    assert rows.fetchall() == [("Sim",), ("Não",), (None,)]


@pytest.mark.parametrize("year", registry()["years"]["merge_households"])
def test_merge(data, year):
    public = ".publico" if year == 2022 else ""
    main, households = f"{year}_population{public}", f"{year}_households{public}"
    data(main, households)
    in_main = made_up.real_columns()[main]
    only_there = [c for c in made_up.real_columns()[households] if c not in in_main]
    if year in _read.ALREADY_MERGED:
        with pytest.raises(ValueError, match="not found"):
            _merged(year, ["xx"])
        assert len(_merged(year, [next(iter(in_main))]).fetchall()) == made_up.MAIN_ROWS
        return

    keys = _read.MERGE_KEYS_2022["population"] if year == 2022 else (
        _read.MERGE_KEYS[year]
    )  # fmt: skip
    main_keys = [key for key, _ in keys]
    if only_there:
        merged = _merged(year, [*main_keys, *only_there])
        # one row for each person, also without a household
        assert len(merged.fetchall()) == made_up.MAIN_ROWS
        assert merged.columns == [*main_keys, *only_there]
        lazy = _merged(year, [*main_keys, *only_there], output="polars")
        assert lazy.collect().shape == (made_up.MAIN_ROWS, len(merged.columns))


def _merged(year, columns, **arguments):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return censobr.read_population(
            year, columns=columns, merge_households=True, **arguments, **QUIET
        )


def test_every_merge_year_has_a_key():
    years = set(registry()["years"]["merge_households"])
    assert years == {*_read.MERGE_KEYS, *_read.ALREADY_MERGED, 2022}


def test_merge_messages(data, capsys):
    data("1980_population", "2010_population", "2010_households")
    arguments = {"merge_households": True, "showProgress": False}
    censobr.read_population(1980, columns="V604", **arguments)
    err = capsys.readouterr().err
    assert "already includes all variables" in err
    assert "Merging" not in err
    censobr.read_population(2010, columns="V0601", **arguments)
    assert "Merging household variables." in capsys.readouterr().err


@pytest.mark.parametrize("year", registry()["years"]["tracts"])
def test_tracts(data, year):
    data(f"{year}_tracts_basico")
    tracts = censobr.read_tracts(year, "BASICO", **QUIET)
    assert tracts.columns == list(made_up.real_columns()[f"{year}_tracts_basico"])
    with pytest.raises(ValueError, match="Options: Basico, Domicilio.*, and"):
        censobr.read_tracts(year)
    with pytest.raises(ValueError, match="currently available: Basico, Domicilio"):
        censobr.read_tracts(year, "x")
    lazy = censobr.read_tracts(year, "Basico", output="polars", **QUIET)
    assert lazy.collect_schema().names() == tracts.columns


def test_errors_come_before_the_download(data):
    with pytest.raises(ValueError, match="Please declare the `year`"):
        censobr.read_population()
    with pytest.raises(ValueError, match="only for the years 2010 2022"):
        censobr.read_mortality(2000)
    with pytest.raises(ValueError, match="`columns` is required"):
        censobr.read_population(2010, merge_households=True)
    with pytest.raises(ValueError, match='`add_labels` must be "pt"'):
        censobr.read_population(2010, add_labels="en")
    with pytest.raises(TypeError, match="`add_labels`"):
        censobr.read_population(2010, add_labels=True)
    with pytest.raises(TypeError, match="`cache`"):
        censobr.read_population(2010, cache="no")
    with pytest.raises(TypeError, match="`dataset` must be a text"):
        censobr.read_tracts(2010, 1)


def test_warning_1960(data):
    data("1960_population", "1960_households")
    with pytest.warns(censobr.Census1960Warning, match="two different") as caught:
        censobr.read_population(1960, columns="V202", merge_households=True, **QUIET)
    assert len(caught) == 1
    assert caught[0].filename == __file__


def test_public_and_controlled_2022(data, capsys):
    folder = _cache.cache_dir()
    data("2022_population.publico", "2022_households.publico")
    arguments = {"columns": "P0150", "merge_households": True, "showProgress": False}
    with pytest.warns(censobr.PublicMicrodataWarning) as caught:
        censobr.read_population(2022, **arguments)
    assert len(caught) == 1  # and not one for each table
    assert "set_censobr_cache_dir" in str(caught[0].message)
    assert "older data release" not in str(caught[0].message)

    made_up.write_controlled(folder, "population")
    capsys.readouterr()
    with pytest.warns(censobr.PublicMicrodataWarning) as caught:
        censobr.read_population(2022, **arguments)
    assert len(caught) == 1  # only the households are public now
    assert "saved in the notebook file" in capsys.readouterr().err

    made_up.write_controlled(folder, "households")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        # used first, whatever the value of `cache`
        pop = censobr.read_population(2022, cache=False, **arguments)
    assert len(pop.fetchall()) == made_up.MAIN_ROWS
    assert Path(_temp_folder()).name.startswith("censobr_duckdb_")


def _temp_folder():
    return duckdb.sql("SELECT current_setting('temp_directory')").fetchall()[0][0]


def test_controlled_file_of_an_older_release(data, cached):
    data("2022_mortality.publico")
    old = cached("2022_mortality.controlado_v0.7.0.parquet", release="v0.7.0")
    with pytest.warns(censobr.PublicMicrodataWarning, match="import them again") as w:
        censobr.read_mortality(2022, **QUIET)
    assert old.as_posix() in str(w[0].message)


@pytest.mark.parametrize("output", _read.OUTPUTS)
def test_corrupted_household_file(data, output):
    data("2010_population", "2010_households")
    good, bad = sorted(_cache.release_dir().iterdir(), reverse=True)
    bad.write_bytes(bad.read_bytes()[:3000])
    with pytest.raises(censobr.CensobrCorruptedFileError):
        censobr.read_population(
            2010, columns="V0601", merge_households=True, output=output, **QUIET
        )
    assert good.exists()
    assert not bad.exists()


@pytest.mark.parametrize("output", ["arrow", "pandas"])
def test_unread_result(data, output):
    data("2010_mortality")
    duckdb.execute("SELECT * FROM range(1000000)")
    duckdb.fetchone()
    with pytest.raises(RuntimeError, match="read its remaining rows"):
        censobr.read_mortality(2010, add_labels="pt", output=output, **QUIET)
    duckdb.fetchall()


def test_results_can_be_joined(data):
    data("2010_mortality", "2010_households")
    m = censobr.read_mortality(2010, columns=["V0300", "V0704"], **QUIET)
    h = censobr.read_households(2010, columns=["V0300", "V0201"], **QUIET)
    assert m.join(h, "V0300").columns == ["V0300", "V0704", "V0201"]


def test_quoted_names():
    assert _open.quote_name('a"b') == '"a""b"'
