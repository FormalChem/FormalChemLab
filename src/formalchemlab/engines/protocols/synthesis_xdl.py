"""Bounded, non-actuating XDL equipment projection using only the standard library."""

import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import formalchemlab.engines.protocols.chemsop_ir as ir
from formalchemlab.core.rationals import canonical_rat as rat_to_obj, parse_rat as to_rat

MAX_BYTES = 300_000
# Simulation defaults, always disclosed per missing field in the output.
DEFAULT_LIMITS = dict(max_volume_mL=100, t_min_K=250, t_max_K=450, p_max_kPa=150,
                      u_min_K=280, u_max_K=370, has_vent=True, has_jacket=False, has_inert_purge=False)
_UNITS = {
    "volume": {"ml": 1, "l": 1000, "ul": Fraction(1, 1000)},
    "time": {"min": 1, "mins": 1, "h": 60, "hr": 60, "s": Fraction(1, 60), "sec": Fraction(1, 60)},
    "rate": {"ml/min": 1, "ml/s": 60, "l/min": 1000},
    "moles": {"mol": 1, "mmol": Fraction(1, 1000), "umol": Fraction(1, 10**6)},
    "mass": {"g": 1, "mg": Fraction(1, 1000)},
    "temp": {"k": 1, "c": 1},
}


@dataclass
class ParsedProtocol:
    ops: list[ir.Operation]
    caps: dict[str, ir.VesselCap]
    reagents: dict[str, dict]
    assumed_hardware_limits: list[dict]
    projection_notes: list[str]


def _bytes(source):
    if isinstance(source, bytes):
        raw = source
    elif isinstance(source, str) and source.lstrip("\ufeff \n\r\t").startswith(("<", "{", "[")):
        raw = source.encode("utf-8")
    else:
        with Path(source).open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("input exceeds 300000 bytes")
    return raw


def parse_xml(source):
    raw = _bytes(source)
    # Decode once, reject NUL-padded encodings, and give ElementTree Unicode only.
    text = raw.decode("utf-8-sig")
    if "\0" in text or re.search(r"<!\s*(DOCTYPE|ENTITY)", text, re.I):
        raise ValueError("forbidden XML declaration or encoding")
    try:
        return ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError("malformed XDL XML") from exc


def _number(value):
    if type(value) is int or isinstance(value, Fraction):
        return to_rat(value), ""
    if not isinstance(value, str):
        raise ValueError("missing XDL quantity")
    m = re.fullmatch(r"\s*([+-]?(?:\d+/\d+|\d*\.?\d+))\s*(.*?)\s*", value)
    if not m:
        raise ValueError(f"invalid XDL quantity {value!r}")
    unit = m[2].lower().replace(" ", "").replace("\u00b0", "").replace("\u00b5", "u")
    return Fraction(m[1]), unit


def _quantity(value, kind):
    n, unit = _number(value)
    if unit and unit not in _UNITS[kind]:
        raise ValueError(f"unexpected {kind} unit {unit!r}")
    if kind == "temp" and unit in ("", "c"):
        return n + Fraction(5463, 20)
    return n * _UNITS[kind].get(unit, 1)


def _hardware(graph, ids, defaults):
    if not isinstance(graph, (dict, list)):
        graph = json.loads(_bytes(graph), parse_float=Fraction)
    nodes = graph if isinstance(graph, list) else graph.get("nodes", graph.get("vessels", graph))
    if isinstance(nodes, list):
        by_id = {node["id"]: node for node in nodes}
        if len(by_id) != len(nodes):
            raise ValueError("duplicate graph node")
    else:
        by_id = nodes
    caps, assumptions = {}, []
    for v in sorted(ids):
        node = by_id.get(v, {})
        raw = {**node.get("properties", {}), **node}
        if "max_volume_mL" not in raw and raw.get("max_volume") is not None:
            raw["max_volume_mL"] = _quantity(raw["max_volume"], "volume")
        values = {}
        for name in DEFAULT_LIMITS:
            value = raw.get(name)
            if value is None:
                value = defaults[name]
                assumptions.append(dict(vessel_id=v, field=name, basis="XDL simulation default",
                                        value=value if type(value) is bool else rat_to_obj(value)))
            values[name] = value
        caps[v] = ir.VesselCap(**values)
    return caps, assumptions


def _expand(root, synthesis):
    templates = {e.attrib["id"]: e.find("Procedure") for e in root.findall("Blueprint")}
    params = {e.get("id"): e.get("value") for e in synthesis.findall("Parameters/Parameter")}
    remaining = 10000

    def visit(block, aliases, scale, stack):
        nonlocal remaining
        if block is None or len(stack) > 24:
            raise ValueError("missing or deeply nested procedure")
        for e in block:
            a = {k: aliases.get(v, v) for k, v in e.attrib.items()}
            count = int(a.get("repeats", 1))
            if not 1 <= count <= remaining:
                raise ValueError("invalid XDL repeat count")
            remaining -= count
            for _ in range(count):
                if e.tag in templates:
                    if e.tag in stack:
                        raise ValueError("cyclic blueprint")
                    proc = templates[e.tag]
                    factor = scale
                    if "equiv_amount" in a:
                        val = a["equiv_amount"]
                        base = re.sub(r"\s*/\s*eq$", "", proc.attrib["base_scale"])
                        factor = _quantity(params.get(val, val), "moles") / _quantity(base, "moles")
                    yield from visit(proc, a, factor, stack + (e.tag,))
                elif e.tag == "Repeat":
                    yield from visit(e, aliases, scale, stack + ("Repeat",))
                elif len(e):
                    raise ValueError(f"unsupported nested step {e.tag}")
                else:
                    yield e.tag, a, scale

    yield from visit(synthesis.find("Procedure"), {}, Fraction(1), ())


def _volume(value, scale, reagent, rules, declarations):
    if not isinstance(value, str):
        raise ValueError("missing XDL quantity")
    raw = re.sub(r"\s*/\s*eq$", "", value)
    factor = scale if raw != value else Fraction(1)
    _, unit = _number(raw)
    if unit in _UNITS["moles"]:
        moles = _quantity(raw, "moles") * factor
        if rules is not None and reagent in rules.reagents:
            return rules.reagent(reagent).volume(moles)
        concentration = declarations.get(reagent, {}).get("concentration")
        if concentration:
            c, u = _number(concentration)
            if u in ("mol/l", "m") and c > 0:
                return moles * 1000 / c
        raise ValueError(f"missing molar volume for {reagent}")
    if unit in _UNITS["mass"]:
        if rules is None:
            raise ValueError(f"missing density for {reagent}")
        density = rules.reagent(reagent).density_g_mL
        if density is None:
            raise ValueError(f"missing density for {reagent}")
        return _quantity(raw, "mass") * factor / density
    return _quantity(raw, "volume") * factor


def parse_xdl(source, hardware_graph=None, *, rules=None, defaults=None, projection=False):
    """Lower a Synthesis or XDL document. Projection records unsupported instrument actions.

    Supply a Rulebase for mass conversions and inventory-dependent quantities.
    Once a prefix fails, no subsequent instruction can change its verdict.
    """
    root = parse_xml(source)
    syntheses = [root] if root.tag == "Synthesis" else root.findall("Synthesis")
    if len(syntheses) != 1:
        raise ValueError("expected one synthesis")
    synthesis = syntheses[0]
    declarations = {e.get("name") or e.get("id"): dict(e.attrib)
                    for e in synthesis.findall("Reagents/Reagent")}
    ids = {e.attrib["id"] for e in synthesis.findall("Hardware/Component")}
    if len(synthesis.findall("Procedure")) != 1:
        raise ValueError("expected one procedure")
    steps = list(_expand(root, synthesis))
    for _, a, _ in steps:
        ids.update(val for k, val in a.items() if k in (
            "vessel", "from_vessel", "to_vessel", "dst_org", "dst_aq", "dst_cake", "dst_filtrate",
            "waste_phase_to_vessel", "filtrate_vessel", "cake_vessel"))
    caps, assumed = _hardware({} if hardware_graph is None else hardware_graph, ids,
                              {**DEFAULT_LIMITS, **(defaults or {})})
    ops, notes = [], []
    env = ir.Environment(caps, rules) if rules is not None else None
    states = ir.initial_state(env) if env else None
    failed = False

    def emit(op):
        nonlocal states, failed
        if len(ops) >= 10000:
            raise ValueError("expanded XDL exceeds operation limit")
        ops.append(op)
        if states is not None and not failed:
            outcome = ir.check_step(env, states, op, len(ops) - 1)
            if isinstance(outcome, ir.StepFailure):
                failed = True
            else:
                states = outcome

    def available(v, tag=None):
        if states is None:
            raise ValueError("inventory-dependent XDL step requires a reagent catalog")
        if failed:
            notes.append(f"{v}: unreachable inventory reference after rejection")
        if tag is None:
            return states[v].vol_mL
        return sum((rules.reagent(k).volume(n) for k, n in states[v].contents.items()
                    if rules.reagent(k).phase_tag == tag), Fraction())

    for tag, a, scale in steps:
        v = a.get("vessel", a.get("from_vessel"))
        r = a.get("reagent", a.get("solvent"))
        time = a.get("time", a.get("duration"))
        vol = a.get("volume", a.get("amount", a.get("mass")))
        temp = a.get("temp", a.get("temperature"))
        if tag in ("Add", "AddSolid", "Dissolve", "WashSolid"):
            amount = _volume(vol, scale, r, rules, declarations)
            if "rate" in a or "dispense_speed" in a:
                rate = _quantity(a.get("rate", a.get("dispense_speed")), "rate")
            elif time and tag != "Dissolve":
                rate = amount / _quantity(time, "time")
            else:
                rate = Fraction(1)
                notes.append(f"{tag} {v}: assumed 1 mL/min")
            emit(ir.Add(v, r, amount, rate))
            if tag == "Dissolve" and time:
                emit(ir.Stir(v, _quantity(time, "time")))
        elif tag == "Transfer":
            amount = available(v) if vol == "all" else _quantity(vol, "volume")
            emit(ir.Transfer(v, a["to_vessel"], amount))
            if "rinsing_volume" in a:
                count = int(a.get("rinsing_repeats", 1))
                if not 1 <= count <= 100 or len(ops) + count * 2 > 10000:
                    raise ValueError("invalid rinse count")
                rinse = _quantity(a["rinsing_volume"], "volume")
                notes.append(f"Transfer {v}: rinse addition assumed 1 mL/min")
                for _ in range(count):
                    emit(ir.Add(v, a["rinsing_solvent"], rinse, 1))
                    emit(ir.Transfer(v, a["to_vessel"], rinse))
        elif tag in ("HeatChill", "HeatChillToTemp"):
            if not time:
                notes.append(f"{tag} {v}: assumed 1 min")
            emit(ir.HeatChill(v, _quantity(temp, "temp"), _quantity(time or "1 min", "time")))
        elif tag in ("Stir", "StartStir", "StopStir", "Wait"):
            if tag in ("StartStir", "StopStir") and not time:
                notes.append(f"{tag} {v}: untimed stirring state marker")
                continue
            if not v and tag == "Wait":
                for vessel in sorted(ids):
                    emit(ir.Stir(vessel, _quantity(time, "time")))
            else:
                emit(ir.Stir(v, _quantity(time, "time")))
        elif tag == "Evaporate":
            removed = a.get("removed_vol_mL", vol)
            amount = available(v, "volatile") if removed in (None, "all") else _quantity(removed, "volume")
            if removed is None:
                notes.append(f"Evaporate {v}: assumed all volatile inventory")
            emit(ir.Evaporate(v, amount, _quantity(temp, "temp")))
        elif tag == "Separate":
            if "solvent_volume" in a:
                notes.append(f"Separate {v}: solvent addition assumed 1 mL/min")
                emit(ir.Add(v, r, _quantity(a["solvent_volume"], "volume"), 1))
            organic = a.get("dst_org", a.get("to_vessel"))
            aqueous = a.get("dst_aq", a.get("waste_phase_to_vessel"))
            if not aqueous and projection:
                aqueous = "solvent_waste" if "solvent_waste" in caps else v
                notes.append(f"Separate {v}: aqueous remainder routed to {aqueous}")
            split = a.get("split_vol_mL", vol)
            emit(ir.Separate(v, organic, aqueous, available(v, "aq") if split is None else _quantity(split, "volume")))
        elif tag == "Filter":
            if not a.get("dst_cake", a.get("cake_vessel")):
                raise ValueError("Filter requires a distinct cake destination")
            emit(ir.Filter(v, a.get("dst_filtrate", a.get("filtrate_vessel", a.get("to_vessel"))),
                           a.get("dst_cake", a.get("cake_vessel")),
                           _quantity(a.get("wash_volume", "0"), "volume"), a.get("wash_r", r)))
        elif tag == "CleanVessel":
            emit(ir.CleanVessel(v, r, _quantity(vol, "volume")))
        elif tag in ("Purge", "InertGas"):
            gas = a.get("atm", a.get("gas", "Inert")).lower()
            atm = {"inert": "Inert", "nitrogen": "Inert", "n2": "Inert", "argon": "Inert", "air": "Air"}
            if gas not in atm:
                raise ValueError("unknown purge atmosphere")
            emit(ir.Purge(v, atm[gas]))
        elif tag == "SetVent":
            emit(ir.SetVent(v, {"true": True, "false": False}[a["open"].lower()]))
        elif tag == "EnableJacket":
            emit(ir.EnableJacket(v, _quantity(temp, "temp")))
        elif projection and tag in ("ResetHandling", "FlowCellSampling", "DetermineNMRRatio",
                                     "PreparativeChromatography"):
            notes.append(f"Excluded instrument operation {tag}")
        else:
            raise ValueError(f"unsupported XDL operation {tag}")
    if not ops:
        raise ValueError("no executable steps")
    return ParsedProtocol(ops, caps, declarations, assumed, notes)


def compile_protocol(source, hardware_graph=None, *, rules, initial=None, defaults=None,
                     projection=False, **environment):
    """Parse the bounded projection and replay the typed trace."""
    parsed = parse_xdl(source, hardware_graph, rules=rules, defaults=defaults, projection=projection)
    env = ir.Environment(parsed.caps, rules, **environment)
    return parsed, ir.check_trace(env, parsed.ops, initial)
