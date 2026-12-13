"""Public reactive-group pairs and exact reagent properties."""

import json
import re
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

from .contracts_m4 import to_rat

_RESTRICTED = re.compile(
    r"(?<![a-z])(?:cas(?:rn|number|no)?|nfpa|aegl|erpg|du[\s_-]*pont)(?![a-z])"
    r"|(?<!\d)\d{2,7}-\d{2}-\d(?!\d)", re.I,
)


def assert_cleanroom_hygiene(value):
    if isinstance(value, dict):
        for key, v in value.items():
            assert_cleanroom_hygiene(re.sub(r"([a-z])([A-Z])", r"\1_\2", key))
            assert_cleanroom_hygiene(key)
            assert_cleanroom_hygiene(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            assert_cleanroom_hygiene(v)
    elif isinstance(value, str) and _RESTRICTED.search(value):
        raise ValueError("restricted catalog field or identifier")


@dataclass(frozen=True)
class Reagent:
    reagent_id: str
    molar_mass_g_mol: Fraction
    density_g_mL: Fraction | None
    phase_tag: str
    bp_K: Fraction | None = None
    c_stock_mol_per_L: Fraction | None = None
    rg: frozenset = frozenset()
    air_sens: bool = False
    water_sens: bool = False
    protic: bool = False
    elements: dict[str, int] = field(default_factory=dict)
    charge: int = 0
    iupac_name: str | None = None
    pubchem_cid: int | None = None
    inchikey: str | None = None
    ghs: tuple[str, ...] = ()

    def __post_init__(self):
        for key in ("molar_mass_g_mol", "density_g_mL", "c_stock_mol_per_L", "bp_K"):
            val = getattr(self, key)
            if val is None and key != "molar_mass_g_mol":
                continue
            value = to_rat(val)
            if value <= 0:
                raise ValueError(f"nonpositive {key}")
            object.__setattr__(self, key, value)
        if not self.reagent_id or self.phase_tag not in {"aq", "org", "volatile", "solid"}:
            raise ValueError("invalid reagent or phase")
        if type(self.charge) is not int or any(type(x) is not int or x < 0 for x in self.elements.values()):
            raise ValueError("invalid atom or charge counts")
        if any(type(x) is not bool for x in (self.air_sens, self.water_sens, self.protic)):
            raise ValueError("expected Boolean reagent properties")
        object.__setattr__(self, "rg", frozenset(self.rg))
        object.__setattr__(self, "ghs", tuple(self.ghs))

    def moles(self, vol_mL):
        vol = to_rat(vol_mL)
        if self.c_stock_mol_per_L is not None:
            return vol * self.c_stock_mol_per_L / 1000
        if self.density_g_mL is None:
            raise ValueError(f"missing density or stock concentration for {self.reagent_id}")
        return vol * self.density_g_mL / self.molar_mass_g_mol

    def volume(self, moles):
        return to_rat(moles) / self.moles(1)


class Rulebase:
    """Pair membership is symmetric. Quench permission is directed (incoming, resident)."""

    def __init__(self, reagents, incompatible=(), gas_evolving=(), quenches=(), *, known_pairs=None):
        self.known_pairs = known_pairs
        self.reagents = {}
        for reagent in reagents:
            if reagent.reagent_id in self.reagents:
                raise ValueError("duplicate reagent")
            self.reagents[reagent.reagent_id] = reagent
        self.incompatible = {frozenset((a, b)) for a, b in incompatible}
        self.gas_evolving = {frozenset((a, b)) for a, b in gas_evolving}
        self.quenches = {}
        for a, b, order in quenches:
            if order not in ("reagent_into_quench", "quench_into_reagent"):
                raise ValueError("invalid quench order")
            if not self.incompatible_pair(a, b) or self.quench_rule(a, b) or self.quench_rule(b, a):
                raise ValueError("undeclared or conflicting quench pair")
            incoming, resident = (a, b) if order == "reagent_into_quench" else (b, a)
            self.quenches[incoming, resident] = order
        self.protic_groups = {g for r in self.reagents.values() if r.protic or r.phase_tag == "aq" for g in r.rg}

    def reagent(self, reagent_id):
        if reagent_id not in self.reagents:
            raise ValueError(f"unknown reagent {reagent_id!r}")
        return self.reagents[reagent_id]

    def incompatible_pair(self, rg_a, rg_b):
        pair = frozenset((rg_a, rg_b))
        if self.known_pairs is not None and rg_a != rg_b and pair not in self.known_pairs:
            raise ValueError(f"unreviewed reactive-group pair {rg_a}, {rg_b}")
        return pair in self.incompatible

    def gas_evolving_pair(self, rg_a, rg_b):
        return frozenset((rg_a, rg_b)) in self.gas_evolving

    def quench_rule(self, rg_a, rg_b):
        return self.quenches.get((rg_a, rg_b))


def _load(path):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate catalog key")
        return result

    doc = json.loads(Path(path).read_bytes(), parse_float=Fraction, object_pairs_hook=unique)
    assert_cleanroom_hygiene(doc)
    return doc


def load_rulebase(path=None, catalog_path=None, *, stock_equivalents=None, boiling_bounds=None,
                  density_overrides=None):
    """Read a combined or split catalog. Missing physical properties stay unknown.

    Optional overrides are caller-declared simulation assumptions only.
    """
    if path is None:
        path = Path(__file__).resolve().parents[1] / "data/raw/case_4b/cleanroom_cameo_rulebase.json"
    doc = _load(path)
    catalog = doc if catalog_path is None else _load(catalog_path)
    known, forbidden, gas, quench = set(), [], [], []
    groups = {int(g) for g in doc["reactive_groups"]}
    for row in doc["pairs"]:
        a, b = row["rg_a"], row["rg_b"]
        if not {a, b} <= groups or frozenset((a, b)) in known:
            raise ValueError("unknown or duplicate pair")
        known.add(frozenset((a, b)))
        if any(type(row[k]) is not bool for k in ("incompatible", "evolves_gas", "quenchable")):
            raise ValueError("expected Boolean rule flags")
        if row["incompatible"]:
            forbidden.append((a, b))
        if row["evolves_gas"]:
            gas.append((a, b))
        if row["quenchable"]:
            quench.append((a, b, row["permitted_quench_order"]))
    reagents = []
    for key, r in catalog["reagents"].items():
        if not set(r["reactive_groups"]) <= groups:
            raise ValueError("unknown reactive group")
        reagents.append(Reagent(
            key, r["molar_mass_g_mol"], (density_overrides or {}).get(key, r["density_g_mL"]), r["phase_tag"],
            (boiling_bounds or {}).get(key, r["boiling_point_K"]),
            (stock_equivalents or {}).get(key, r["c_stock_mol_per_L"]),
            r["reactive_groups"], r["air_sens"], r["water_sens"], r["protic"],
            r["element_vector"], r["formal_charge"], r["iupac_name"], r["pubchem_cid"],
            r["inchikey"], r["ghs_codes"],
        ))
    return Rulebase(reagents, forbidden, gas, quench, known_pairs=known)

