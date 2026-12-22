"""Shared inventory rules for the offline reader and the stdlib refresh script."""

import json
from collections import Counter

ROOTS = {"chemlib": "Chemlib", "formalchem": "FormalChem"}
REFERENCES = {
    "Electrochemistry": "ButlerVolmer NernstEquation TafelIdentifiability.Foundations "
    "TafelIdentifiability.AssumptionLedger TafelIdentifiability.EvidenceBounds "
    "TafelIdentifiability.NonUniqueness",
    "Kinetics": "ArrheniusLaw DetailedBalance MassAction Network TransitionStateTheory",
    "Foundations": "Farkas Stoichiometry Units KKTDuality ReactionBalancing",
    "Thermodynamics": "ChemicalEquilibrium OpenThermodynamics StoichiometryBridge Thermochemistry",
    "ChemicalEngineering": "Reactors AdiabaticReactor",
    "ComputationalChemistry": "Equivariance MolecularMechanicsForceField NormalModesThermochemistry",
}


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate catalog key: {key}")
        result[key] = value
    return result


def load(data):
    return json.loads(data, object_pairs_hook=_unique_keys)


def index_modules(entries):
    modules = {}
    for path, entry in entries.items():
        alias = entry["old_module"]
        if alias in modules:
            raise ValueError(f"duplicate catalog alias: {alias}")
        root = ROOTS.get(entry["repo"])
        if (not root or not alias.startswith("ChemPaperLib.") or
                path != alias.replace(".", "/") + ".lean" or
                entry["new_module"] != root + alias.removeprefix("ChemPaperLib") or
                entry["new_path"] != entry["new_module"].replace(".", "/") + ".lean"):
            raise ValueError(f"inconsistent catalog entry: {alias}")
        modules[alias] = entry
    return modules


def inventory(modules, references):
    names = [f"ChemPaperLib.{group}.{name}"
             for group, group_names in references.items() for name in group_names.split()]
    missing = sorted(set(names) - modules.keys())
    if missing:
        raise ValueError(f"unresolved catalog references: {missing}")
    counts = {
        "module_count": len(modules),
        "per_repo_counts": dict(Counter(entry["repo"] for entry in modules.values())),
        "reference_counts": dict(Counter(modules[name]["repo"] for name in names)),
    }
    return names, counts
