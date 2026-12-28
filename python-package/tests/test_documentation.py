import sys
from pathlib import Path

import pytest

import censobr
from censobr import _documentation, _download
from censobr._registry import registry

QUIET = {"showProgress": False, "verbose": False}


@pytest.fixture
def urls(monkeypatch):
    """Do not download. Write a file and remember the address."""
    seen = []

    def save(url, unfinished, name, show_progress):
        seen.append(url)
        unfinished.write_bytes(b"x" * 6000)

    monkeypatch.setattr(_download, "_save", save)
    return seen


def test_files(urls):
    base = registry()["download_url"] + "censo_docs/"
    path = censobr.data_dictionary(2010, "Microdata", **QUIET)
    assert urls[-1] == base + "2010_dictionary_microdata.xlsx"
    assert Path(path).is_file()
    assert isinstance(path, str)
    censobr.data_dictionary(2010, "tracts", **QUIET)
    assert urls[-1] == base + "2010_dictionary_tracts.pdf"
    censobr.data_dictionary(2022, "tracts", **QUIET)
    assert urls[-1] == base + "2022_dictionary_tracts.xlsx"
    censobr.questionnaire(2000, "short", **QUIET)
    assert urls[-1] == base + "2000_questionnaire_short.pdf"
    censobr.interview_manual(1960, **QUIET)
    assert urls[-1] == base + "1960_interview_manual.pdf"


@pytest.mark.parametrize(
    "interactive, verbose, opened",
    [(True, True, 1), (True, False, 0), (False, True, 0)],
)
def test_opens_only_for_a_person(urls, monkeypatch, interactive, verbose, opened):
    seen = []
    monkeypatch.setattr(_documentation, "open_file", seen.append)
    monkeypatch.setattr(_documentation, "is_interactive", lambda: interactive)
    censobr.interview_manual(2010, showProgress=False, verbose=verbose)
    assert len(seen) == opened


def test_open_file(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr("webbrowser.open", seen.append)
    _documentation.open_file(tmp_path / "a b.pdf")
    assert seen[0].startswith("file:///")
    assert seen[0].endswith("a%20b.pdf")

    # a computer with no program for it
    def fail(*args, **kwargs):
        raise OSError

    monkeypatch.setattr("subprocess.Popen", fail)
    monkeypatch.setattr("os.startfile", fail, raising=False)
    _documentation.open_file(tmp_path / "a.xlsx")


def test_interactive(monkeypatch):
    monkeypatch.delattr(sys, "ps1", raising=False)
    assert not _documentation.is_interactive()
    monkeypatch.setattr(sys, "ps1", ">>> ", raising=False)
    assert _documentation.is_interactive()


def test_errors():
    with pytest.raises(ValueError, match="Options: microdata and tracts"):
        censobr.data_dictionary(2010)
    with pytest.raises(ValueError, match="described in the 'microdata' dictionary"):
        censobr.data_dictionary(2010, "families")
    with pytest.raises(ValueError, match="only for the years 1970"):
        censobr.data_dictionary(1960, "tracts")
    with pytest.raises(ValueError, match="Options: long and short"):
        censobr.questionnaire(2010)
    with pytest.raises(ValueError, match="for the types: long and short"):
        censobr.questionnaire(2010, "sample")
    with pytest.raises(ValueError, match="Interview manual currently only"):
        censobr.interview_manual(2005)
