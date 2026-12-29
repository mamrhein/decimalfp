# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------------
# Name:        test_div_method
# Purpose:     Test driver for package 'decimalfp' (Decimal.div)
#
# Author:      Michael Amrhein (michael@adrhinum.de)
#
# Copyright:   (c) 2026 Michael Amrhein
# ----------------------------------------------------------------------------
# $Source$
# $Revision$


"""Test driver for package 'decimalfp' (Decimal.div)."""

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


@pytest.mark.parametrize(
    ("value", "divisor"),
    (
        ("1", "3"),
        ("-1", "3"),
        ("17.8", "0.3"),
        ("0.00014", "7"),
        ("2", "7"),
        ("7", "1" + "0" * 100),
        ("12345678901234567890123456789", "98765432109876543210987654321"),
    ),
    ids=(
        "1/3",
        "-1/3",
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
    ),
    ids=("padding", "zero", "exact", "negative"),
)
def test_div_padding_and_zero(impl, value, divisor, prec):
    res = impl.Decimal(value).div(Fraction(divisor), prec)
    assert res.precision == prec
    assert res == Fraction(value) / Fraction(divisor)


def test_div_exact_result_keeps_precision(impl):
    res = impl.Decimal("1").div(3, 5)
    assert str(res) == "0.33333"
    res = impl.Decimal("1").div(3, 5, impl.ROUNDING.ROUND_UP)
    assert str(res) == "0.33334"
    res = impl.Decimal("0").div(3, 5)
    assert str(res) == "0.00000"


def test_div_uses_default_rounding_mode(impl):
    old = impl.get_dflt_rounding_mode()
    try:
        impl.set_dflt_rounding_mode(impl.ROUNDING.ROUND_HALF_UP)
        assert str(impl.Decimal("2").div(3, 2)) == "0.67"
        assert str(impl.Decimal("-2").div(3, 2)) == "-0.67"
    finally:
        impl.set_dflt_rounding_mode(old)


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
    ("value", "divisor", "expected"),
    (
        ("5.2000", Fraction("2.5"), Fraction("2.08")),
        ("1", "3", Fraction(1, 3)),
    ),
    ids=("terminating", "non-terminating"),
)
def test_div_without_precision(impl, value, divisor, expected):
    dec = impl.Decimal(value)
    div = Fraction(divisor) if isinstance(divisor, str) else divisor
    res = dec.div(div)
    assert res == dec / div
    assert res == expected


@pytest.mark.parametrize("divisor", (0, None), ids=("int", "Decimal"))
def test_div_by_zero(impl, divisor):
    if divisor is None:
        divisor = impl.Decimal(0)
    with pytest.raises(ZeroDivisionError):
        impl.Decimal("1").div(divisor, 5)


@pytest.mark.parametrize(
    "precision", ("5", 7.5, Fraction(5, 1)), ids=("str", "float", "Fraction")
)
def test_div_wrong_precision_type(impl, precision):
    with pytest.raises(TypeError):
        impl.Decimal("3.12").div(3, precision)


@pytest.mark.parametrize(
    "precision",
    (-1, MAX_DEC_PRECISION + 1),
    ids=("negative", "max+1"),
)
def test_div_precision_limit_exceeded(impl, precision):
    with pytest.raises(ValueError):
        impl.Decimal("3.12").div(3, precision)


@pytest.mark.parametrize(
    "other", ("0.5", min, 5 + 3j), ids=("str", "function", "complex")
)
def test_div_incompat_operand_type(impl, other):
    with pytest.raises(TypeError):
        impl.Decimal("3.12").div(other, 5)


@pytest.mark.parametrize(
    "other",
    (float("Inf"), StdLibDecimal("Inf"), float("Nan"), StdLibDecimal("Nan")),
    ids=("'inf' (float)", "'inf' (Decimal)", "'nan' (float)", "'nan' (Decimal)"),
)
def test_div_incompat_number(impl, other):
    with pytest.raises(ValueError):
        impl.Decimal("3.12").div(other, 5)
