import numpy
import pytest

from censobr._checks import (
    check_available,
    check_bool,
    check_text,
    check_texts,
    check_year,
)


@pytest.mark.parametrize("year", [2010, 2010.0, numpy.int64(2010), numpy.float32(2010)])
def test_year(year):
    assert check_year(year) == 2010
    check_available(check_year(year), "population")


def test_bad_year():
    with pytest.raises(ValueError, match="Please declare the `year`"):
        check_year(None)
    for bad in ("2010", True, [2010], numpy.bool_(True)):
        with pytest.raises(TypeError, match="`year` must be a number"):
            check_year(bad)
    for absent in (2011, 2010.5, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="only for the years 2000 2022"):
            check_available(check_year(absent), "families")


def test_bool():
    check_bool("cache", True)
    check_bool("cache", numpy.bool_(False))
    for bad in (None, 1, "yes"):
        with pytest.raises(TypeError, match="`cache` must be True or False"):
            check_bool("cache", bad)


def test_texts():
    assert check_texts("columns", None) is None
    assert check_texts("columns", "V0601") == ["V0601"]
    assert check_texts("columns", ("a", "b")) == ["a", "b"]
    assert check_texts("columns", numpy.array(["a", "b"])) == ["a", "b"]
    for bad in (1, [1], ["a", None], {"a": 1}, b"a"):
        with pytest.raises(TypeError, match="`columns` must be"):
            check_texts("columns", bad)
    with pytest.raises(TypeError, match="`dataset` must be a text"):
        check_text("dataset", 1)
