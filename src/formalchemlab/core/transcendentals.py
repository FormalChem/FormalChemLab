"""Rational enclosures with replayable range reduction witnesses."""

from fractions import Fraction
from functools import lru_cache

from .intervals import Interval, parse_rat


def _check_degree(terms: int) -> None:
    if type(terms) is not int or terms < 0:
        raise ValueError("terms must be a nonnegative integer")


def exp_point_enclosure(x: Fraction, terms: int = 12) -> tuple[Interval, dict]:
    """Enclose exp(x). The witness records the inclusive Taylor degree."""
    _check_degree(terms)
    r, k = parse_rat(x), 0
    while abs(r) > Fraction(1, 2):
        r /= 2
        k += 1
    # Each extra order cuts the remainder by at least two on this domain.
    n = terms + k
    partial = term = Fraction(1)
    for j in range(1, n + 1):
        term *= r / j
        partial += term
    error = 2 * abs(term * r) / (n + 1)
    reduced = Interval(partial - error, partial + error)
    result = reduced
    for _ in range(k):
        result = result.pow_int(2)
    return result, {"k": k, "r": r, "terms": n, "r_iv": reduced}


def _endpoints(iv, terms, point):
    lower, left = point(iv.lo, terms)
    upper, right = (lower, left.copy()) if iv.lo == iv.hi else point(iv.hi, terms)
    return Interval(lower.lo, upper.hi), {"lo": left, "hi": right}


def exp_interval(iv: Interval, terms: int = 12) -> tuple[Interval, dict]:
    return _endpoints(iv, terms, exp_point_enclosure)


def _twice_atanh(z: Fraction, terms: int) -> Interval:
    """Use a positive geometric majorant for the terms after degree 2n+1."""
    z2 = z * z
    power = 2 * z
    partial = Fraction(0)
    for j in range(terms + 1):
        partial += power / (2 * j + 1)
        power *= z2
    return Interval(partial, partial + power / ((2 * terms + 3) * (1 - z2)))


@lru_cache(maxsize=16, typed=True)
def ln2_enclosure(terms: int = 20) -> Interval:
    _check_degree(terms)
    return _twice_atanh(Fraction(1, 3), terms)


def ln_point_enclosure(x: Fraction, terms: int = 16) -> tuple[Interval, dict]:
    x = parse_rat(x)
    if x <= 0:
        raise ValueError("ln requires a positive argument")
    _check_degree(terms)
    m = x.numerator.bit_length() - x.denominator.bit_length()
    s = x / Fraction(2) ** m
    if s < 1:
        m -= 1
        s *= 2
    z = (s - 1) / (s + 1)
    reduced = _twice_atanh(z, terms)
    ln2 = ln2_enclosure(max(20, terms))
    return m * ln2 + reduced, {
        "m": m, "s": s, "z": z, "terms": terms, "s_iv": reduced, "ln2_iv": ln2,
    }


def ln_interval(iv: Interval, terms: int = 16) -> tuple[Interval, dict]:
    if iv.lo <= 0:
        raise ValueError("ln requires a strictly positive interval")
    return _endpoints(iv, terms, ln_point_enclosure)


exp_enclosure = exp_interval
log_enclosure = ln_interval
