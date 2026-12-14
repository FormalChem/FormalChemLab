"""FormalChem v0.5.0, commit e026ef25f9dd85b5f789b6a0e67d4844372c9755."""

import json
from collections import Counter
from importlib.resources import files

from ..contracts.provenance import sha256_anchor

CATALOG_SHA256 = "878ed4527b74c74d336d4837044251aaff71a59458f5a686bc03dc9105facbf7"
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


class ChemlibCatalog:
    def __init__(self):
        data = files(__package__).joinpath("data/v05_module_map.json").read_bytes()
        if sha256_anchor(data) != CATALOG_SHA256:
            raise ValueError("catalog digest mismatch")
        self.modules = {v["old_module"]: v for v in json.loads(data)["modules"].values()}
        self.references = {f"ChemPaperLib.{group}.{name}": self.resolve(f"ChemPaperLib.{group}.{name}")
                           for group, names in REFERENCES.items() for name in names.split()}
        counts = Counter(v["repo"] for v in self.references.values())
        if len(self.modules) != 521 or counts != {"chemlib": 17, "formalchem": 8}:
            raise ValueError("unexpected catalog inventory")

    def resolve(self, module):
        entry = self.modules[module]
        return {**entry, "origin": {"chemlib": "chemlib_core",
                                    "formalchem": "formalchem_incubator"}[entry["repo"]]}
