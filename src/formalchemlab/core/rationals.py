"""Canonical rational codec for both contract generations."""

from decimal import Decimal
from fractions import Fraction
from math import gcd
from typing import TypeAlias

Scalar: TypeAlias = Fraction | int | str | dict


def parse_rat(val) -> Fraction:
    """Accept exact scalars and decimal text, never implicit binary floats."""
    if isinstance(val, Fraction):
        return val
    if isinstance(val, dict):
        return obj_to_rat(val)
    if type(val) not in (int, str):
        raise TypeError("expected an integer, numeric string, rational object or Fraction")
    return Fraction(val)


def canonical_rat(q) -> dict:
    q = parse_rat(q)
    return {"num": q.numerator, "den": q.denominator}


def obj_to_rat(d) -> Fraction:
    if not isinstance(d, dict) or d.keys() != {"num", "den"}:
        raise ValueError("expected exactly num and den")
    n, m = d["num"], d["den"]
    if type(n) is not int or type(m) is not int or m < 1 or gcd(n, m) != 1:
        raise ValueError("expected a reduced integer pair with positive denominator")
    return Fraction(n, m)


def format_rat(q: Scalar) -> str:
    q = parse_rat(q)
    # Exact integer conversion also works beyond the interpreter's str(int) limit.
    num = str(Decimal(q.numerator))
    return num if q.denominator == 1 else f"{num}/{Decimal(q.denominator)}"


