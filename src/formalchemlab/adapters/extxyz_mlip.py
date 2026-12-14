"""Exact molecular frames. Coordinates and labels retain their source units."""

import csv
import io
import json
import shlex
from itertools import groupby
from pathlib import Path

from formalchemlab.contracts import sha256_anchor
from formalchemlab.core import canonical_rat, parse_rat


def _frame(species, coords, energy=None, forces=None, scale=1):
    scale = parse_rat(scale)
    if scale <= 0 or not species or len(coords) != len(species):
        raise ValueError("invalid scale or atom count")

    def triples(rows):
        if len(rows) != len(species) or any(len(row) != 3 for row in rows):
            raise ValueError("expected one 3-vector per atom")
        return [tuple(parse_rat(x) / scale for x in row) for row in rows]

    positions = triples(coords)
    if len(set(positions)) != len(positions):
        raise ValueError("RegularAt violation: coincident atoms")
    return dict(species=list(species),
                coords=[[canonical_rat(x) for x in row] for row in positions],
                energy=None if energy is None else canonical_rat(parse_rat(energy) / scale),
                forces=None if forces is None else
                [[canonical_rat(x) for x in row] for row in triples(forces)])


def _xyz(text):
    lines = iter(text.splitlines())
    for line in lines:
        if not line.strip():
            continue
        count = int(line)
        header = next(lines, None)
        if count <= 0 or header is None:
            raise ValueError("invalid frame header")
        fields = dict(t.split("=", 1) for t in shlex.split(header) if "=" in t)
        spec = fields.get("Properties", "species:S:1:pos:R:3").split(":")
        columns = {}
        width = 0
        for name, kind, size in zip(*[iter(spec)] * 3, strict=True):
            size = int(size)
            if size <= 0 or name in columns:
                raise ValueError("invalid Properties declaration")
            columns[name] = slice(width, width + size)
            width += size
        atoms = []
        for _ in range(count):
            row = next(lines, "").split()
            if len(row) != width:
                raise ValueError("atom row does not match Properties")
            atoms.append(row)

        def column(*names):
            for name in names:
                if name in columns:
                    return [row[columns[name]] for row in atoms]
            return None

        labels = column("species", "Z")
        positions = column("pos", "positions")
        if labels is None or any(len(v) != 1 for v in labels) or positions is None:
            raise ValueError("missing species or positions")
        yield _frame([v[0] for v in labels], positions,
                     fields.get("energy", fields.get("Energy")), column("forces", "force"))


def _tabular(text):
    rows = csv.DictReader(io.StringIO(text))
    for frame_id, group in groupby(rows, key=lambda row: row.get("frame")):
        atoms = list(group)
        energies = {row["energy"] for row in atoms if row.get("energy")}
        if len(energies) > 1:
            raise ValueError("inconsistent frame energy")
        forces = None
        if {"fx", "fy", "fz"}.intersection(atoms[0]):
            forces = [[row[k] for k in ("fx", "fy", "fz")] for row in atoms]
        yield dict(_frame([row["species"] for row in atoms],
                          [[row[k] for k in "xyz"] for row in atoms],
                          next(iter(energies), None), forces), frame=frame_id)


def load_extxyz(path):
    """Read extxyz, scaled JSON arrays or contiguous frame,species,x,y,z CSV.

    JSON accepts species or nuclear_charges and frame-major coords, optional
    energies and forces. Optional CSV columns are energy and fx,fy,fz.
    """
    path = Path(path)
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    units = {}
    if path.suffix.lower() == ".json":
        data = json.loads(text, parse_float=str)
        units = data.get("units", {})
        species = data.get("species", data.get("nuclear_charges"))
        coords = data["coords"]
        empty = [None] * len(coords)
        frames = [_frame(species, xyz, energy, forces, data.get("scale", 1))
                  for xyz, energy, forces in zip(coords, data.get("energies", empty),
                                                 data.get("forces", empty), strict=True)]
    elif path.suffix.lower() == ".csv":
        frames = list(_tabular(text))
    else:
        frames = list(_xyz(text))
    if not frames:
        raise ValueError("empty trajectory")
    return dict(frames=frames, units=units, data_sha256=sha256_anchor(raw))
