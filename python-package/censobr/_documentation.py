"""Data dictionaries, questionnaires and interview manuals."""

from __future__ import annotations

import os
import subprocess
import sys
import webbrowser
from pathlib import Path

from ._checks import check_available, check_bool, check_text, check_year
from ._download import download_file
from ._messages import quoted, text_of
from ._registry import registry

DICTIONARIES = ("microdata", "tracts")
#: Their variables are described in the dictionary of the microdata
NO_DICTIONARY = ("families", "mortality", "emigration", "population", "households")
QUESTIONNAIRES = ("long", "short")


def is_interactive() -> bool:
    """Is a person typing? True in the Python console, IPython and Jupyter."""
    return hasattr(sys, "ps1") or bool(sys.flags.interactive)


def open_file(file: Path) -> None:
    """Open a file with the program of the user. The path is returned anyway,
    so a computer without such a program, e.g. a server, is not an error."""
    try:
        if file.suffix == ".pdf":
            webbrowser.open(file.as_uri())
        elif sys.platform == "win32":
            os.startfile(file)
        else:
            command = "open" if sys.platform == "darwin" else "xdg-open"
            subprocess.Popen(
                [command, file], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
    except OSError:
        pass


def _get(name: str, showProgress, cache, verbose) -> str:
    facts = registry()
    # these files have a release of their own, which does not change with the data
    url = f"{facts['download_url']}{facts['docs_release']}/{name}"
    file = download_file(url, showProgress, cache, verbose)
    if verbose and is_interactive():
        open_file(file)
    return file.as_posix()


def data_dictionary(year, dataset, showProgress, cache, verbose) -> str:
    year = check_year(year)
    check_bool("verbose", verbose)
    if dataset is None:
        options = quoted(DICTIONARIES, "")
        raise ValueError(text_of("arg_not_declared", arg="dataset", options=options))
    check_text("dataset", dataset)
    dataset = dataset.lower()
    if dataset in NO_DICTIONARY:
        raise ValueError(text_of("no_dictionary", dataset=dataset))
    if dataset not in DICTIONARIES:
        available = ", ".join(DICTIONARIES)
        raise ValueError(text_of("missing_datasets", datasets_available=available))
    check_available(year, f"dictionary_{dataset}")

    is_pdf = dataset == "tracts" and year != 2022
    name = f"{year}_dictionary_{dataset}.{'pdf' if is_pdf else 'xlsx'}"
    return _get(name, showProgress, cache, verbose)


def questionnaire(year, type, showProgress, cache, verbose) -> str:
    year = check_year(year)
    check_bool("verbose", verbose)
    check_available(year, "questionnaire", "questionnaire_years")
    options = quoted(QUESTIONNAIRES, "")
    if type is None:
        raise ValueError(text_of("arg_not_declared", arg="type", options=options))
    check_text("type", type)
    if type not in QUESTIONNAIRES:
        raise ValueError(text_of("questionnaire_types", data_sets=options))
    return _get(f"{year}_questionnaire_{type}.pdf", showProgress, cache, verbose)


def interview_manual(year, showProgress, cache, verbose) -> str:
    year = check_year(year)
    check_bool("verbose", verbose)
    check_available(year, "interview_manual", "manual_years")
    return _get(f"{year}_interview_manual.pdf", showProgress, cache, verbose)
