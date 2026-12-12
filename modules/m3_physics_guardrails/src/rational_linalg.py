"""Small exact matrix operations. Matrices are rows, bases are columns."""

from fractions import Fraction
from math import gcd, lcm


class DegenerateGeometryError(ValueError):
    """The geometry has no nonzero rotational inertia."""


def to_rat(val) -> Fraction:
    """Accept exact scalars and decimal text, never implicit binary floats."""
    if isinstance(val, Fraction):
        return val
    if isinstance(val, dict):
        return obj_to_rat(val)
    if type(val) not in (int, str):
        raise TypeError("expected an integer, numeric string, rational object or Fraction")
    return Fraction(val)


def rat_to_obj(q) -> dict:
    q = to_rat(q)
    return {"num": q.numerator, "den": q.denominator}


def obj_to_rat(d) -> Fraction:
    if not isinstance(d, dict) or d.keys() != {"num", "den"}:
        raise ValueError("expected exactly num and den")
    n, m = d["num"], d["den"]
    if type(n) is not int or type(m) is not int or m < 1 or gcd(n, m) != 1:
        raise ValueError("expected a reduced integer pair with positive denominator")
    return Fraction(n, m)


def dot_q(u, v) -> Fraction:
    return sum((to_rat(a) * to_rat(b) for a, b in zip(u, v, strict=True)), Fraction())


def norm_sq_q(v) -> Fraction:
    return dot_q(v, v)


def _width(A):
    n = len(A[0]) if len(A) else 0
    if any(len(row) != n for row in A):
        raise ValueError("ragged matrix")
    return n


def transpose_q(A):
    return [list(map(to_rat, col)) for col in zip(*A, strict=True)]


def matvec_q(A, x):
    if _width(A) != len(x):
        raise ValueError("matrix/vector size mismatch")
    return [dot_q(row, x) for row in A]


def matTvec_q(A, x):
    if len(A) != len(x):
        raise ValueError("transpose/vector size mismatch")
    return [dot_q(col, x) for col in zip(*A, strict=True)]


def matmul_q(A, B):
    if _width(A) != len(B):
        raise ValueError("matrix size mismatch")
    cols = transpose_q(B)
    return [[dot_q(row, col) for col in cols] for row in A]


def rref_q(A):
    n = _width(A)
    R = [list(map(to_rat, row)) for row in A]
    pivots = []
    for j in range(n):
        k = len(pivots)
        pivot = next((i for i in range(k, len(R)) if R[i][j]), None)
        if pivot is None:
            continue
        R[k], R[pivot] = R[pivot], R[k]
        divisor = R[k][j]
        R[k] = [a / divisor for a in R[k]]
        for i, row in enumerate(R):
            if i != k and (factor := row[j]):
                R[i] = [a - factor * b for a, b in zip(row, R[k], strict=True)]
        pivots.append(j)
    return R, pivots


def rank_q(A) -> int:
    return len(rref_q(A)[1])


def _solve(A, b, *, unique):
    """Reduce an augmented system, choosing zero for free coordinates."""
    n = _width(A)
    R, pivots = rref_q([[*row, y] for row, y in zip(A, b, strict=True)])
    if n in pivots:
        raise ValueError("inconsistent linear system")
    if unique and len(pivots) != n:
        raise ValueError("singular matrix")
    x = [Fraction()] * n
    for i, j in enumerate(pivots):
        x[j] = R[i][-1]
    return x


def solve_linear_q(A, b) -> list[Fraction]:
    if _width(A) != len(A):
        raise ValueError("expected a square matrix")
    return _solve(A, b, unique=True)


def verify_cycle_basis(K, C):
    n, m = _width(K), _width(C)
    if any(type(x) is not int for M in (K, C) for row in M for x in row):
        raise ValueError("integer kernel and basis required")
    if len(C) != n or m != n - rank_q(K) or rank_q(C) != m:
        raise ValueError("cycle basis has incorrect dimension or rank")
    if any(any(row) for row in matmul_q(K, C)):
        raise ValueError("cycle outside the specified kernel")


def nullspace_int_basis(K: list[list[int]]) -> list[list[int]]:
    """Primitive integer columns spanning the rational kernel."""
    n = _width(K)
    R, pivots = rref_q(K)
    C = [[] for _ in range(n)]
    for j in range(n):
        if j in pivots:
            continue
        col = [Fraction()] * n
        col[j] = Fraction(1)
        for i, pivot in enumerate(pivots):
            col[pivot] = -R[i][j]
        scale = lcm(*(v.denominator for v in col))
        ints = [int(v * scale) for v in col]
        divisor = gcd(*ints)
        for row, value in zip(C, ints, strict=True):
            row.append(value // divisor)
    verify_cycle_basis(K, C)
    return C


def solve_row_space_potentials_q(K, x) -> list[Fraction]:
    x = list(map(to_rat, x))
    if not _width(K) and not x:
        return [Fraction()] * len(K)
    mu = _solve(transpose_q(K), x, unique=False)
    if matTvec_q(K, mu) != x:
        raise ValueError("nonzero potential recovery residual")
    return mu


def cross3_q(a, b):
    x, y, z = map(to_rat, a)
    u, v, w = map(to_rat, b)
    return [y*w - z*v, z*u - x*w, x*v - y*u]


def det3_q(M) -> Fraction:
    a, b, c = M
    return dot_q(a, cross3_q(b, c))


def inertia_geom_q(centered_R):
    I = [[Fraction() for _ in range(3)] for _ in range(3)]
    for row in centered_R:
        if len(row) != 3:
            raise ValueError("expected three coordinates per atom")
        r = list(map(to_rat, row))
        r2 = norm_sq_q(r)
        for i in range(3):
            for j in range(3):
                I[i][j] += (r2 if i == j else 0) - r[i] * r[j]
    return I


def solve_rigid_body_torque_q(I_geom, torque):
    """Solve on the range of symmetric inertia, orthogonal to its kernel."""
    I = [list(map(to_rat, row)) for row in I_geom]
    T = list(map(to_rat, torque))
    if len(T) != 3 or len(I) != 3 or I != transpose_q(I):
        raise ValueError("expected a symmetric 3x3 tensor and a 3-vector")
    if det3_q(I) > 0:
        b = solve_linear_q(I, T)
    else:
        _, pivots = rref_q(I)
        if not pivots:
            raise DegenerateGeometryError("zero geometric inertia")
        if len(pivots) != 2:
            raise ValueError("invalid geometric inertia")
        # B spans range(I). Solve B^T I B c = B^T T and lift b = B c.
        B = [[row[j] for j in pivots] for row in I]
        reduced = matmul_q(transpose_q(B), matmul_q(I, B))
        b = matvec_q(B, solve_linear_q(reduced, matTvec_q(B, T)))
    if matvec_q(I, b) != T:
        raise ValueError("torque outside the range of geometric inertia")
    return b
