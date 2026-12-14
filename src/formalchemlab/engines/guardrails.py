"""Exact stoichiometry, barrier, thermodynamic and force guardrails."""

import re
from collections import Counter
from fractions import Fraction
from functools import partial
from itertools import combinations, pairwise
from typing import NamedTuple

from formalchemlab.contracts import validate_contract as _validate_schema
from formalchemlab.core.rational_linalg import (
    cross3_q, det3_q, dot_q, inertia_geom_q, matmul_q, matTvec_q, matvec_q,
    norm_sq_q, nullspace_int_basis, rank_q, solve_linear_q, solve_rigid_body_torque_q,
    solve_row_space_potentials_q, transpose_q, verify_cycle_basis,
)
from formalchemlab.core.rationals import obj_to_rat, parse_rat as to_rat
import formalchemlab.engines._lean as _lean
from formalchemlab.engines._lean import ALLOWED_AXIOMS, format_axioms_audit_txt, lean_env

TARGETS = ("GuardrailFoundations", "GeneratedGuardCertA", "GeneratedGuardCertB", "GeneratedGuardCertC")
public_theorems = partial(_lean.public_theorems, targets=TARGETS)
scan_forbidden_lean_tokens = partial(_lean.scan_forbidden_lean_tokens, targets=TARGETS)
collect_module_axioms = partial(_lean.collect_module_axioms, targets=TARGETS)


def run_lake_build(lean_dir, targets=TARGETS):
    return _lean.run_lake_build(lean_dir, targets)


class Reaction(NamedTuple):
    E: list[list[int]]
    nu: list[int]
    row_labels: list[str]


_ELEMENTS = set("""
H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn
Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce
Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At
Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn
Nh Fl Mc Lv Ts Og
""".split())
_VALENCE = {
    "B": (3,), "C": (4,), "N": (3, 5), "O": (2,), "P": (3, 5), "S": (2, 4, 6),
    "F": (1,), "Cl": (1,), "Br": (1,), "I": (1,),
}
_BRACKET = re.compile(
    r"\[\d*([A-Z][a-z]?|se|as|[bcnops])(?:@@?)?(H\d*)?"
    r"([+-]\d+|\++|-+)?(?::\d+)?\]"
)
_ORGANIC = re.compile(r"Cl|Br|[BCNOPSFIbcnops]")
_BOND = {"-": 1, "/": 1, "\\": 1, "=": 2, "#": 3, ":": 1}


def _formula(smiles):
    """Count bracket atoms literally. Infer implicit H only on bare atoms."""
    counts = Counter()
    symbols, orders, branches, rings = [], [], [], {}
    current = bond = None
    i = 0
    while i < len(smiles):
        token = smiles[i]
        if token in _BOND:
            if current is None or bond is not None:
                raise ValueError("misplaced bond")
            bond = _BOND[token]
            i += 1
        elif token == "(":
            if current is None or bond is not None:
                raise ValueError("misplaced branch")
            branches.append((current, len(symbols)))
            i += 1
        elif token == ")":
            if not branches or bond is not None:
                raise ValueError("unmatched branch")
            current, start = branches.pop()
            if len(symbols) == start:
                raise ValueError("empty branch")
            i += 1
        elif token.isdigit() or token == "%":
            label = re.match(r"%[0-9]{2}|[0-9]", smiles[i:])
            if current is None or label is None:
                raise ValueError("invalid ring identifier")
            key = int(label[0].lstrip("%"))
            if key in rings:
                other, previous = rings.pop(key)
                if other == current or (bond and previous and bond != previous):
                    raise ValueError("invalid ring closure")
                order = bond or previous or 1
                orders[current] += order
                orders[other] += order
            else:
                rings[key] = current, bond
            bond = None
            i += len(label[0])
        else:
            if atom := _BRACKET.match(smiles, i):
                symbol, hydrogens, charge = atom.groups()
                if symbol.capitalize() not in _ELEMENTS:
                    raise ValueError("unknown element")
                if hydrogens:
                    counts["H"] += int(hydrogens[1:] or "1")
                if charge:
                    magnitude = int(charge[1:]) if charge[1:].isdigit() else len(charge)
                    counts["charge"] += magnitude if charge[0] == "+" else -magnitude
                symbols.append(None)
            elif atom := _ORGANIC.match(smiles, i):
                symbol = atom[0]
                symbols.append(symbol)
            else:
                raise ValueError(f"unsupported SMILES token at offset {i}")
            counts[symbol.capitalize()] += 1
            orders.append(0)
            if current is not None:
                orders[current] += bond or 1
                orders[-1] += bond or 1
            current = len(symbols) - 1
            bond = None
            i = atom.end()
    if not symbols or branches or rings or bond is not None:
        raise ValueError("incomplete SMILES component")
    for symbol, order in zip(symbols, orders, strict=True):
        if symbol is None:
            continue
        if symbol.islower():
            # Aromatic carbon has one pi valence. H on heteroatoms is explicit.
            h = max(0, 3 - order) if symbol == "c" else 0
        else:
            h = next((v - order for v in _VALENCE[symbol] if v >= order), 0)
        if h:
            counts["H"] += h
    return counts


def parse_reaction_smiles(rsmi, psmi) -> Reaction:
    """Return (E, nu, row_labels) in first-seen component order, charge last."""
    species = Counter()
    formulas = {}
    for side, sign in ((rsmi, -1), (psmi, 1)):
        for component in side.split("."):
            # Atom-map labels distinguish occurrences, not species.
            key = re.sub(r":\d+(?=\])", "", component)
            formulas[key] = _formula(component)
            species[key] += sign
    elements = sorted(set().union(*formulas.values()) - {"charge"})
    labels = [*elements, "charge"]
    E = [[formulas[s][label] for s in species] for label in labels]
    return Reaction(E, list(species.values()), labels)


def _check_integer_matrix(E, row_labels):
    if not E or len(E) != len(row_labels) or not E[0]:
        raise ValueError("expected a nonempty matrix with one label per row")
    if any(len(row) != len(E[0]) or any(type(x) is not int for x in row) for row in E):
        raise ValueError("expected a rectangular integer matrix")


def check_stoichiometry_charge(E, nu, row_labels):
    _check_integer_matrix(E, row_labels)
    if len(nu) != len(E[0]) or any(type(x) is not int for x in nu):
        raise ValueError("expected an integer coefficient per species")
    residual = [sum(a*b for a, b in zip(row, nu, strict=True)) for row in E]
    witness = next(((i, row_labels[i], v) for i, v in enumerate(residual) if v), None)
    return {
        "verdict": "rejected_hard_invariant" if witness else "pass",
        "raw_residual": residual, "raw_residual_sq": norm_sq_q(residual),
        "violation_witness": witness,
        "projected_residual_sq": None if witness else Fraction(),
        "projection_displacement_sq": None,
    }


def check_unbalanceable_row_witness(ER, EP, row_labels):
    """Return a sufficient sign witness or None (inconclusive)."""
    _check_integer_matrix(ER, row_labels)
    _check_integer_matrix(EP, row_labels)
    for i, (left, right) in enumerate(zip(ER, EP, strict=True)):
        row = [-x for x in left] + list(right)
        if any(row) and (min(row) >= 0 or max(row) <= 0):
            return i, row_labels[i], row
    return None


def _affine(x, y, z):
    t = (x - y - z) / 3
    return x - t, y + t, z + t


def naive_clip_after_affine(ea_f, ea_r, dh):
    """Fault injection only. Clipping can invalidate the equality."""
    x, y, z = _affine(*map(to_rat, (ea_f, ea_r, dh)))
    return max(Fraction(), x), max(Fraction(), y), z


def evaluate_and_project_barrier_enthalpy(ea_f, ea_r, dh, mode="nonnegative_cone"):
    if mode not in ("affine_only", "nonnegative_cone"):
        raise ValueError("unknown barrier mode")
    raw = x, y, z = tuple(map(to_rat, (ea_f, ea_r, dh)))
    residual = (x - y - z)**2
    affine = a, b, c = _affine(x, y, z)
    p, q = x + z, y - z
    if a - b != c or 2*a - b != p or 2*b - a != q:
        raise ArithmeticError("affine projection failed")
    region = None
    zero = Fraction()
    if mode == "nonnegative_cone":
        residual += min(zero, x)**2 + min(zero, y)**2
        if a >= 0 and b >= 0:
            region = 1
        elif a < 0 and q > 0:
            region, a, b = 2, zero, q / 2
        elif b < 0 and p > 0:
            region, a, b = 3, p / 2, zero
        else:
            region, a, b = 4, zero, zero
    mu_x, mu_y = 2*a - b - p, 2*b - a - q
    projected = (a, b, a - b)
    if mode == "nonnegative_cone" and (min(a, b, mu_x, mu_y) < 0 or a*mu_x or b*mu_y):
        raise ArithmeticError("cone KKT conditions failed")
    px, py, pz = projected
    proj_residual = (px - py - pz)**2
    if mode == "nonnegative_cone":
        proj_residual += max(zero, -px)**2 + max(zero, -py)**2
    delta = [u - v for u, v in zip(projected, raw, strict=True)]
    return {
        "verdict": "repaired_certified" if residual else "pass",
        "raw_residual_sq": residual, "affine": affine, "projected": projected,
        "region": region, "mu_x": mu_x, "mu_y": mu_y,
        "projected_residual_sq": proj_residual,
        "projection_displacement_sq": norm_sq_q(delta) if residual else None,
    }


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


def rat_to_lean(q) -> str:
    """Parenthesize signed and fractional terms for use as arguments."""
    q = to_rat(q)
    return str(q) if q.denominator == 1 and q >= 0 else f"({q})"


def vec_to_lean(vals) -> str:
    return "![" + ", ".join(map(rat_to_lean, vals)) + "]"


def evaluate_guardrails(kind, *args, **kwargs):
    """Dispatch an individual guard without combining independent verdicts."""
    checks = {
        "stoichiometry_charge": check_stoichiometry_charge,
        "barrier_enthalpy_cone": evaluate_and_project_barrier_enthalpy,
        "wegscheider_hess_cycle": evaluate_and_project_cycle,
        "mlip_rigid_body_momentum": evaluate_and_project_rigid_body,
        "mlip_path_work_conservatism": evaluate_path_work_conservatism,
    }
    if kind not in checks:
        raise ValueError("unknown guardrail")
    return checks[kind](*args, **kwargs)


_G_SPEC = "guardrail_spec@1"
_G_CERT = "guardrail_cert@1"
_G_M0 = {
    "mechanism_ref@1", "parameter_interval@1", "observable_observation@1",
    "model_discrepancy_cert@1", "discrimination_task@1", "discrimination_result@1",
}
_G_STOICH = "stoichiometry_charge"
_G_RIGID = "mlip_rigid_body_momentum"
_G_PATH = "mlip_path_work_conservatism"
_G_MODES = {
    _G_STOICH: {"exact_integer"},
    "barrier_enthalpy_cone": {"affine_only", "nonnegative_cone"},
    "wegscheider_hess_cycle": {"unweighted_l2", "weighted_inverse_variance"},
    _G_RIGID: {"rigid_body_l2"},
    _G_PATH: {"calibrated_quadrature_bound"},
}
_G_WITNESS = {
    "pass": "pass_zero_residual",
    "repaired_certified": "kkt_projection",
    "rejected_hard_invariant": "violation_witness",
    "rejected_non_conservative": "violation_witness",
}


def validate_m0_record(schema_name: str, payload: dict) -> None:
    """Validate an M0 @1 string-rational sidecar without coercion."""
    if schema_name not in _G_M0:
        raise ValueError("expected a versioned M0 schema name")
    if not isinstance(payload, dict) or payload.get("schema") != schema_name:
        raise ValueError(f"expected schema {schema_name!r}")
    _validate_schema(payload)


def _g_check_extension(entries: dict) -> None:
    for entry in entries.values():
        for value in entry if isinstance(entry, list) else [entry]:
            if isinstance(value, dict):
                obj_to_rat(value)
            elif type(value) not in (int, str):
                raise ValueError("expected an exact sidecar number or string")


def _g_nonnegative(obj):
    if obj is None:
        return None
    q = obj_to_rat(obj)
    if q < 0:
        raise ValueError("negative tolerance or squared norm")
    return q


def validate_spec(spec: dict, mechanism_ref: dict | None = None) -> None:
    """Validate one guardrail_spec@1 and optional M0 mechanism anchor."""
    if not isinstance(spec, dict) or spec.get("schema") != _G_SPEC:
        raise ValueError("expected guardrail_spec@1")
    _validate_schema(spec)
    _g_check_extension(spec["domain_parameters"])
    cls = spec["invariant_class"]
    mol, mech, graph = spec["molecule_id"], spec["mechanism_ref_id"], spec["graph_sha256"]
    if cls in (_G_RIGID, _G_PATH):
        if mol is None:
            raise ValueError("MLIP classes require a molecule")
    elif mech is None or mol is not None:
        raise ValueError("reaction classes require only a mechanism anchor")
    if mech is None and graph is not None:
        raise ValueError("a graph requires a mechanism anchor")
    source = spec["domain_parameters"].get("source_type")
    if mechanism_ref is not None:
        validate_m0_record("mechanism_ref@1", mechanism_ref)
        if mech != mechanism_ref["mechanism_ref_id"] or graph != mechanism_ref["graph_sha256"]:
            raise ValueError("M0 mechanism reference or graph mismatch")
        if source is not None and source != mechanism_ref["source_type"]:
            raise ValueError("conflicting source types")
        source = mechanism_ref["source_type"]
    if source == "formalchemgen" and graph is None:
        raise ValueError("FormalChemGen requires a graph")
    if source in ("standalone_literature", "md") and graph is not None:
        raise ValueError("standalone anchors have no graph")
    if spec["epistemic_mode"] not in _G_MODES[cls]:
        raise ValueError("mode does not match invariant class")
    policy = "filter_only" if cls in (_G_STOICH, _G_PATH) else "certified_projection"
    if spec["repair_policy"] != policy:
        raise ValueError("repair policy does not match invariant class")
    tol = spec["tolerances"]
    residual = _g_nonnegative(tol["residual_sq_tolerance"])
    quad = _g_nonnegative(tol["quadrature_tolerance"])
    curl = _g_nonnegative(tol["curl_ratio_sq_tolerance"])
    if cls == _G_PATH:
        if quad is None or curl is None or curl > 1 or residual != quad**2:
            raise ValueError("invalid quadrature, residual or curl tolerance")
    elif quad is not None or curl is not None:
        raise ValueError("quadrature and curl tolerances require a path")


def _g_curl_ratio(witnesses: dict, int_witnesses: dict):
    measured = int_witnesses.get("jacobian_measured")
    if measured not in (0, 1):
        raise ValueError("path certificates require integer_witnesses.jacobian_measured in {0, 1}")
    curl_keys = ("jacobian_anti_norm_sq", "jacobian_norm_sq", "lambda_sq")
    if measured == 0:
        if any(k in witnesses for k in curl_keys) or "curl_ok" in int_witnesses:
            raise ValueError("unmeasured Jacobian must not emit curl ratio or norm witnesses")
        return None
    anti = _g_nonnegative(witnesses.get("jacobian_anti_norm_sq"))
    total = _g_nonnegative(witnesses.get("jacobian_norm_sq"))
    if anti is None or total is None or total == 0 or anti > total:
        raise ValueError("missing, zero-denominator, or inconsistent squared Jacobian norms")
    ratio = anti / total
    if "lambda_sq" in witnesses and obj_to_rat(witnesses["lambda_sq"]) != ratio:
        raise ValueError("incorrect squared curl ratio")
    return ratio


def _g_check_cert(cert: dict, spec: dict | None) -> None:
    if not isinstance(cert, dict) or cert.get("schema") != _G_CERT:
        raise ValueError("expected guardrail_cert@1")
    _validate_schema(cert)
    cls, verdict = cert["invariant_class"], cert["verdict"]
    if spec is not None and (spec["spec_id"] != cert["spec_id"] or spec["invariant_class"] != cls):
        raise ValueError("certificate and specification disagree")
    if cert["lean_status"] == "verified" and cert["lean_theorem_name"] is None:
        raise ValueError("verified status requires a theorem name")
    payload = cert["witness_payload"]
    _g_check_extension(payload["rational_witnesses"])
    _g_check_extension(payload["integer_witnesses"])
    if payload["witness_kind"] != _G_WITNESS[verdict]:
        raise ValueError("verdict and witness kind disagree")
    if payload["integer_witnesses"].get("synthetic_closing_leg") == 1 and cert["provenance_tier"] == "real_ab_initio_md":
        raise ValueError("synthetic closing leg cannot carry provenance_tier real_ab_initio_md")
    raw = _g_nonnegative(cert["raw_residual_sq"])
    projected = _g_nonnegative(cert["projected_residual_sq"])
    displacement = _g_nonnegative(cert["projection_displacement_sq"])
    if cls == _G_STOICH and raw.denominator != 1:
        raise ValueError("stoichiometric residual must be integral")
    ratio = None
    if cls == _G_PATH:
        ratio = _g_curl_ratio(payload["rational_witnesses"], payload["integer_witnesses"])
        if verdict not in ("pass", "rejected_non_conservative"):
            raise ValueError("path work is filter only")
    elif verdict == "rejected_non_conservative":
        raise ValueError("non-conservative rejection requires a path")
    if verdict == "pass":
        if projected != raw or displacement is not None:
            raise ValueError("pass must preserve the raw residual without projection")
    elif verdict == "repaired_certified":
        if cls in (_G_STOICH, _G_PATH) or projected != 0 or displacement is None:
            raise ValueError("invalid projection certificate")
    elif projected is not None or displacement is not None:
        raise ValueError("rejection must not report a projection")
    if spec is not None:
        tol = spec["tolerances"]
        within = raw <= obj_to_rat(tol["residual_sq_tolerance"])
        if cls == _G_PATH:
            if ratio is not None:
                within = within and ratio <= obj_to_rat(tol["curl_ratio_sq_tolerance"])
            if within != (verdict == "pass"):
                raise ValueError("path verdict disagrees with work or curl bound")
        elif verdict == "pass" and not within:
            raise ValueError("raw residual exceeds pass tolerance")


def validate_cert(cert: dict, spec: dict) -> None:
    """Validate one guardrail_cert@1 against its guardrail_spec@1."""
    validate_spec(spec)
    _g_check_cert(cert, spec)


def validate_guardrail_contract(record: dict) -> None:
    """Validate one guardrail_spec@1 or guardrail_cert@1 sidecar locally."""
    if not isinstance(record, dict):
        raise ValueError("expected a sidecar object")
    if record.get("schema") == _G_SPEC:
        validate_spec(record)
    elif record.get("schema") == _G_CERT:
        _g_check_cert(record, None)
    else:
        raise ValueError("expected a guardrail sidecar")


def validate_run_bundle(specs: list[dict], certs: list[dict], mechanism_refs: list[dict] | None = None) -> None:
    """Resolve every guardrail certificate and optionally check M0 mechanism anchors."""
    refs = {}
    if mechanism_refs is not None:
        for ref in mechanism_refs:
            validate_m0_record("mechanism_ref@1", ref)
            key = ref["mechanism_ref_id"]
            if key in refs:
                raise ValueError("duplicate mechanism reference")
            refs[key] = ref
    by_id = {}
    for spec in specs:
        validate_spec(spec)
        key = spec["spec_id"]
        if key in by_id:
            raise ValueError("duplicate spec_id")
        mech = spec["mechanism_ref_id"]
        if mechanism_refs is not None and mech is not None:
            if mech not in refs:
                raise ValueError("unknown mechanism reference")
            validate_spec(spec, refs[mech])
        by_id[key] = spec
    for cert in certs:
        key = cert.get("spec_id") if isinstance(cert, dict) else None
        if not isinstance(key, str) or key not in by_id:
            raise ValueError("unknown spec_id")
        _g_check_cert(cert, by_id[key])
