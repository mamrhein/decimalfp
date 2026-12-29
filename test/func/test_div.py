#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------------
# Name:        test_div
# Purpose:     Test driver for package 'decimalfp' (precision division)
# ----------------------------------------------------------------------------


"""Test driver for package 'decimalfp' (precision division)."""

import decimal
from decimal import Decimal as StdLibDecimal
from fractions import Fraction

import pytest

from decimalfp._pydecimalfp import MAX_DEC_PRECISION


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
    "rnd_name",
    (
        "ROUND_DOWN",
        "ROUND_UP",
        "ROUND_HALF_EVEN",
        "ROUND_HALF_UP",
        "ROUND_HALF_DOWN",
        "ROUND_CEILING",
        "ROUND_FLOOR",
    ),
)
@pytest.mark.parametrize(
    ("numer", "denom"),
    (("1", "8"), ("-1", "8"), ("1", "3"), ("-2", "3")),
    ids=("1/8", "-1/8", "1/3", "-2/3"),
)
def test_div_rounding_modes(impl, rnd_name, numer, denom):
    rnd = impl.ROUNDING[rnd_name]
    result = impl.Decimal(numer).div(impl.Decimal(denom), 2, rounding=rnd)
    with decimal.localcontext() as ctx:
        ctx.prec = 50
        expected = (StdLibDecimal(numer) / StdLibDecimal(denom)).quantize(
            StdLibDecimal("0.01"), rounding=rnd_name
        )
    assert result.precision == 2
    assert result.as_fraction() == Fraction(expected)


def test_div_round_up_example(impl):
    result = impl.Decimal("1").div(3, 2, impl.ROUNDING.ROUND_UP)
    assert result == impl.Decimal("0.34")
    assert result.precision == 2


def test_div_by_zero(impl):
    with pytest.raises(ZeroDivisionError):
        impl.Decimal("1.5").div(impl.Decimal(0), 2)
    with pytest.raises(ZeroDivisionError):
        impl.Decimal("1.5").div(0, 2)
    with pytest.raises(ZeroDivisionError):
        impl.Decimal("1.5").div(Fraction(0, 1), 2)


@pytest.mark.parametrize(
    "prec",
    ("2", 2.0, Fraction(2, 1)),
    ids=("str", "float", "Fraction"),
)
def test_div_wrong_precision_type(impl, prec):
    with pytest.raises(TypeError):
        impl.Decimal("1").div(3, prec)


@pytest.mark.parametrize("prec", (-1, MAX_DEC_PRECISION + 1), ids=("neg", "max+1"))
def test_div_precision_limits(impl, prec):
    with pytest.raises(ValueError):
        impl.Decimal("1").div(3, prec)


@pytest.mark.parametrize(
    "other",
    ("3", 1 + 2j, None),
    ids=("str", "complex", "None"),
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
