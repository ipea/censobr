"""Write tests/real_columns.csv: the columns of every data file of the release.

Only the end of each file is downloaded, where Parquet keeps the names and types
of the columns. Run it after a new data release, from the root of the repository:

    uv run --project python-package python python-package/helpers/real_columns.py
"""

import csv
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb
import requests

from censobr._registry import registry

OUT = Path(__file__).parents[1] / "tests" / "real_columns.csv"
MICRODATA = ("population", "households", "families", "mortality", "emigration")


def files():
    """Name of each file, without the data release, and its address."""
    facts = registry()
    release = facts["data_release"]
    names = [
        f"{year}_{dataset}{'.publico' if year == 2022 else ''}"
        for dataset in MICRODATA
        for year in facts["years"][dataset]
    ]
    for year, datasets in facts["tracts_datasets"].items():
        names += [f"{year}_tracts_{dataset.lower()}" for dataset in datasets]
    url = facts["download_url"]
    return {name: f"{url}{release}/{name}_{release}.parquet" for name in names}


def last_bytes(url, n):
    head = requests.head(url, allow_redirects=True, timeout=60)
    head.raise_for_status()
    size = int(head.headers["Content-Length"])
    first = max(size - n, 0)
    response = requests.get(
        url, headers={"Range": f"bytes={first}-{size - 1}"}, timeout=60
    )
    response.raise_for_status()
    return response.content


def columns(url):
    end = last_bytes(url, 500_000)
    footer = int.from_bytes(end[-8:-4], "little") + 8
    if footer > len(end):
        end = last_bytes(url, footer)
    with tempfile.TemporaryDirectory() as folder, duckdb.connect() as connection:
        file = Path(folder, "header.parquet")
        file.write_bytes(b"PAR1" + end[-footer:])
        return [
            (name, kind)
            for name, kind, *_ in connection.execute(
                "DESCRIBE SELECT * FROM read_parquet(?)", [file.as_posix()]
            ).fetchall()
        ]


def main():
    found = files()
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(columns, found.values()))
    with OUT.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["file", "column", "type"])
        for name, result in zip(found, results, strict=True):
            writer.writerows((name, *row) for row in result)
    print(f"{len(found)} files, {sum(map(len, results))} columns")


if __name__ == "__main__":
    main()
