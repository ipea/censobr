"""Count the real microdata in Python and in R, and compare. Run before a release.

It downloads about 6 GB into the folder given, once, and takes a while:

    uv run --project python-package python python-package/helpers/compare_real_files.py <folder>

For each data set and year, with and without the household merge, both packages
count the rows and how often each label appears in each labelled column.
"""

import csv
import subprocess
import sys
import time
import warnings
from pathlib import Path

import duckdb

import censobr
from censobr import _cache
from censobr._open import quote_name
from censobr._registry import labels, registry

HERE = Path(__file__).parent
YEARS = registry()["years"]
MICRODATA = ("emigration", "mortality", "families", "households", "population")

#: Published population of each census, and the weight that gives it
POPULATION = {
    1970: ("V054", 94_461_969),
    1980: ("V604", 119_011_052),
    1991: ("V7301", 146_815_212),
    2000: ("P001", 169_872_856),
    2010: ("V0010", 190_755_799),
}


def count(dataset, year, merge):
    read = getattr(censobr, f"read_{dataset}")
    everything = read(year, verbose=False).columns
    wanted = [name for name in everything if name in labels(dataset, year)]
    arguments = {"add_labels": "pt", "verbose": False}
    if merge:
        households = censobr.read_households(year, verbose=False).columns
        wanted += [
            name
            for name in households
            if name not in everything and name in labels("households", year)
        ]
        arguments["merge_households"] = True
    data = read(year, columns=wanted, **arguments)
    case = f"{dataset}-{year}{'-merge' if merge else ''}"
    yield case, "", "", duckdb.sql("SELECT count(*) FROM data").fetchall()[0][0]
    for name in wanted:
        column = quote_name(name)
        for label, n in duckdb.sql(
            f"SELECT {column}, count(*) FROM data GROUP BY 1"
        ).fetchall():
            yield case, name, "NA" if label is None else label, n


def main():
    warnings.simplefilter("ignore")
    folder = Path(sys.argv[1]).resolve()
    _cache.config_file = lambda: folder / "python-config" / "cache_dir"
    censobr.set_censobr_cache_dir(folder / "cache", verbose=False)
    # for DuckDB, when memory runs short
    (folder / "duckdb").mkdir(parents=True, exist_ok=True)
    duckdb.execute(f"SET temp_directory = '{(folder / 'duckdb').as_posix()}'")

    in_python = set()
    for dataset in MICRODATA:
        for year in YEARS[dataset]:
            for merge in (False, True):
                if merge and dataset in ("families", "households"):
                    continue
                start = time.time()
                in_python |= set(count(dataset, year, merge))
                print(dataset, year, merge, f"{time.time() - start:.0f} s", flush=True)
    with (folder / "python.csv").open("w", encoding="utf-8", newline="") as file:
        csv.writer(file).writerows(sorted(in_python))

    ok = True
    for year, (weight, expected) in POPULATION.items():
        people = censobr.read_population(year, columns=weight, verbose=False)  # noqa: F841
        total = duckdb.sql(f"SELECT sum({weight}) FROM people").fetchall()[0][0]
        good = abs(float(total) - expected) < 1
        ok = ok and good
        print(f"population {year}: {float(total):,.2f}", "ok" if good else "WRONG")

    script = HERE / "compare_real_files.R"
    subprocess.run(["Rscript", script, HERE.parents[1], folder], check=True)
    with (folder / "r.csv").open(encoding="utf-8", newline="") as file:
        in_r = {(a, b, c, int(float(n))) for a, b, c, n in csv.reader(file)}

    print(f"{len(in_python)} counts in Python, {len(in_r)} in R")
    for row in sorted(in_python ^ in_r)[:40]:
        print("only in Python" if row in in_python else "only in R", row)
    sys.exit(0 if ok and in_python == in_r else 1)


if __name__ == "__main__":
    main()
