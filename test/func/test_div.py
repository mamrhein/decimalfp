#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------------
# Name:        test_div
# Purpose:     Test driver for package 'decimalfp' (precision division)
# ----------------------------------------------------------------------------


"""Test driver for package 'decimalfp' (precision division)."""

from decimal import Decimal as StdLibDecimal
from decimal import localcontext
from fractions import Fraction

import pytest

from decimalfp._pydecimalfp import MAX_DEC_PRECISION


def _expected_quantized(value, divisor, prec, rounding):
    quot = Fraction(value) / Fraction(divisor)
    with localcontext() as ctx:
        ctx.prec = 500
        sd = StdLibDecimal(quot.numerator) / StdLibDecimal(quot.denominator)
        quant = StdLibDecimal(1).scaleb(-prec)
        return Fraction(sd.quantize(quant, rounding=rounding))


class RatioOnly:
    """Non-numeric object supporting only `as_integer_ratio`."""

    def __init__(self, num, den):
        self.num = num
        self.den = den

    def as_integer_ratio(self):
        return self.num, self.den


@pytest.mark.parametrize(
    ("numer", "denom", "prec", "expected"),
    (
        ("1", "3", 4, "0.3333"),
        ("1", "3", 0, "0"),
        ("2", "3", 0, "1"),
        ("1", "8", 2, "0.12"),
        ("-1", "8", 2, "-0.12"),
        ("5.2000", "2.5", 3, "2.080"),
        ("10", "4", 2, "2.50"),
        ("0", "7", 3, "0.000"),
    ),
    ids=(
        "one-third",
        "one-third-to-int",
        "two-thirds-to-int",
        "one-eighth",
        "neg-one-eighth",
        "exact-already",
        "ten-fourths",
        "zero",
    ),
)
def test_div_default_rounding(impl, numer, denom, prec, expected):
    result = impl.Decimal(numer).div(impl.Decimal(denom), prec)
    assert isinstance(result, impl.Decimal)
    assert result.precision == prec
    assert result == impl.Decimal(expected)


@pytest.mark.parametrize(
    ("value", "divisor"),
    (
        ("1", "3"),
        ("-1", "3"),
        ("1", "-8"),
        ("17.8", "0.3"),
        ("0.00014", "7"),
        ("2", "7"),
        ("7", "1" + "0" * 100),
        ("12345678901234567890123456789", "98765432109876543210987654321"),
    ),
    ids=(
        "1/3",
        "-1/3",
        "1/-8",
        "17.8/0.3",
        "0.00014/7",
        "2/7",
        "tiny",
        "large",
    ),
)
@pytest.mark.parametrize("prec", (0, 1, 5, 18, 19, 37))
def test_div_with_precision_and_rounding(impl, rnd, value, divisor, prec):
    res = impl.Decimal(value).div(Fraction(divisor), prec, rnd)
    assert isinstance(res, impl.Decimal)
    assert res.precision == prec
    assert Fraction(str(res)) == _expected_quantized(
        value, divisor, prec, rnd.name
    )


@pytest.mark.parametrize(
    ("value", "divisor", "prec"),
    (
        ("1", "2", 5),
        ("0", "3", 5),
        ("5.2000", "2.5", 2),
        ("-7.5", "2.5", 3),
        ("1", "-3", 5),
    ),
    ids=("padding", "zero", "exact", "negative", "negative-divisor"),
)
def test_div_padding_and_zero(impl, value, divisor, prec):
    res = impl.Decimal(value).div(Fraction(divisor), prec)
    assert res.precision == prec
    rounding = impl.get_dflt_rounding_mode().name
    expected = _expected_quantized(value, divisor, prec, rounding)
    assert res == impl.Decimal(expected)


def test_div_exact_result_keeps_precision(impl):
    res = impl.Decimal("1").div(3, 5)
    assert str(res) == "0.33333"
    res = impl.Decimal("1").div(3, 5, impl.ROUNDING.ROUND_UP)
    assert str(res) == "0.33334"
    res = impl.Decimal("0").div(3, 5)
    assert str(res) == "0.00000"


def test_div_round_up_example(impl):
    result = impl.Decimal("1").div(3, 2, impl.ROUNDING.ROUND_UP)
    assert result == impl.Decimal("0.34")
    assert result.precision == 2


@pytest.mark.parametrize(
    ("value", "expected"),
    (
        ("93918583537701628072597", "408341667555224469880.86"),
        ("-93918583537701628072597", "-408341667555224469880.86"),
    ),
    ids=("positive", "negative"),
)
def test_div_round_05up_large(impl, value, expected):
    res = impl.Decimal(value).div(
        Fraction(230), 2, impl.ROUNDING.ROUND_05UP
    )
    assert str(res) == expected


@pytest.mark.parametrize(
    "prec", (0, 1, 19, 20, 37, 100, MAX_DEC_PRECISION)
)
def test_div_zero_precision_and_format(impl, prec):
    res = impl.Decimal("0").div(3, prec)
    assert res.precision == prec
    assert res.as_tuple() == (0, 0, 0)
    if prec == 0:
        assert str(res) == "0"
        assert repr(res) == "Decimal(0)"
    else:
        assert str(res) == "0." + "0" * prec
        assert repr(res) == f"Decimal(0, {prec})"


def test_div_large_dynamic_value(impl):
    value = (
        "549958935318825221572874096110269891851289949064088889112470555662"
        "6094487422931e53"
    )
    divisor = -45.842116917810415
    res = impl.Decimal(value).div(
        divisor, 10, impl.ROUNDING.ROUND_HALF_UP
    )
    expected = _expected_quantized(
        value, Fraction(divisor), 10, "ROUND_HALF_UP"
    )
    assert res.as_fraction() == expected
    assert Fraction(str(res)) == expected


def test_div_tuple_normalization(impl):
    divisor = Fraction(-121, 10**19)
    res = impl.Decimal("-41343").div(
        divisor, 17, impl.ROUNDING.ROUND_UP
    )
    expected = _expected_quantized(
        "-41343", divisor, 17, "ROUND_UP"
    )
    assert str(res) == "3416776859504132231404.95867768595041323"
    assert res.as_tuple() == (
        1,
        341677685950413223140495867768595041323,
        -17,
    )
    assert res.as_fraction() == expected


def test_div_uses_default_rounding_mode(impl):
    old = impl.get_dflt_rounding_mode()
    try:
        impl.set_dflt_rounding_mode(impl.ROUNDING.ROUND_HALF_UP)
        assert str(impl.Decimal("1").div(8, 2)) == "0.13"
        assert str(impl.Decimal("-1").div(8, 2)) == "-0.13"
        impl.set_dflt_rounding_mode(impl.ROUNDING.ROUND_UP)
        assert str(impl.Decimal("1").div(3, 2)) == "0.34"
    finally:
        impl.set_dflt_rounding_mode(old)


@pytest.mark.parametrize(
    "other",
    (3, Fraction(1, 3), 0.5, StdLibDecimal("0.3"), "decimal"),
    ids=("int", "Fraction", "float", "StdLibDecimal", "Decimal"),
)
def test_div_mixed_types(impl, other):
    numer = impl.Decimal("1.0")
    if other == "decimal":
        other = impl.Decimal("0.3")
    result = numer.div(other, 4)
    expected = impl.Decimal(Fraction(numer) / Fraction(other), 4)
    assert result == expected
    assert result.precision == 4


@pytest.mark.parametrize(
    ("divisor", "prec", "expected"),
    (
        (2, 2, "0.50"),
        (0.25, 2, "4.00"),
        (Fraction(1, 3), 5, "3.00000"),
        (StdLibDecimal("0.3"), 5, "3.33333"),
    ),
    ids=("int", "float", "Fraction", "StdLibDecimal"),
)
def test_div_mixed_operand_types(impl, divisor, prec, expected):
    res = impl.Decimal("1").div(divisor, prec)
    assert isinstance(res, impl.Decimal)
    assert str(res) == expected


@pytest.mark.parametrize(
    ("ratio", "prec", "expected"),
    (
        ((1, 2), 2, "2.00"),
        ((1, 3), 5, "3.00000"),
        ((2, 3), 5, "1.50000"),
    ),
    ids=("exact", "non-terminating", "non-unit-numerator"),
)
def test_div_as_integer_ratio_operand(impl, ratio, prec, expected):
    result = impl.Decimal("1").div(RatioOnly(*ratio), prec)
    assert isinstance(result, impl.Decimal)
    assert result.precision == prec
    assert str(result) == expected


def test_div_as_integer_ratio_instance_attribute(impl):
    class RatioAttribute:
        def __init__(self):
            self.as_integer_ratio = lambda: (6, 7)

    result = impl.Decimal("1").div(RatioAttribute(), 5)
    assert isinstance(result, impl.Decimal)
    assert str(result) == "1.16667"


def test_div_invalid_as_integer_ratio_return(impl):
    class BadRatio:
        def as_integer_ratio(self):
            return "1", "3"

    with pytest.raises(TypeError):
        impl.Decimal("1").div(BadRatio(), 5)


def test_div_by_zero(impl):
    with pytest.raises(ZeroDivisionError):
        impl.Decimal("1.5").div(impl.Decimal(0), 2)
    with pytest.raises(ZeroDivisionError):
        impl.Decimal("1.5").div(0, 2)
    with pytest.raises(ZeroDivisionError):
        impl.Decimal("1.5").div(Fraction(0, 1), 2)
    with pytest.raises(ZeroDivisionError):
        impl.Decimal("1.5").div(RatioOnly(0, 1), 2)


@pytest.mark.parametrize(
    "prec",
    ("2", 2.0, Fraction(2, 1)),
    ids=("str", "float", "Fraction"),
)
def test_div_wrong_precision_type(impl, prec):
    with pytest.raises(TypeError):
        impl.Decimal("1").div(3, prec)


@pytest.mark.parametrize(
    "prec",
    (-1, MAX_DEC_PRECISION + 1, 10**100, -(10**100)),
    ids=("neg", "max+1", "huge-pos", "huge-neg"),
)
def test_div_precision_limits(impl, prec):
    with pytest.raises(ValueError):
        impl.Decimal("1").div(3, prec)


@pytest.mark.parametrize(
    "other",
    ("0.5", min, 5 + 3j, None),
    ids=("str", "function", "complex", "None"),
)
def test_div_incompat_operand(impl, other):
    with pytest.raises(TypeError):
        impl.Decimal("1").div(other, 2)


@pytest.mark.parametrize(
    "other",
    (float("Inf"), StdLibDecimal("Inf"), float("Nan"), StdLibDecimal("NaN")),
    ids=("inf-float", "inf-decimal", "nan-float", "nan-decimal"),
)
def test_div_incompat_number(impl, other):
    with pytest.raises(ValueError):
        impl.Decimal("1").div(other, 2)


@pytest.mark.parametrize(
    "divisor", (2, 3), ids=("terminating", "non-terminating")
)
def test_div_invalid_rounding(impl, divisor):
    with pytest.raises(TypeError):
        impl.Decimal("1").div(divisor, 2, "ROUND_UP")
