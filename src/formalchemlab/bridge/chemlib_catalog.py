"""Offline Lean module catalog pinned to the packaged Git snapshot metadata."""

import re
from importlib.resources import files

from ..contracts.provenance import sha256_anchor
from ._catalog import REFERENCES, index_modules, inventory, load

_DATA = files(__package__).joinpath("data")
CATALOG_SHA256 = load(_DATA.joinpath("catalog_anchor.json").read_bytes()).get("sha256")


class ChemlibCatalog:
    def __init__(self):
        anchor_data = _DATA.joinpath("catalog_anchor.json").read_bytes()
        self.anchor = load(anchor_data)
        if self.anchor.get("file") != "module_map.json":
            raise ValueError("unexpected catalog file")
        data = _DATA.joinpath(self.anchor["file"]).read_bytes()
        if self.anchor.get("sha256") != CATALOG_SHA256 or sha256_anchor(data) != CATALOG_SHA256:
            raise ValueError("catalog digest mismatch")

        catalog = load(data)
        if catalog.get("schema_version") != 3:
            raise ValueError("unsupported catalog schema")
        self.modules = index_modules(catalog["modules"])
        names, counts = inventory(self.modules, REFERENCES)
        for field, actual in counts.items():
            if self.anchor.get(field) != actual or catalog.get(field) != actual:
                raise ValueError(f"catalog inventory mismatch: {field}")
        for field in ("chemlib_commit", "formalchem_commit"):
            commit = self.anchor.get(field)
            if (not isinstance(commit, str) or not re.fullmatch("[0-9a-f]{40}", commit)
                    or commit != catalog.get(field)):
                raise ValueError(f"catalog commit mismatch: {field}")
        self.references = {name: self.resolve(name) for name in names}
        self.catalog_meta = {**self.anchor, "anchor_sha256": sha256_anchor(anchor_data),
                             "compat_tag": catalog["compat_tag"], "compat_commit": catalog["compat_commit"]}

    def resolve(self, module):
        entry = self.modules[module]
        return {**entry, "origin": {"chemlib": "chemlib_core",
                                    "formalchem": "formalchem_incubator"}[entry["repo"]]}
