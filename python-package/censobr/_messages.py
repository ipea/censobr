"""Texts shown to the user, and how they are shown.

The texts are those of the R package. `tests/test_messages.py` compares them
with `tests/r_messages.json`, and accepts only the differences listed under
`messages` in `helpers/python_side.yml`.

`{name}` is replaced by a value. `{?s}` and `{?it is/they are}` are plurals, as
in the R package cli, and depend on `n`.
"""

from __future__ import annotations

import re
import sys
import warnings

#: Each text is a tuple: the message, then lines with more information
TEXTS: dict[str, tuple[str, ...]] = {
    # input
    "year_not_declared": ("Please declare the `year` of the census.",),
    "arg_not_declared": ("Please declare the `{arg}`.", "Options: {options}."),
    "missing_years": (
        "Data currently available only for the years {years_available}.",
    ),
    "missing_datasets": (
        "Only the following data sets are currently available: {datasets_available}.",
    ),
    "columns_absent": (
        "Column{?s} {absent} not found in this data set.",
        "Use `data_dictionary()` to see the variables available.",
    ),
    "labels_years": (
        "Labels for this data are only available for the years {years_available}",
    ),
    "merge_years": (
        "`merge_households=True` is currently only available for the years "
        "{years_available}.",
    ),
    "merge_needs_columns": (
        "`columns` is required when `merge_households=True`.",
        "Merging household variables into the population microdata produces about "
        "300 columns and can require more than 20 GB of memory. Please use "
        "`columns` to select the variables you need -- they may come from either "
        "the population or the household data set.",
    ),
    "print_tree": (
        "The parameter 'print_tree' can only be True if list_files=True",
    ),
    "no_dictionary": (
        'There is no data dictionary published for "{dataset}" data.',
        'The variables of "{dataset}" are described in the \'microdata\' dictionary, '
        "which you can open with `data_dictionary(year, dataset='microdata')`.",
    ),
    "manual_years": (
        "Interview manual currently only available for the years {years_available}.",
    ),
    "questionnaire_years": (
        "Questionnaire currently only available for the years {years_available}.",
    ),
    "questionnaire_types": (
        "Questionnaire currently only available for the types: {data_sets}.",
    ),
    # cache
    "cache_dir": ("censobr files will be cached at '{cache_dir}'.",),
    "cache_empty": ("No censobr files are cached.",),
    "cache_files": ("Files currently cached:",),
    "removed": ("Removed {removed}.",),
    "not_cached": (
        "Not cached: {not_cached}. Use the exact file name, as listed by "
        "`censobr.censobr_cache()`.",
    ),
    "all_deleted": (
        "All censobr files in the following cache directory have been deleted: "
        "{cache_dir}",
    ),
    "files_open": (
        "{n} file{?s} could not be removed because {?it is/they are} still open in "
        "this Python session: {locked}. Restart Python and run the function again to "
        "delete {?it/them}.",
    ),
    "old_deleted": (
        "Deleted {n} file{?s} ({size}) cached from {previous}: {releases}.",
    ),
    "controlled_kept": (
        "Kept {n} file{?s} of controlled-access microdata, which cannot be "
        "downloaded again: {keep}.",
    ),
    "old_files_open": (
        "{n} file{?s} from a previous data release could not be removed because "
        "{?it is/they are} still open in this Python session. Restart Python and run "
        "`censobr.censobr_cache(delete_file='old')` to delete {?it/them}.",
    ),
    # download
    "read_cached": ("Reading data cached locally.",),
    "overwrite": ("Overwriting data cached locally.",),
    "download_store": ("Downloading data and storing it locally for future use.",),
    "download_no_cache": (
        "Downloading data. Setting 'cache=True' is strongly recommended to speed up "
        "future use. File will be stored locally at: {dir_name}",
    ),
    "not_available": (
        "The file is not available at the source. Please try again later.",
    ),
    "download_failed": (
        "Download failed. Please check your internet connection and try again.",
    ),
    "incomplete": ("The downloaded file is incomplete. Please try again.",),
    "corrupted": (
        "The file cached locally seems to be corrupted, and has been removed. Please "
        "run the function again to download it.",
    ),
    "corrupted_controlled": (
        "The controlled-access file in the censobr cache seems to be corrupted: "
        "'{filename}'. It has not been removed. Please import it again from the zip "
        "file you obtained from IBGE with `censobr.import_microdata22()`.",
    ),
    # reading
    "merging": ("Merging household variables. This can take a moment.",),
    "already_merged": (
        "The population data set of 1980 and 1991 already includes all variables from "
        "the household data set.",
    ),
    "warning_1960": (
        "This version of the 1960 microdata was compiled by censobr from two different "
        "releases elaborated by IBGE.",
        "The data was processed to ensure consistency and new variables were added. "
        "See the documentation.",
    ),
    "warning_public_2022": (
        "You are currently using the public version of the 2022 census microdata, "
        "which includes fewer variables. The complete set of 2022 microdata cannot be "
        "distributed directly by censobr.",
        "IBGE releases the complete data set under controlled access, so they cannot "
        "be downloaded automatically. Please request the data in .csv format at "
        "<https://microdados.ibge.gov.br/>, and then import the zip file once using "
        "the function `censobr.import_microdata22()`.",
        "See <https://ipea.github.io/censobr/articles/microdata_2022.html>.",
    ),
    # 2022 import
    "unzipping": ("Unzipping files to temporary directory",),
    "not_csv": (
        "Please make sure to download from IBGE the zip file with the data saved in "
        "`.csv` format.",
    ),
    "saving_table": ("Saving {table} microdata.",),
    "import_finished": (
        "Finished saving 2022 controlled-microdata to cache dir at: {cache_dir}",
    ),
}

#: Texts for situations that do not exist in R
PYTHON_ONLY: dict[str, tuple[str, ...]] = {
    "old_not_deleted": (
        "The cache directory has {n} file{?s} ({size}) from {previous}: {releases}.",
        "They were not deleted, because you chose this directory and the R package may "
        "be using them. To delete them, run "
        "`censobr.censobr_cache(delete_file='old')`.",
    ),
    "public_2022_from_r": (
        "If you imported these data with the R package, use "
        "`censobr.set_censobr_cache_dir()` to choose the folder where R keeps them.",
    ),
    "public_2022_old_import": (
        "You imported these data for an older data release, which this version of "
        "censobr does not use: {files}. Please import them again.",
    ),
    "controlled_data": (
        "Using the controlled-access microdata of 2022. If you show rows in a "
        "notebook, they are saved in the notebook file.",
    ),
    "file_in_use": (
        "The new copy of '{filename}' could not be saved, because another program is "
        "using the old one. Close that program and try again.",
    ),
    "no_zip": ("There is no file at '{zip_path}'.",),
    "not_zip": (
        "'{zip_path}' is not a zip file, or it is damaged. Please use the zip file "
        "you received from IBGE.",
    ),
    "table_absent": (
        "The zip file has no csv file for these tables: {tables}.",
        "Please use the original zip file you received from IBGE.",
    ),
    "csv_error": (
        "The csv files of the {dataset} data could not be read ({where}).",
        "The values are not shown, because these data are confidential.",
    ),
    "connection_busy": (
        "DuckDB's default connection is busy, so censobr cannot read the data.",
        "If you ran `duckdb.execute()`, read its remaining rows first, for example "
        "with `duckdb.fetchall()`.",
        "If your code uses several threads, call censobr in one of them only, and give "
        "each of the others its own `duckdb.cursor()`.",
    ),
    "temp_folder": (
        "censobr did not open the controlled-access data, because DuckDB is already "
        "writing temporary files to '{folder}', and copies of the data could be left "
        "there.",
        "Please restart Python and open these data before running other queries.",
    ),
}

SYMBOLS = {"plain": "", "info": "ℹ ", "success": "✔ ", "warning": "! ", "danger": "✖ "}
PLAIN_SYMBOLS = {
    "plain": "", "info": "i ", "success": "v ", "warning": "! ", "danger": "x "
}  # fmt: skip


def quoted(names, mark: str = "'") -> str:
    """`'a', 'b', and 'c'`, as cli writes lists."""
    names = [f"{mark}{name}{mark}" for name in names]
    if len(names) < 2:
        return "".join(names)
    if len(names) == 2:
        return " and ".join(names)
    return ", ".join(names[:-1]) + f", and {names[-1]}"


def _fill(text: str, values: dict) -> str:
    def plural(match):
        one, _, many = match[1].rpartition("/")
        return one if values["n"] == 1 else many

    text = re.sub(r"\{\?([^}]*)\}", plural, text)
    # one pass, so that braces inside a value (a folder name) are left alone
    return re.sub(r"\{(\w+)\}", lambda m: str(values[m[1]]), text)


def text_of(key: str, **values) -> str:
    """The whole text, with one line for each piece of information."""
    lines = TEXTS.get(key) or PYTHON_ONLY[key]
    return "\ni ".join(_fill(line, values) for line in lines)


def show(line: str) -> None:
    """Write one line to stderr, so that messages never mix with results."""
    stream = sys.stderr
    if stream is None:  # e.g. pythonw on Windows
        return
    encoding = getattr(stream, "encoding", None) or "utf-8"
    print(line.encode(encoding, "replace").decode(encoding), file=stream)


def inform(kind: str, key: str, **values) -> None:
    """Show a message. `kind` is one of the names in `SYMBOLS`."""
    encoding = getattr(sys.stderr, "encoding", None) or "utf-8"
    try:
        SYMBOLS[kind].encode(encoding)
        symbols = SYMBOLS
    except UnicodeEncodeError:
        symbols = PLAIN_SYMBOLS
    show(f"{symbols[kind]}{text_of(key, **values)}")


def warn(category: type[Warning], *keys: str, **values) -> None:
    """Warn at the line where the user called censobr. Several texts are joined."""
    level, frame = 1, sys._getframe()
    while frame and frame.f_globals.get("__name__", "").split(".")[0] == "censobr":
        frame, level = frame.f_back, level + 1
    text = "\ni ".join(text_of(key, **values) for key in keys)
    warnings.warn(text, category, stacklevel=level)
