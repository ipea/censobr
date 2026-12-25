"""Small made-up data files with the names and columns of the real ones.

Every labelled code is there, plus a code without a label and missing values.
Household numbers repeat across municipalities, and municipality codes across
states, so a wrong label, table or merge key changes the result.
"""

import csv
import zlib
from functools import lru_cache
from pathlib import Path

import duckdb

from censobr._open import quote_name, quote_text
from censobr._registry import ANY_OTHER_CODE, labels, registry

TYPES = {"int32": "INTEGER", "int64": "BIGINT", "float64": "DOUBLE", "string": "VARCHAR"}
UNKNOWN_CODE = 999_983

STATES, PLACES, NUMBERS = 2, 3, 30
HOUSEHOLDS = STATES * PLACES * NUMBERS
MAIN_ROWS = 450

#: Household number, in each table. It is unique in the country only in 2022
NUMBER = {"censobr_idhousehold", "id_household", "V0300"}
NUMBER_2022 = {"D0100", "P0100", "M0100", "F0100"}


@lru_cache(maxsize=None)
def real_columns() -> dict[str, dict[str, str]]:
    found = {}
    with Path(__file__).with_name("real_columns.csv").open(encoding="utf-8") as file:
        for row in csv.DictReader(file):
            found.setdefault(row["file"], {})[row["column"]] = row["type"]
    return found


def controlled_columns(dataset: str) -> dict[str, str]:
    """Columns of a 2022 file written by `import_microdata22()`."""
    facts = registry()["import_2022"]
    text = {"name_region", "abbrev_state", "name_state"}
    place = {
        name: "VARCHAR" if name in text else "INTEGER"
        for name in facts["geography"]["columns"]
    }
    own = {name: TYPES[t] for name, t in facts["column_types"][dataset].items()}
    return place | own


def _value(name: str, kind: str, codes: dict, year: int, household_file: bool, salt):
    """SQL with the value of a column in row `i`."""
    # households are rows 0 to 179. In the other files, the last 12 of every
    # 192 rows belong to households that do not exist
    h = "i" if household_file else f"(i * 7 % {HOUSEHOLDS + 12})"
    missing = "false" if household_file else "i % 29 = 28"
    if year != 2022 and name in NUMBER | {"code_state", "code_muni"}:
        value = {
            "code_state": f"11 + {h} // {PLACES * NUMBERS}",
            "code_muni": f"1 + ({h} // {NUMBERS}) % {PLACES}",
        }.get(name, f"1 + {h} % {NUMBERS}")
        return f"CASE WHEN {missing} THEN NULL ELSE {value} END"
    if year == 2022 and name in NUMBER_2022:
        return f"CASE WHEN {missing} THEN NULL ELSE 1 + {h} END"
    if codes:
        listed = [str(code) for code in codes if code != ANY_OTHER_CODE]
        cycle = [*listed, str(UNKNOWN_CODE), "NULL"]
        return f"([{', '.join(cycle)}])[1 + (i + {salt}) % {len(cycle)}]"
    value = f"(i * 37 + {salt}) % 9973"
    if kind == "DOUBLE":
        value = f"({value}) / 8"
    elif kind == "VARCHAR":
        value = f"'São ' || ({value})"
    return f"CASE WHEN (i + {salt}) % 11 = 0 THEN NULL ELSE {value} END"


def write(folder: Path, name: str, columns: dict[str, str] | None = None) -> Path:
    """Write one file, e.g. `2010_population`, into the current data release."""
    columns = columns or real_columns()[name]
    year, dataset = name.split("_", 1)
    dataset = dataset.split(".")[0]
    household_file = dataset == "households"
    tracts = dataset.startswith("tracts")
    codes = {} if tracts else labels(dataset, int(year))
    selected = []
    for column, kind in columns.items():
        salt = zlib.crc32(f"{name}/{column}".encode()) % 5000
        value = _value(
            column, kind, codes.get(column, {}), int(year), household_file, salt
        )
        selected.append(f"CAST({value} AS {kind}) AS {quote_name(column)}")

    release = registry()["data_release"]
    file = Path(folder, f"data_release_{release}", f"{name}_{release}.parquet")
    file.parent.mkdir(parents=True, exist_ok=True)
    rows = HOUSEHOLDS if household_file else 20 if tracts else MAIN_ROWS
    with duckdb.connect() as connection:
        connection.execute(
            f"COPY (SELECT {', '.join(selected)} FROM range({rows}) t(i)) "
            f"TO {quote_text(file.as_posix())} (FORMAT parquet)"
        )
    return file


def write_controlled(folder: Path, dataset: str) -> Path:
    return write(folder, f"2022_{dataset}.controlado", controlled_columns(dataset))
