"""Class I integer filters and Class II exact barrier projections."""

import re
from collections import Counter
from fractions import Fraction
from typing import NamedTuple

from .rational_linalg import norm_sq_q, to_rat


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
