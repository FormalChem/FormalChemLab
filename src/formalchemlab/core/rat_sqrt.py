"""Rational square-root enclosures and fixed-sample empirical Bernstein bounds."""

from fractions import Fraction
from math import isqrt

from .transcendentals import ln_interval
from .intervals import Interval, outward_round, parse_rat


def sqrt_interval(x: Fraction, precision_bits: int = 64) -> Interval:
    """Enclose sqrt(x) on a dyadic grid, with extra bits for small arguments."""
    x = parse_rat(x)
    if x < 0:
        raise ValueError("square root requires a nonnegative argument")
    if type(precision_bits) is not int or precision_bits < 0:
        raise ValueError("precision_bits must be a nonnegative integer")
    if not x:
        return Interval.point(0)

    num, den = x.numerator, x.denominator
    extra = max(0, (den.bit_length() - num.bit_length() + 1) // 2)
    scale = 1 << (precision_bits + extra)
    # Taking the floor before isqrt preserves the floor of the square root.
    root = isqrt((num * scale * scale) // den)
    lo = Fraction(root, scale)
    hi = lo if lo * lo == x else Fraction(root + 1, scale)
    if not (lo >= 0 and lo * lo <= x <= hi * hi):
        raise ValueError(f"invalid rational square-root enclosure [{lo}, {hi}] for {x}")
    return Interval(lo, hi)


def sqrt_upper(x: Fraction) -> Fraction:
    return sqrt_interval(x).hi


def empirical_bernstein_halfwidth(
    samples: list[Fraction], value_range: Fraction, alpha: Fraction, two_sided: bool = True
) -> dict:
    """Maurer and Pontil (2009), fixed n, with a known population range width."""
    n = len(samples)
    value_range, alpha = parse_rat(value_range), parse_rat(alpha)
    if n < 2 or value_range <= 0 or not 0 < alpha < 1:
        raise ValueError("require n >= 2, a positive range and 0 < alpha < 1")
    if type(two_sided) is not bool:
        raise TypeError("two_sided must be a boolean")
    values = [parse_rat(y) for y in samples]
    low, high = min(values), max(values)
    if high - low > value_range:
        raise ValueError("sample spread exceeds the declared population range")
    mean = sum(values) / n
    variance = sum((y - mean) ** 2 for y in values) / (n - 1)
    alpha_eff = alpha / 2 if two_sided else alpha
    log_iv, _ = ln_interval(Interval.point(2 / alpha_eff))
    root = sqrt_upper(2 * variance * log_iv.hi / n)
    width = root + 7 * value_range * log_iv.hi / (3 * (n - 1))
    return {
        "halfwidth": outward_round(Interval.point(width), 1 << 64).hi,
        "mean": mean,
        "variance": variance,
        "sample_min": low,
        "sample_max": high,
        "half_range_spread": (high - low) / 2,
        "n": n,
        "alpha": alpha,
        "alpha_eff": alpha_eff,
        "two_sided": two_sided,
        "confidence": 1 - alpha,
    }
