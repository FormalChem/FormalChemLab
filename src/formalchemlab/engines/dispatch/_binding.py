"""Bind the source artifacts and replay the exact domain compiler invocation."""

from fractions import Fraction
from pathlib import Path
from subprocess import check_output

from formalchemlab.contracts import canonical_bytes, sha256_anchor, validate_contract
from formalchemlab.core import RatInterval, canonical_rat
from formalchemlab.engines.protocols import electrochem_cell, reactor_thermal

# These declarations accompany the call and must never override compiler arguments.
CONTEXT = frozenset({
    "producer_commit_sha", "target_bench_id", "barrier_requirements", "contact_pair_ids",
    "manual_parameters_required", "manual_parameters_filled",
})
PARTS = ("spec", "cert", "ag_contract")


def producer_commit(inputs):
    if "producer_commit_sha" in inputs:
        return inputs["producer_commit_sha"]
    root = Path(__file__).resolve().parents[4]
    if not (root / ".git").exists():
        raise ValueError("installed builds need producer_commit_sha in compile_inputs")
    return check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()


def exact_json(value):
    """Normalize Python compiler argument types before binding or replay."""
    if isinstance(value, RatInterval):
        return [canonical_rat(value.lo), canonical_rat(value.hi)]
    if isinstance(value, Fraction):
        return canonical_rat(value)
    if isinstance(value, (tuple, list)):
        return [exact_json(x) for x in value]
    if isinstance(value, dict):
        return {key: exact_json(x) for key, x in value.items()}
    return value


def digest(record):
    return sha256_anchor(canonical_bytes(record))


def source_refs(records, bench, allow_test_fixtures):
    refs = {}
    for key, record, field in zip(PARTS, records, ("spec_id", "cert_id", "contract_id"), strict=True):
        name = "protocol_" + key
        if record.get("schema") != name + "@2":
            raise ValueError("expected " + name + "@2")
        validate_contract(record, allow_test_fixtures=allow_test_fixtures)
        refs[name] = dict(id=record[field], sha256=digest(record))
    refs["bench_capability"] = dict(id=bench["capability_id"], sha256=digest(bench))
    return refs


def _compile(domain, arguments):
    compiler = {"electrochem_cell": electrochem_cell.compile_protocol,
                "reactor_thermal": reactor_thermal.compile_fixed_bed_protocol}.get(domain)
    if compiler is None:
        return None
    try:
        return compiler(**arguments)
    except Exception:
        # A failed compiler cannot grant authority. Never export exception text.
        return None


def bind(records, refs, inputs, assumptions, actual_steps, changed, filled, report):
    domain = records[0]["protocol_domain"]
    if not isinstance(assumptions, dict) or any(
            key not in inputs or canonical_bytes(inputs[key]) != canonical_bytes(value)
            for key, value in assumptions.items()):
        raise ValueError("safety assumptions outside compile inputs")
    ceilings = {
        "electrochem_cell": ("voltage_ceiling_V",),
        "reactor_thermal": ("reduction_temp_ceiling_K", "temp_ceiling_K", "pressure_ceiling_bar"),
    }
    if not actual_steps or any(assumptions.get(k) is None for k in ceilings.get(domain, ())):
        report(1, "Missing steps or safety ceilings")

    arguments = {k: v for k, v in inputs.items() if k not in CONTEXT}
    # The certificate alone does not identify the arguments or the step parameters.
    original = _compile(domain, arguments)
    if (not original or original[1]["verdict"] != "compiled_safe"
            or canonical_bytes(list(original)) != canonical_bytes(list(records))):
        report(1, "Source artifacts do not match a safe compiler invocation")

    triggered = changed or filled or original is None
    binding = dict(compiler_domain=domain, compile_inputs_canonical=inputs,
                   compile_inputs_sha256=digest(inputs), safety_assumptions_complete=assumptions,
                   recompile_triggered=triggered, recompile_verdict="not_needed")
    for part in PARTS:
        name = "protocol_" + part
        binding[name + "_sha256"] = refs[name]["sha256"]
    for part in ("inputs", *PARTS):
        binding[f"recompiled_{part}_sha256"] = None
    if triggered:
        attempted = dict(arguments, steps=actual_steps)
        anchor = digest(attempted)
        binding["recompiled_inputs_sha256"] = anchor
        result = _compile(domain, attempted)
        safe = result is not None and result[1]["verdict"] == "compiled_safe"
        binding["recompile_verdict"] = "compiled_safe" if safe else "rejected"
        if not safe:
            report(1, "Domain compiler rejected the projected inputs")
        for index, part in enumerate(PARTS):
            # The schema requires all four digests even when no artifacts exist.
            # Bind each absent output to its typed rejection and the attempted inputs.
            artifact = result[index] if result else dict(
                missing_output=part, verdict="rejected", inputs_sha256=anchor)
            binding[f"recompiled_{part}_sha256"] = digest(artifact)
    return binding
