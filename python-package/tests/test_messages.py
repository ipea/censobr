import io
import json
import re
import sys
import warnings
from pathlib import Path

import pytest
import yaml

from censobr import _messages
from censobr._messages import PYTHON_ONLY, TEXTS, inform, quoted, text_of, warn

HERE = Path(__file__).parent
SIDE = HERE.parent / "helpers" / "python_side.yml"

MARKS = {"file": "'{}'", "val": '"{}"', "arg": "`{}`", "code": "`{}`", "run": "`{}`",
         "pkg": "{}", "url": "<{}>"}  # fmt: skip


def plain(text):
    """An R text without the markup of cli: `{.file {x}}` becomes `'{x}'`."""
    return re.sub(
        r"\{\.(\w+) ((?:[^{}]|\{[^{}]*\})*)\}",
        lambda m: MARKS[m[1]].format(m[2]),
        text,
    )


@pytest.mark.skipif(not SIDE.exists(), reason="only in the repository")
def test_texts_are_those_of_r():
    rules = yaml.safe_load(SIDE.read_text("utf-8"))["messages"]
    messages = json.loads((HERE / "r_messages.json").read_text("utf-8"))
    in_r = {tuple(plain(t) for t in m["text"]) for m in messages if "text" in m}

    not_in_python = {rule["r"] for rule in rules["not_in_python"]}
    assert not_in_python <= {text[0] for text in in_r}, "no longer in the R code"
    in_r = {text for text in in_r if text[0] not in not_in_python}

    for rule in rules["replacements"]:
        assert any(rule["r"] in t for text in in_r for t in text), rule
        in_r = {
            tuple(t.replace(rule["r"], rule["python"]) for t in text) for text in in_r
        }

    # written in R with paste(), so the export only has their code
    pasted = {TEXTS["saving_table"], TEXTS["import_finished"]}
    code = " ".join(m["code"] for m in messages if "code" in m)
    assert '"Saving", i, "microdata."' in code
    assert "Finished saving 2022 controlled-microdata to cache dir at:" in code

    in_python = set(TEXTS.values())
    assert in_r - in_python == set(), "in R, but not in Python"
    assert in_python - in_r == pasted, "in Python, but not in R"


def test_no_text_is_written_twice():
    assert not set(TEXTS) & set(PYTHON_ONLY)


def test_plurals_and_lists():
    assert text_of("files_open", n=1, locked="'a'").startswith(
        "1 file could not be removed because it is still open"
    )
    assert "2 files could not be removed because they are" in text_of(
        "files_open", n=2, locked="'a' and 'b'"
    )
    assert quoted([]) == ""
    assert quoted(["a"]) == "'a'"
    assert quoted(["a", "b"]) == "'a' and 'b'"
    assert quoted(["a", "b", "c"], '"') == '"a", "b", and "c"'
    # braces in a folder name are not taken for a value
    assert text_of("cache_dir", cache_dir="D:/{n}") == (
        "censobr files will be cached at 'D:/{n}'."
    )


@pytest.mark.parametrize(
    "encoding, symbol", [("utf-8", "ℹ"), ("cp1252", "i"), ("ascii", "i")]
)
def test_messages_go_to_stderr_in_any_encoding(monkeypatch, capsys, encoding, symbol):
    stream = io.TextIOWrapper(io.BytesIO(), encoding=encoding)
    monkeypatch.setattr(sys, "stderr", stream)
    inform("info", "cache_dir", cache_dir="D:/censo/São Paulo/日本")
    stream.flush()
    text = stream.buffer.getvalue().decode(encoding)
    assert text.startswith(f"{symbol} censobr files will be cached")
    assert capsys.readouterr().out == ""


def test_no_stderr(monkeypatch):
    monkeypatch.setattr(sys, "stderr", None)
    inform("info", "cache_empty")


def test_warnings_point_to_the_code_of_the_user():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        warn(UserWarning, "warning_1960")
    assert caught[0].filename == __file__
    assert "\ni The data was processed" in str(caught[0].message)
    assert _messages.TEXTS["warning_1960"][0] in str(caught[0].message)
