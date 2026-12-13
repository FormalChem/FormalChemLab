"""Exact projection onto one barrier half-space intersected with a certified box."""

from collections import defaultdict
from fractions import Fraction
from typing import NamedTuple

from . import dot_q, to_rat as q


class KKTWitness(NamedTuple):
    u_star: tuple[Fraction, ...]
    lam: Fraction
    mu_lo: tuple[Fraction, ...]
    mu_hi: tuple[Fraction, ...]
    qp_weights: tuple[Fraction, ...]


def _clip(x, lo, hi):
    return min(hi, max(lo, x))


def _farkas(barrier_id, phi, b):
    if not isinstance(barrier_id, str) or not barrier_id.strip():
        raise ValueError("infeasible barrier must be named")
    return dict(barrier_id=barrier_id, phi_max=phi, b_rob=b, deficit=b - phi)


def solve_1d_box_cbf(u_nom, u_min, u_max, a, b_rob, *, barrier_id):
    """Return the minimizing Fraction or a named Farkas witness."""
    u, lo, hi, a, b = map(q, (u_nom, u_min, u_max, a, b_rob))
    if lo > hi:
        raise ValueError("inverted certified box")
    phi = max(a * lo, a * hi)
    if phi < b:
        return _farkas(barrier_id, phi, b)
    if a > 0:
        lo = max(lo, b / a)
    elif a < 0:
        hi = min(hi, b / a)
    return _clip(u, lo, hi)


def _vectors(*vectors):
    result = [tuple(map(q, v)) for v in vectors]
    if not result[0] or any(len(v) != len(result[0]) for v in result):
        raise ValueError("expected equal nonempty vector dimensions")
    return result


def support(a_vec, u_min, u_max):
    a, lo, hi = _vectors(a_vec, u_min, u_max)
    if any(l > h for l, h in zip(lo, hi)):
        raise ValueError("inverted certified box")
    return sum(max(c*l, c*h) for c, l, h in zip(a, lo, hi))


def verify_kkt(u_nom, u_min, u_max, a_vec, b_rob, witness):
    """Check the supplied primal and dual solution independently of the sweep."""
    x, lo, hi, a, u, ml, mh, w = _vectors(
        u_nom, u_min, u_max, a_vec, witness.u_star, witness.mu_lo, witness.mu_hi,
        witness.qp_weights)
    lam = q(witness.lam)
    slack = dot_q(a, u) - q(b_rob)
    if lam < 0 or slack < 0 or lam * slack:
        raise ValueError("KKT half-space feasibility or complementarity")
    for v, l, h, c, y, p, r, weight in zip(x, lo, hi, a, u, ml, mh, w):
        if weight <= 0 or not l <= y <= h or min(p, r) < 0:
            raise ValueError("KKT weight, box or dual feasibility")
        if weight * (y - v) - lam * c - p + r or p * (y - l) or r * (h - y):
            raise ValueError("KKT stationarity or box complementarity")


def _multiplier(rows, b):
    # Each coordinate contributes slope a^2/w only between its two breakpoints.
    # Sum simultaneous slope changes before advancing to the next interval.
    changes = defaultdict(Fraction)
    psi = Fraction()
    for x, l, h, c, w in rows:
        psi += c * _clip(x, l, h)
        if c:
            start, end = sorted((w * (l - x) / c, w * (h - x) / c))
            if end > 0:
                changes[max(Fraction(), start)] += c*c / w
                changes[end] -= c*c / w
    if psi >= b:
        return Fraction()
    last = slope = Fraction()
    for point in sorted(changes):
        value = psi + slope * (point - last)
        if value >= b:
            return last + (b - psi) / slope
        last, psi = point, value
        slope += changes[point]
    raise ArithmeticError("feasible barrier not reached by breakpoint sweep")


def solve_md_weighted_box_cbf(u_nom, u_min, u_max, a_vec, b_rob, qp_weights, *, barrier_id):
    """Return KKTWitness or a named Farkas witness in O(m log m) operations."""
    x, lo, hi, a, w = _vectors(u_nom, u_min, u_max, a_vec, qp_weights)
    if min(w) <= 0:
        raise ValueError("nonpositive QP weight")
    phi, b = support(a, lo, hi), q(b_rob)
    if phi < b:
        return _farkas(barrier_id, phi, b)
    rows = tuple(zip(x, lo, hi, a, w))
    lam = _multiplier(rows, b)
    u = tuple(_clip(v + lam*c/weight, l, h) for v, l, h, c, weight in rows)
    gradient = tuple(weight*(y-v) - lam*c for y, v, c, weight in zip(u, x, a, w))
    result = KKTWitness(u, lam, tuple(max(Fraction(), g) for g in gradient),
                        tuple(max(Fraction(), -g) for g in gradient), w)
    verify_kkt(x, lo, hi, a, b, result)
    return result


def hold_horizon(timing):
    tau, delay, age, horizon = (q(timing[k]) for k in
        ("tau_min", "delay_max_min", "max_age_min", "tau_eff_max_min"))
    n = timing["max_consecutive_dropouts"]
    if (type(n) is not int or n < 0 or tau <= 0 or not 0 <= delay <= tau
            or age != (n + 1) * tau or horizon != age + delay):
        raise ValueError("inconsistent pre-committed hold horizon")
    return horizon


def compute_robust_margin(spec):
    """Consume the interval budgets for the pre-committed horizon only."""
    cbf, channels = spec["cbf_parameters"], spec["input_channels"]
    if cbf is None or not channels or len(channels) != spec["input_dimension"]:
        raise ValueError("expected an actuated filter")
    timing = spec["sampling_and_timing"]
    extended = hold_horizon(timing) > q(timing["tau_min"])
    lx, dx, loss, delta = (q(cbf[k]) for k in (
        "lipschitz_Lx", "d_x_eff", "nominal_residual_loss_tau_eff_max", "delta_cert"))
    if min(lx, dx, loss, delta) < 0:
        raise ValueError("negative robustness budget")
    for key, effective in (("d_x_m1", dx), ("nominal_residual_loss_m1", loss)):
        if cbf[key] is not None:
            base = q(cbf[key])
            if not 0 <= base <= effective or (base < effective) != extended:
                raise ValueError(f"{key} inconsistent with effective horizon")
    margin = lx * dx + loss + delta
    for ch in channels:
        lu, du = q(ch["lipschitz_Lu"]), q(ch["actuator_bound"])
        if min(lu, du) < 0:
            raise ValueError("negative actuator budget")
        margin += lu * du
    return margin


def check_issf_clearance(cbf):
    gamma, eta, excess = (q(cbf[k]) for k in
        ("gamma", "degraded_margin_eta", "issf_delta_excess_max"))
    if gamma <= 0 or eta <= 0 or not 0 <= excess <= eta:
        raise ValueError("invalid ISSf reserve")
    ceiling = cbf["certified_box_ceiling"]
    if ceiling is not None and q(ceiling) + excess / gamma > q(cbf["safety_envelope_ceiling"]):
        raise ValueError("insufficient ISSf clearance")
