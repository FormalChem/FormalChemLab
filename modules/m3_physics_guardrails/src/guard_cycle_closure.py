"""Class III. Exact Hess and Wegscheider closure on a common kernel."""

from fractions import Fraction

from .rational_linalg import (
    matmul_q, matTvec_q, matvec_q, norm_sq_q, nullspace_int_basis,
    solve_linear_q, solve_row_space_potentials_q, to_rat, transpose_q,
    verify_cycle_basis,
)


def build_spanning_cycle_basis(K):
    """Use the full matrix, including reservoir rows for open systems."""
    return nullspace_int_basis(K)


def evaluate_and_project_cycle(C, x_raw, weights=None, K=None):
    """Project onto ker(C^T). Supply K to check spanning and recover potentials."""
    x = list(map(to_rat, x_raw))
    w = [Fraction(1)] * len(x) if weights is None else list(map(to_rat, weights))
    if len(w) != len(x) or any(v <= 0 for v in w):
        raise ValueError("one positive weight required per reaction")
    if K is not None:
        verify_cycle_basis(K, C)
    elif any(type(v) is not int for row in C for v in row):
        raise ValueError("expected an integer cycle matrix")
    r = matTvec_q(C, x)
    witness = next(((j, v) for j, v in enumerate(r) if v), None)
    scaled = [[to_rat(a) / wi for a in row] for row, wi in zip(C, w, strict=True)]
    gram = matmul_q(transpose_q(C), scaled) if r else []
    dual = solve_linear_q(gram, r)
    correction = matvec_q(scaled, dual)
    projected = [v - d for v, d in zip(x, correction, strict=True)]
    residual = matTvec_q(C, projected)
    normal = [wi * (v - p) for wi, v, p in zip(w, x, projected, strict=True)]
    if any(residual) or normal != matvec_q(C, dual):
        raise ArithmeticError("cycle feasibility or stationarity failed")
    displacement = sum((wi * d**2 for wi, d in zip(w, correction, strict=True)), Fraction())
    return {
        "verdict": "repaired_certified" if witness else "pass",
        "raw_residual": r, "raw_residual_sq": norm_sq_q(r),
        "violation_witness": witness,
        "x_star": projected, "lambda_star": dual,
        "mu_star": solve_row_space_potentials_q(K, projected) if K is not None else None,
        "projected_residual": residual, "projected_residual_sq": norm_sq_q(residual),
        "projection_displacement_sq": displacement if witness else None,
    }
