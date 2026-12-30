#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test driver for package 'decimalfp' (fused multiply-add)."""

from fractions import Fraction

import pytest


@pytest.mark.parametrize(
    ("a", "b", "c"),
    (
        ("1.5", "2.5", "0.25"),
        ("-3.75", "0.4", "1.5003"),
        ("0", "123.456", "-0.0001"),
        (".".join(("9" * 40, "5")), ".".join(("8" * 35, "25")), "-7.125"),
    ),
    ids=("compact", "negative", "zero", "large"),
)
def test_fma_matches_exact_result(impl, a, b, c):
    dec = impl.Decimal(a)
    res = dec.fma(impl.Decimal(b), impl.Decimal(c))
    expected = dec * impl.Decimal(b) + impl.Decimal(c)
    assert res == expected
    assert Fraction(res) == Fraction(a) * Fraction(b) + Fraction(c)
    assert type(res) is type(expected)
    if hasattr(res, "precision"):
        assert res.precision == expected.precision


def test_fma_mixed_operands(impl):
    assert impl.Decimal("2").fma(3, 4) == 10
    assert impl.Decimal("1.5").fma(Fraction(1, 4), impl.Decimal("0.25")) == impl.Decimal(
        "0.625"
    )
    assert impl.Decimal("1").fma(impl.Decimal("1"), Fraction(1, 3)) == Fraction(4, 3)


def test_fma_keyword_args(impl):
    dec = impl.Decimal("2.5")
    res = dec.fma(other=impl.Decimal("4"), third=impl.Decimal("-0.5"))
    assert res == impl.Decimal("9.5")


def test_fma_rejects_invalid_operand(impl):
    with pytest.raises(TypeError):
        impl.Decimal("1").fma("not a number", 1)
