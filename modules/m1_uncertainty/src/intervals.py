"""Closed rational intervals. All scalar inputs must be exact."""

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from math import ceil, floor
from typing import TypeAlias

Scalar: TypeAlias = Fraction | int | str


def parse_rat(value: Scalar) -> Fraction:
    """Parse decimal, scientific or rational text without binary rounding."""
    if isinstance(value, Fraction):
        return value
    if type(value) not in (str, int):
        raise TypeError("expected Fraction, integer or numeric string")
    return Fraction(value)


def format_rat(q: Scalar) -> str:
    q = parse_rat(q)
    # Exact integer conversion also works beyond the interpreter's str(int) limit.
    num = str(Decimal(q.numerator))
    return num if q.denominator == 1 else f"{num}/{Decimal(q.denominator)}"


@dataclass(frozen=True, slots=True)
class Interval:
    lo: Fraction
    hi: Fraction

    def __post_init__(self) -> None:
        object.__setattr__(self, "lo", parse_rat(self.lo))
        object.__setattr__(self, "hi", parse_rat(self.hi))
        if self.lo > self.hi:
            raise ValueError("lower endpoint exceeds upper endpoint")

    @classmethod
    def point(cls, value: Scalar) -> "Interval":
        q = parse_rat(value)
        return cls(q, q)

    def __neg__(self):
        return Interval(-self.hi, -self.lo)

    def __add__(self, other):
        other = _interval(other)
        return Interval(self.lo + other.lo, self.hi + other.hi)

    __radd__ = __add__

    def __sub__(self, other):
        return self + (-_interval(other))

    def __rsub__(self, other):
        return -self + other

    def __mul__(self, other):
        other = _interval(other)
        products = (self.lo * other.lo, self.lo * other.hi,
                    self.hi * other.lo, self.hi * other.hi)
        return Interval(min(products), max(products))

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = _interval(other)
        if other.contains(0):
            raise ZeroDivisionError("divisor interval contains zero")
        return self * Interval(1 / other.hi, 1 / other.lo)

    def __rtruediv__(self, other):
        return _interval(other) / self

    def pow_int(self, n: int) -> "Interval":
        if type(n) is not int:
            raise TypeError("expected an integer exponent")
        if n < 0:
            return 1 / self.pow_int(-n)
        if n == 0:
            return Interval.point(1)
        a, b = self.lo ** n, self.hi ** n
        lo = Fraction(0) if n % 2 == 0 and self.contains(0) else min(a, b)
        return Interval(lo, max(a, b))

    __pow__ = pow_int

    def contains(self, value: "Interval | Scalar") -> bool:
        other = _interval(value)
        return self.lo <= other.lo and other.hi <= self.hi

    __contains__ = contains

    def is_disjoint(self, other: "Interval") -> bool:
        return self.hi < other.lo or other.hi < self.lo

    def intersect(self, other: "Interval") -> "Interval | None":
        if self.is_disjoint(other):
            return None
        return Interval(max(self.lo, other.lo), min(self.hi, other.hi))

    def hull(self, other: "Interval") -> "Interval":
        return Interval(min(self.lo, other.lo), max(self.hi, other.hi))

    def width(self) -> Fraction:
        return self.hi - self.lo

    def midpoint(self) -> Fraction:
        return (self.lo + self.hi) / 2


def _interval(value: Interval | Scalar) -> Interval:
    return value if isinstance(value, Interval) else Interval.point(value)


def outward_round(iv: Interval, max_den: int) -> Interval:
    """Round outwards on a fixed grid, preserving already compact endpoints."""
    if type(max_den) is not int or max_den < 1:
        raise ValueError("max_den must be a positive integer")
    lo = iv.lo if iv.lo.denominator <= max_den else Fraction(floor(iv.lo * max_den), max_den)
    hi = iv.hi if iv.hi.denominator <= max_den else Fraction(ceil(iv.hi * max_den), max_den)
    return Interval(lo, hi)
