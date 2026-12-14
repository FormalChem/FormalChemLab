"""Bounded XML input and structural XDL extraction without executing steps."""

import re
from pathlib import Path
from xml.etree import ElementTree
from xml.parsers import expat

from formalchemlab.contracts import sha256_anchor
from formalchemlab.core import canonical_rat

_MAX_BYTES = 300_000
_MAX_DEPTH = 64
_NUMBER = re.compile(r"([+-]?(?:\d+/\d+|(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?))\s*(.*)")


def _read_xml(path):
    """Preflight UTF-8 XML with a streaming parser before building a tree."""
    if isinstance(path, bytes):
        raw = path
    else:
        with Path(path).open("rb") as stream:
            raw = stream.read(_MAX_BYTES + 1)
    if len(raw) > _MAX_BYTES or b"\0" in raw:
        raise ValueError("oversized or non-UTF-8 XML")
    text = raw.decode("utf-8-sig")
    if re.search(r"<!\s*(DOCTYPE|ENTITY)\b", text, re.I):
        raise ValueError("XML declarations of DTDs and entities are forbidden")
    depth = 0

    def start(name, attrs):
        nonlocal depth
        depth += 1
        if depth > _MAX_DEPTH:
            raise ValueError("XML nesting limit exceeded")

    def end(name):
        nonlocal depth
        depth -= 1

    parser = expat.ParserCreate()
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    try:
        parser.Parse(text, True)
        root = ElementTree.fromstring(text)
    except (expat.ExpatError, ElementTree.ParseError) as exc:
        raise ValueError("malformed XML") from exc
    for node in root.iter():
        node.tag = node.tag.rsplit("}", 1)[-1]
    return raw, root


def _record(node):
    attrs = {k: v.strip() for k, v in node.attrib.items()}
    quantities = {}
    for key, token in attrs.items():
        if key in {"id", "name", "type", "vessel", "reagent", "ref"}:
            continue
        match = _NUMBER.fullmatch(token)
        if match:
            number, unit = match.groups()
            exponent = re.search(r"[Ee]([+-]?\d+)$", number)
            if len(number) > 1024 or (exponent and abs(int(exponent[1])) > 1024):
                raise ValueError("excessive quantity precision")
            quantities[key] = dict(value=canonical_rat(number), unit=unit)
    record = dict(tag=node.tag, attributes=attrs, quantities=quantities)
    if node.text and node.text.strip():
        record["text"] = node.text.strip()
    if len(node):
        record["children"] = [_record(child) for child in node]
    return record


def _scope(node):
    hardware = [_record(item) for item in node.findall("Hardware/*")]
    vessels = [_record(item) for item in node.findall("Vessels/*")]
    for item in hardware:
        attrs = item["attributes"]
        if item["tag"] == "Vessel" or attrs.get("type") in {
                "reactor", "flask", "separator", "rotavap", "vessel", "filter"}:
            vessels.append(item)
    procedures = node.findall("Procedure")
    if len(procedures) != 1:
        raise ValueError("expected one XDL Procedure per scope")
    procedure = _record(procedures[0])
    return dict(attributes=dict(node.attrib), hardware=hardware, vessels=vessels,
                reagents=[_record(n) for n in node.findall("Reagents/*")],
                parameters=[_record(n) for n in node.findall("Parameters/*")],
                steps=procedure.pop("children", []), procedure=procedure)


def load_xdl_xml(path):
    """Keep blueprint definitions separate from ordered synthesis instructions."""
    raw, root = _read_xml(path)
    if root.tag not in {"XDL", "Synthesis"}:
        raise ValueError("expected XDL or Synthesis")
    syntheses = root.findall("Synthesis")
    if len(syntheses) > 1:
        raise ValueError("ambiguous synthesis")
    return dict(_scope(syntheses[0] if syntheses else root),
                blueprints=[_scope(n) for n in root.findall("Blueprint")],
                data_sha256=sha256_anchor(raw))
