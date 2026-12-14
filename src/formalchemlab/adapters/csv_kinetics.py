"""Exact column-oriented kinetics and shared observation construction."""

import csv
import io
from pathlib import Path

from formalchemlab.contracts import sha256_anchor, validate_contract
from formalchemlab.core import canonical_rat, parse_rat

from .xdl_protocol import _read_xml


def _metadata(*, system_id, provenance_tier, evidence_strength, dataset_doi,
              dataset_license, source=None):
    return dict(system_id=system_id, provenance_tier=provenance_tier,
                evidence_strength=evidence_strength, dataset_doi=dataset_doi,
                dataset_license=dataset_license, source=source)


def _anchor(path, raw, metadata):
    info = _metadata(**metadata)
    info["source"] = info["source"] or Path(path).name
    info["data_sha256"] = sha256_anchor(raw)
    return info


def _table(path, metadata, *, delimiter=",", skip_rows=0, fieldnames=None, encoding="utf-8-sig"):
    """Supply positional fieldnames after skipping a compound header."""
    raw = Path(path).read_bytes()
    rows = csv.reader(io.StringIO(raw.decode(encoding), newline=""),
                      delimiter=delimiter, strict=True)
    for _ in range(skip_rows):
        next(rows, None)
    names = next(rows, []) if fieldnames is None else fieldnames
    if not names or len(set(names)) != len(names):
        raise ValueError("expected unique CSV field names")
    data = [dict(zip(names, row, strict=True)) for row in rows if row]
    if not data:
        raise ValueError("no CSV observations")
    return _anchor(path, raw, metadata), data


def _point(value, unit):
    return dict(lower=canonical_rat(value), upper=canonical_rat(value), unit=unit)


def _observation(info, index, quantity, unit, conditions, lo, hi, kind="assumed",
                 interpretation="hard_bound", factor=None):
    record = dict(info, schema="experiment_observation@2", quantity=quantity,
                  observation_id=f"{info['system_id']}:{info['data_sha256']}:{index}:{quantity}",
                  operating_conditions=conditions, unit=unit,
                  value_lower=canonical_rat(lo), value_upper=canonical_rat(hi),
                  uncertainty_type=kind, bound_interpretation=interpretation,
                  coverage_factor=None if factor is None else canonical_rat(factor),
                  anomaly_preserved=True)
    validate_contract(record)
    return record


def load_kinetics_csv(path, *, conditions, observables, group_replicates=False,
                      delimiter=",", skip_rows=0, fieldnames=None, encoding="utf-8-sig", **metadata):
    """Map condition and observable column names to units.

    Group by exact equality of all supplied conditions. Only repeated rows
    produce spread bounds. Singletons retain their exact reported value.
    All observation loaders require system_id, provenance_tier, evidence_strength,
    dataset_doi and dataset_license. Source defaults to the slice filename.
    """
    if not observables or (group_replicates and not conditions):
        raise ValueError("missing observable or replicate grouping conditions")
    info, rows = _table(path, metadata, delimiter=delimiter, skip_rows=skip_rows,
                        fieldnames=fieldnames, encoding=encoding)
    groups = {}
    for i, row in enumerate(rows):
        key = tuple(parse_rat(row[k]) for k in conditions)
        groups.setdefault((key, None if group_replicates else i), []).append((i, row))
    result = []
    for (key, _), members in groups.items():
        points = {k: _point(v, conditions[k]) for k, v in zip(conditions, key)}
        for name, unit in observables.items():
            values = [parse_rat(row[name]) for _, row in members]
            kind = "replicate_spread" if len(values) > 1 else "assumed"
            indices = ",".join(str(i) for i, _ in members)
            result.append(_observation(info, indices, name, unit, points,
                                       min(values), max(values), kind))
    return result


def load_respecth_xml(path, *, observable="rate constant", **metadata):
    """Read ReSpecTh numeric data groups by property ID from a path or XML bytes."""
    raw, root = _read_xml(path)
    info = _anchor("member.xml" if isinstance(path, bytes) else path, raw, metadata)
    result = []
    for g, group in enumerate(root.findall(".//dataGroup")):
        props = {p.attrib["id"]: (p.attrib["name"], p.attrib["units"])
                 for p in group.findall("property")}
        if len({name for name, unit in props.values()}) != len(props):
            raise ValueError("ambiguous ReSpecTh property names")
        for i, row in enumerate(group.findall("dataPoint")):
            values = {name: (parse_rat(row.findtext(k)), unit)
                      for k, (name, unit) in props.items()}
            value, unit = values.pop(observable)
            points = {k: _point(*v) for k, v in values.items()}
            result.append(_observation(info, f"{g}:{i}", observable, unit,
                                       points, value, value))
    if not result:
        raise ValueError("no ReSpecTh data points")
    return result
