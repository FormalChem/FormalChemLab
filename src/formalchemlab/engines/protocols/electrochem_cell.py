"""Declarative, non-actuating cell operations and exact monitoring handoff."""

from copy import deepcopy

from formalchemlab.contracts import validate_contract
from formalchemlab.contracts.registry import validate_material_ids
from formalchemlab.core.intervals import Interval
from formalchemlab.core.rationals import canonical_rat as rat, parse_rat as q

_UNITS = {"volume_mL": "mL", "duration_s": "s", "cell_voltage_V": "V",
          "operating_voltage_V": "V", "operating_duration_s": "s",
          "regeneration_voltage_V": "V", "regeneration_duration_s": "s", "cycles": "1",
          "current_density_A_cm2": "A/cm^2", "frequency_Hz": "Hz", "scan_rate_V_s": "V/s"}
_FIELDS = {
    "electrolyte_dosing": ("volume_mL",),
    "electrode_conditioning": ("duration_s",),
    "lsv_polarization": ("cell_voltage_V", "scan_rate_V_s"),
    "chronopotentiometry": ("current_density_A_cm2", "duration_s"),
    "pulsed_chronoamperometry": ("operating_voltage_V", "operating_duration_s",
                                 "regeneration_voltage_V", "regeneration_duration_s", "cycles"),
    "eis_sweep": ("frequency_Hz",),
    "safe_cell_shutdown": (),
}


def _step(operation, **parameters):
    rows = []
    for name, value in parameters.items():
        iv = value if isinstance(value, Interval) else Interval.point(value)
        rows.append(dict(name=name, lo=rat(iv.lo), hi=rat(iv.hi), unit=_UNITS[name]))
    return dict(operation=operation, parameters=rows)


def electrolyte_dosing(volume_mL):
    return _step("electrolyte_dosing", volume_mL=volume_mL)


def electrode_conditioning(duration_s):
    return _step("electrode_conditioning", duration_s=duration_s)


def lsv_polarization(start_V, stop_V, scan_rate_V_s):
    return _step("lsv_polarization", cell_voltage_V=Interval(start_V, stop_V),
                 scan_rate_V_s=scan_rate_V_s)


def chronopotentiometry(current_density_A_cm2, duration_s):
    return _step("chronopotentiometry", current_density_A_cm2=current_density_A_cm2,
                 duration_s=duration_s)


def pulsed_chronoamperometry(operating_voltage_V, operating_duration_s,
                             regeneration_voltage_V, regeneration_duration_s, cycles=1):
    return _step("pulsed_chronoamperometry",
                 operating_voltage_V=operating_voltage_V,
                 operating_duration_s=operating_duration_s,
                 regeneration_voltage_V=regeneration_voltage_V,
                 regeneration_duration_s=regeneration_duration_s,
                 cycles=cycles)


def eis_sweep(low_Hz, high_Hz):
    return _step("eis_sweep", frequency_Hz=Interval(low_Hz, high_Hz))


def safe_cell_shutdown():
    return _step("safe_cell_shutdown")


def _parameters(step):
    op = step["operation"]
    rows = step["parameters"]
    if op not in _FIELDS or sorted(row["name"] for row in rows) != sorted(_FIELDS[op]):
        raise ValueError("unknown operation or invalid parameter inventory")
    result = {}
    for row in rows:
        name = row["name"]
        iv = Interval(row["lo"], row["hi"])
        if row["unit"] != _UNITS[name]:
            raise ValueError("incorrect parameter unit")
        if name in ("cell_voltage_V", "frequency_Hz"):
            if not iv.width() or (name == "frequency_Hz" and iv.lo <= 0):
                raise ValueError("invalid sweep range")
        elif name == "cycles" and (iv.lo.denominator != 1 or iv.lo < 1):
            raise ValueError("expected positive integer cycles")
        elif iv.width() or (name != "current_density_A_cm2" and iv.lo <= 0):
            raise ValueError("expected positive fixed quantity")
        result[name] = iv
    return result


def validate_steps(steps, *, voltage_range, current_density_A_cm2=None, horizon_s, dwell_s):
    """Validate one dosing/conditioning cycle with one or more measurement steps.

    Horizon covers the monitored hold, excluding preparation and shutdown.
    """
    horizon = None if horizon_s is None else q(horizon_s)
    dwell = q(dwell_s)
    if dwell <= 0 or (horizon is not None and horizon < dwell):
        raise ValueError("invalid monitoring horizon or dwell")
    ops = [step["operation"] for step in steps]
    if not ops or ops[0] != "electrolyte_dosing":
        raise ValueError("missing_electrolyte_dosing")
    if len(ops) < 2 or ops[1] != "electrode_conditioning":
        raise ValueError("unconditioned_cell_operation")
    if ops[-1] != "safe_cell_shutdown":
        raise ValueError("missing_safe_shutdown")
    measurements = ("chronopotentiometry", "pulsed_chronoamperometry", "lsv_polarization", "eis_sweep")
    if len(ops) < 4 or any(op not in measurements for op in ops[2:-1]):
        raise ValueError("invalid cell measurement sequence")
    elapsed = 0
    for step in steps:
        params = _parameters(step)
        if "cell_voltage_V" in params:
            if not voltage_range.contains(params["cell_voltage_V"]):
                raise ValueError("voltage_limit_violation")
            elapsed += params["cell_voltage_V"].width() / params["scan_rate_V_s"].lo
        if step["operation"] == "pulsed_chronoamperometry":
            operating = params["operating_voltage_V"]
            regeneration = params["regeneration_voltage_V"]
            if (voltage_range.lo < 0 or not voltage_range.contains(operating)
                    or not voltage_range.contains(regeneration)):
                raise ValueError("voltage_limit_violation")
            if operating.lo == regeneration.lo:
                raise ValueError("degenerate_pulse_voltages")
            operating_s = params["operating_duration_s"].lo
            regeneration_s = params["regeneration_duration_s"].lo
            if operating_s < dwell or regeneration_s < dwell:
                raise ValueError("hold shorter than dwell")
            elapsed += params["cycles"].lo * (operating_s + regeneration_s)
        if "current_density_A_cm2" in params:
            if (current_density_A_cm2 is None
                    or params["current_density_A_cm2"].lo != q(current_density_A_cm2)):
                raise ValueError("current_density_limit_violation")
            duration = params["duration_s"].lo
            if duration < dwell:
                raise ValueError("hold shorter than dwell")
            elapsed += duration
    if horizon is not None and elapsed > horizon:
        raise ValueError("measurement duration exceeds horizon")


def compile_protocol(steps, *, system_id, spec_id, cert_id, contract_id, provenance_tier,
                     operating_setpoints, cell_voltage_V, voltage_ceiling_V, horizon_s, dwell_s,
                     measured_telemetry_channels=("cell_voltage_V",),
                     domain_profile="electrochem_water_electrolysis",
                     runtime_assumptions=(), fallback_policy="step_down_current_and_open_circuit",
                     discrepancy_cert_id=None, discrepancy_cert_sha256=None,
                     current_density_limits=None, temperature_limits_K=None,
                     feed_material_ids=None, electrode_material_ids=None, max_transmembrane_dp_bar=None):
    """Return (spec, certificate, handoff) after successful static checks only.

    Supply limits and voltage windows as (lo, hi) pairs or core intervals.
    cell_voltage_V defines the allowed voltage envelope, not a time trajectory.
    current_density_A_cm2 is optional only for potentiostatic protocols with
    pulsed_chronoamperometry and no chronopotentiometry.
    Fixed setpoints are assumptions, never inferred measurements.
    """
    def window(value):
        return value if isinstance(value, Interval) else Interval(*value)

    common = dict(system_id=system_id, provenance_tier=provenance_tier)
    pack = dict(domain_profile=domain_profile, primitive_pack="electrochem_cell")
    spec = dict(common, **pack, schema="protocol_spec@2", spec_id=spec_id,
                protocol_domain="electrochem_cell", steps=deepcopy(list(steps)))
    validate_contract(spec)
    has_galvanostatic = any(s["operation"] == "chronopotentiometry" for s in spec["steps"])
    has_pulse = any(s["operation"] == "pulsed_chronoamperometry" for s in spec["steps"])
    fixed = dict(operating_setpoints)
    required = {"temperature_K", "feed_electrolyte"}
    allowed = required | {"current_density_A_cm2"}
    if not has_pulse or has_galvanostatic:
        required = allowed
    if not required <= fixed.keys() <= allowed:
        raise ValueError("invalid operating setpoints for measurement sequence")
    for field, ids in (("feed_material_ids", feed_material_ids),
                       ("electrode_material_ids", electrode_material_ids)):
        if ids is not None:
            if isinstance(ids, tuple):
                ids = list(ids)
            validate_material_ids(ids)
            fixed[field] = ids.copy()
    dp_limit = None if max_transmembrane_dp_bar is None else q(max_transmembrane_dp_bar)
    if dp_limit is not None and dp_limit < 0:
        raise ValueError("negative transmembrane pressure limit")
    if "current_density_A_cm2" in fixed:
        current = q(fixed["current_density_A_cm2"])
        if current_density_limits is not None and not window(current_density_limits).contains(current):
            raise ValueError("current_density_limit_violation")
        fixed["current_density_A_cm2"] = rat(current)
    else:
        current = None
        if current_density_limits is not None:
            raise ValueError("current_density_limits requires fixed current_density_A_cm2")
    temp = q(fixed["temperature_K"])
    if temp <= 0 or (temperature_limits_K is not None and not window(temperature_limits_K).contains(temp)):
        raise ValueError("temperature_out_of_bounds")
    fixed["temperature_K"] = rat(temp)
    channels = list(measured_telemetry_channels)
    if "cell_voltage_V" not in channels or len(set(channels)) != len(channels) or set(channels) & fixed.keys():
        raise ValueError("expected distinct measured channels including cell voltage")
    voltage = window(cell_voltage_V)
    if (has_pulse and voltage.lo < 0) or voltage.hi >= q(voltage_ceiling_V):
        raise ValueError("voltage_limit_violation")
    validate_steps(spec["steps"], voltage_range=voltage, current_density_A_cm2=current,
                   horizon_s=horizon_s, dwell_s=dwell_s)
    cert = dict(common, schema="protocol_cert@2", spec_id=spec_id, cert_id=cert_id,
                protocol_domain="electrochem_cell", verdict="compiled_safe", steps_total=len(spec["steps"]),
                first_failing_step=None, violated_invariants=[], counterexample_witness=None,
                lean_theorem_name=None, lean_status="not_run", proof_decl_ref=None, lean_file_sha256=None)
    validate_contract(cert)
    envelope = dict(horizon_s=None if horizon_s is None else rat(horizon_s), dwell_s=rat(dwell_s),
                    cell_voltage_V=dict(lo=rat(voltage.lo), hi=rat(voltage.hi), unit="V"),
                    invariant_set=[dict(channel="cell_voltage_V", kind="upper_safety_ceiling",
                                        bound=rat(voltage_ceiling_V), unit="V")])
    if dp_limit is not None:
        envelope["max_transmembrane_dp_bar"] = rat(dp_limit)
    ag = dict(common, **pack, schema="protocol_ag_contract@2", contract_id=contract_id,
              discrepancy_cert_id=discrepancy_cert_id, discrepancy_cert_sha256=discrepancy_cert_sha256,
              operating_setpoints=fixed, measured_telemetry_channels=channels, operating_envelope=envelope,
              runtime_assumptions=list(runtime_assumptions), fallback_policy=fallback_policy)
    validate_contract(ag)
    return spec, cert, ag
