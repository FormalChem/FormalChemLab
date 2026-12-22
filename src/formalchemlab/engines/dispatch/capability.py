"""Load public capability snapshots without contacting a bench."""

from copy import deepcopy
from datetime import UTC, datetime

from formalchemlab.contracts import strict_loads, validate_contract

# A native operation name always takes precedence over its portable equivalent.
PRIMITIVES = {
    "electrolyte_dosing": "dispense_liquid",
    "electrode_conditioning": "condition_electrode",
    "lsv_polarization": "linear_sweep",
    "chronopotentiometry": "hold_current",
    "pulsed_chronoamperometry": "pulse_voltage",
    "eis_sweep": "impedance_spectrum",
    "safe_cell_shutdown": "shutdown",
    "catalyst_reduction": "reduce_catalyst",
    "pressurize_reactor": "pressurize",
    "fixed_bed_catalysis": "thermal_hold",
    "depressurize_and_cool": "depressurize_and_cool",
}


def utc_now(now):
    if now is None:
        return datetime.now(UTC)
    if isinstance(now, str):
        now = datetime.fromisoformat(now)
    if not isinstance(now, datetime) or now.utcoffset() is None:
        raise ValueError("expected a timezone-aware timestamp")
    return now.astimezone(UTC)


class StaleCapability(ValueError):
    """A structurally valid snapshot has reached its expiry time."""

    def __init__(self, record):
        super().__init__("blocked_stale_capability")
        self.record = record


def load_bench_capability(payload, *, now=None, allow_test_fixtures=False):
    """Return a detached validated record. Expiry is a dispatch rejection."""
    record = strict_loads(payload) if isinstance(payload, (str, bytes)) else deepcopy(payload)
    if not isinstance(record, dict) or record.get("schema") != "bench_capability@1":
        raise ValueError("expected bench_capability@1")
    # Includes self digest, manual subset, step/limit references and profile checks.
    validate_contract(record, allow_test_fixtures=allow_test_fixtures)
    for operation in record["supported_step_types"]:
        if operation.strip() != operation:
            raise ValueError("invalid step primitive")
    for limits in record["step_parameter_limits"].values():
        for limit in limits:
            if limit["parameter"] == "current_mA" and limit["unit"] != "mA":
                raise ValueError("inconsistent current unit")
    for limit in record["global_safety_limits"] + record["measurement_channels"]:
        if limit["quantity"] == "current_mA" and limit["unit"] != "mA":
            raise ValueError("inconsistent current unit")
    expiry = record["valid_until"]
    if expiry is not None and utc_now(now) >= datetime.fromisoformat(expiry):
        raise StaleCapability(record)
    return record
