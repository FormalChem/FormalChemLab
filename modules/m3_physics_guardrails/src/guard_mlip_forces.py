"""Class IV. Exact rigid-body projection and sample-local work/curl filters."""

from fractions import Fraction
from itertools import combinations, pairwise

from .rational_linalg import (
    cross3_q, det3_q, dot_q, inertia_geom_q, norm_sq_q, rank_q,
    solve_rigid_body_torque_q, to_rat,
)


def _vectors(frame):
    rows = [list(map(to_rat, row)) for row in frame]
    if not rows or any(len(row) != 3 for row in rows):
        raise ValueError("expected a nonempty N by 3 array")
    return rows


def _sub(a, b):
    return [x - y for x, y in zip(a, b, strict=True)]


def _sum_vectors(rows):
    return [sum(col, Fraction()) for col in zip(*rows, strict=True)]


def _moments(R, F):
    force = _sum_vectors(F)
    torque = _sum_vectors(cross3_q(r, f) for r, f in zip(R, F, strict=True))
    return force, torque


def _min_distance_sq(R):
    return min((norm_sq_q(_sub(a, b)) for a, b in combinations(R, 2)), default=None)


def check_regular_at(R) -> bool:
    """Require at least two atoms, zero atomic overlap, and positive inertia rank."""
    vectors = _vectors(R)
    n = len(vectors)
    if n < 2:
        return False
    minimum = _min_distance_sq(vectors)
    if minimum is None or minimum == 0:
        return False
    centroid = [v / n for v in _sum_vectors(vectors)]
    centered = [_sub(r, centroid) for r in vectors]
    return rank_q(inertia_geom_q(centered)) > 0


def evaluate_and_project_rigid_body(R, F_raw):
    R, F = _vectors(R), _vectors(F_raw)
    n = len(R)
    centroid = [v / n for v in _sum_vectors(R)]
    centered = [_sub(r, centroid) for r in R]
    inertia = inertia_geom_q(centered)
    determinant = det3_q(inertia)
    rank = rank_q(inertia)
    minimum = _min_distance_sq(R)
    regular = check_regular_at(R)
    force, torque = _moments(centered, F)
    raw = norm_sq_q(force) + norm_sq_q(torque)
    result = {
        "centroid": centroid, "centered_R": centered, "I_geom": inertia,
        "det_I_geom": determinant, "rank_I_geom": rank,
        "min_distance_sq": minimum, "regular_at": regular,
        "raw_net_force": force, "raw_net_torque": torque, "raw_residual_sq": raw,
    }
    if not regular:
        return {
            **result, "verdict": "rejected_hard_invariant",
            "violation_witness": "coincident_atoms" if minimum == 0 else "zero_inertia",
            "projected_residual_sq": None, "projection_displacement_sq": None,
            "F_star": None, "a_star": None, "b_star": None,
        }
    a = [v / n for v in force]
    b = solve_rigid_body_torque_q(inertia, torque)
    projected = []
    displacement = Fraction()
    for r, f in zip(centered, F, strict=True):
        rotation = cross3_q(b, r)
        p = _sub(_sub(f, a), rotation)
        change = _sub(f, p)
        if _sub(change, rotation) != a:
            raise ArithmeticError("rigid-body stationarity failed")
        displacement += norm_sq_q(change)
        projected.append(p)
    net, moment = _moments(centered, projected)
    if any(net) or any(moment):
        raise ArithmeticError("rigid-body feasibility failed")
    return {
        **result, "verdict": "repaired_certified" if raw else "pass",
        "F_star": projected, "a_star": a, "b_star": b,
        "projected_net_force": net, "projected_net_torque": moment,
        "projected_residual_sq": norm_sq_q(net) + norm_sq_q(moment),
        "projection_displacement_sq": displacement if raw else None,
    }


def _flatten(frame):
    if not len(frame):
        raise ValueError("empty frame")
    if isinstance(frame[0], (list, tuple)):
        return [v for row in _vectors(frame) for v in row]
    if len(frame) % 3:
        raise ValueError("expected 3N coordinates")
    return list(map(to_rat, frame))


def trapezoidal_work_q(R_seq, F_seq):
    """Sum force work on an explicit path. Never append a closing segment."""
    if len(R_seq) < 2 or len(R_seq) != len(F_seq):
        raise ValueError("expected at least two paired path samples")
    samples = ((_flatten(r), _flatten(f)) for r, f in zip(R_seq, F_seq, strict=True))
    work = Fraction()
    for (r, f), (s, g) in pairwise(samples):
        total = [a + b for a, b in zip(f, g, strict=True)]
        work += dot_q(total, _sub(s, r)) / 2
    return work


def _pair_data(R, pair):
    a, b = pair
    if a == b or any(type(i) is not int or not 0 <= i < len(R) for i in pair):
        raise ValueError("invalid atom pair")
    d = _sub(R[a], R[b])
    value = norm_sq_q(d) / 2
    if not value:
        raise ValueError("pair length must be positive")
    # Hessian is the outer product of incidence signs times the 3x3 identity.
    signs = [0] * len(R)
    signs[a], signs[b] = 1, -1
    gradient = [sign * v for sign in signs for v in d]
    return value, gradient, signs


def pair_coupled_nonconservative_field(R, pair_ab, pair_cd, gamma):
    """Analytic overlay. J[i][j] differentiates force i by coordinate j."""
    R = _vectors(R)
    gamma = to_rat(gamma)
    if set(pair_ab) == set(pair_cd):
        raise ValueError("expected distinct unordered pairs")
    u, du, su = _pair_data(R, pair_ab)
    v, dv, sv = _pair_data(R, pair_cd)
    flat = [gamma * (v*x - u*y) for x, y in zip(du, dv, strict=True)]
    size = len(flat)
    delta = [flat[i:i+3] for i in range(0, size, 3)]
    force, torque = _moments(R, delta)
    if any(force) or any(torque):
        raise ArithmeticError("pair field violates momentum conservation")
    J, anti = [], []
    for i in range(size):
        skew = [gamma * (du[i]*dv[j] - dv[i]*du[j]) for j in range(size)]
        anti.append(skew)
        row = skew.copy()
        for j in range(i % 3, size, 3):
            row[j] += gamma * (v*su[i//3]*su[j//3] - u*sv[i//3]*sv[j//3])
        J.append(row)
    anti_sq = sum(norm_sq_q(row) for row in anti)
    total_sq = sum(norm_sq_q(row) for row in J)
    if anti_sq != 2*gamma**2 * (norm_sq_q(du)*norm_sq_q(dv) - dot_q(du, dv)**2):
        raise ArithmeticError("antisymmetric Jacobian norm mismatch")
    return {
        "delta_F": delta, "net_force": force, "net_torque": torque,
        "u": u, "v": v, "J": J, "J_anti": anti,
        "jacobian_anti_norm_sq": anti_sq, "jacobian_norm_sq": total_sq,
        "lambda_sq": anti_sq / total_sq if total_sq else Fraction(),
    }


def evaluate_path_work_conservatism(R_seq, F_seq, E_seq=None, *,
                                    quadrature_tolerance, curl_ratio_sq_tolerance,
                                    jacobian_anti_norm_sq=None, jacobian_norm_sq=None):
    """Check one path and an optional sampled Jacobian. Open paths require energies.

    When both Jacobian norm arguments are None, curl is recorded as unmeasured
    (jacobian_measured=False) rather than emitting a vacuous 0/0 ratio.
    """
    quad, curl = map(to_rat, (quadrature_tolerance, curl_ratio_sq_tolerance))
    if quad < 0 or not 0 <= curl <= 1:
        raise ValueError("invalid path tolerance")
    if (jacobian_anti_norm_sq is None) != (jacobian_norm_sq is None):
        raise ValueError("provide both Jacobian norms or neither")
    if jacobian_anti_norm_sq is not None:
        anti, total = map(to_rat, (jacobian_anti_norm_sq, jacobian_norm_sq))
        if not 0 <= anti <= total:
            raise ValueError("invalid Jacobian norm")
        jacobian_measured = True
        ratio = anti / total if total else Fraction()
    else:
        anti, total, ratio = None, None, None
        jacobian_measured = False
    work = trapezoidal_work_q(R_seq, F_seq)
    closed = _flatten(R_seq[0]) == _flatten(R_seq[-1])
    if E_seq is not None and len(E_seq) != len(R_seq):
        raise ValueError("expected one energy per frame")
    if not closed and E_seq is None:
        raise ValueError("open paths require reference energies")
    delta = Fraction() if closed else to_rat(E_seq[-1]) - to_rat(E_seq[0])
    residual = work + delta
    work_ok = abs(residual) <= quad
    curl_ok = (ratio <= curl) if jacobian_measured else None
    passed = work_ok and (True if curl_ok is None else curl_ok)
    return {
        "verdict": "pass" if passed else "rejected_non_conservative",
        "closed": closed, "work": work, "energy_change": delta,
        "work_residual": residual, "raw_residual_sq": residual**2,
        "projected_residual_sq": residual**2 if passed else None,
        "projection_displacement_sq": None,
        "work_ok": work_ok, "jacobian_measured": jacobian_measured,
        "curl_ok": curl_ok, "lambda_sq": ratio,
        "jacobian_anti_norm_sq": anti, "jacobian_norm_sq": total,
    }
