"""Exact scalar comparison bounds and robust CBF residual budgets."""

from fractions import Fraction

from .intervals import parse_rat
from .transcendentals import exp_point_enclosure


def _nonnegative(value: Fraction) -> Fraction:
    q = parse_rat(value)
    if q < 0:
        raise ValueError("bounds, times and residual Lipschitz constants must be nonnegative")
    return q


def gronwall_bound(d0: Fraction, delta: Fraction, Lf: Fraction, tau: Fraction,
                   terms: int = 12) -> Fraction:
    """Upper bound at tau, allowing a signed one-sided comparison rate."""
    d0, delta, tau = map(_nonnegative, (d0, delta, tau))
    Lf = parse_rat(Lf)
    if Lf == 0:
        return d0 + delta * tau
    shift = delta / Lf
    # Factor the shared exponential before choosing its endpoint. In a
    # contracting system d0 + shift may be negative, zero or positive.
    exp_iv, _ = exp_point_enclosure(Lf * tau, terms)
    return ((d0 + shift) * exp_iv).hi - shift


def trajectory_bound(d0: Fraction, delta: Fraction, Lf: Fraction, tau: Fraction,
                     measurement_error: Fraction = Fraction(0), terms: int = 12) -> Fraction:
    """Bound the full hold interval plus sensor error, including decreasing tubes."""
    end = gronwall_bound(d0, delta, Lf, tau, terms)
    return max(parse_rat(d0), end) + _nonnegative(measurement_error)


def verify_cbf_budget(Lx: Fraction, dX: Fraction, Lu: Fraction, dU: Fraction,
                      residual_ref: Fraction) -> bool:
    Lx, dX, Lu, dU = map(_nonnegative, (Lx, dX, Lu, dU))
    return Lx * dX + Lu * dU <= parse_rat(residual_ref)
