"""Offline contract validation, protocol compilation, bench projection, wet-lab intake and falsification."""

import argparse
import json
import sys
from pathlib import Path

from . import (__version__, compile_dispatch_package, falsify_wetlab_observations,
               ingest_wetlab_return_bundle, validate_wetlab_return_bundle)
from .bridge import ChemlibCatalog, read_system_ref_v2, reconcile_system_ref_with_protocol
from .contracts import migrate_v1_to_v2, sha256_anchor, strict_loads, validate_contract
from .contracts.registry import V1_FROZEN_SCHEMAS, registry
from .contracts.v3_checks import _public_fields
from .core import RatInterval, parse_rat
from .engines.dispatch._binding import CONTEXT as DISPATCH_CONTEXT
from .engines.protocols import electrochem_cell as ec, reactor_thermal as rt


def _unique_fields(items):
    record = dict(items)
    if len(record) != len(items):
        raise ValueError("duplicate JSON field")
    return record


def _invalid_number(token):
    raise ValueError(f"invalid JSON number: {token}")


def _load(path):
    record = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_fields,
                        parse_constant=_invalid_number)
    if not isinstance(record, dict):
        raise ValueError("expected a JSON object")
    return record


def _json(data):
    return json.dumps(data, indent=2, allow_nan=False)


def _write(path, data):
    path.write_text(_json(data) + "\n", encoding="utf-8")


def _info(args):
    schemas = registry().schemas
    counts = registry().counts
    breakdown = " + ".join(f"{n} {version}" for version, n in counts.items())
    catalog = ChemlibCatalog()
    modules = len(catalog.modules)
    domains = ["electrochem_cell", "reactor_thermal", "synthesis_xdl"]
    return (dict(version=__version__, schemas={**counts, "total": len(schemas)},
                 chemlib_modules=modules, protocol_domains=domains, catalog_meta=catalog.catalog_meta),
            f"FormalChemLab {__version__}\nSchemas: {breakdown} = {len(schemas)}\n"
            f"Pinned Chemlib modules: {modules}\nProtocol domains: {', '.join(domains)}")


def _validate(args):
    record = _load(args.path)
    source = "FormalChemLab"
    if record.get("schema") == "system_ref@2":
        read_system_ref_v2(record)
        if args.system_id is not None:
            raise ValueError("external system_ref@2 has system_ref_id, no system_id")
        source = "FormalChemGen"
    else:
        validate_contract(record, system_id=args.system_id)
        if args.system_id is not None and record["schema"] in V1_FROZEN_SCHEMAS:
            raise ValueError(f"{record['schema']} has no system_id field; omit --system-id for v1 contracts")
    digest = sha256_anchor(record)
    return (dict(status="valid", schema=record["schema"], source=source, sha256=digest),
            f"Valid {source} {record['schema']}\nSHA256 (canonical JSON): {digest}")


def _migrate(args):
    allowed_tiers = set(registry().schemas["assumption_ledger@2"]["properties"]["provenance_tier"]["enum"])
    if args.provenance_tier not in allowed_tiers:
        raise ValueError(f"invalid provenance_tier {args.provenance_tier!r}; expected one of {sorted(allowed_tiers)}")
    raw = _load(args.path)
    schema_name = raw.get("schema")
    if schema_name in ("protocol_ag_contract@1", "fallback_event@1"):
        if raw.get("discrepancy_cert_id") is not None and args.discrepancy_cert_sha256 is None:
            raise ValueError(f"{schema_name} has non-null discrepancy_cert_id; pass --discrepancy-cert-sha256")
        if raw.get("discrepancy_cert_id") is None and args.discrepancy_cert_sha256 is not None:
            raise ValueError(f"{schema_name} has null discrepancy_cert_id; omit --discrepancy-cert-sha256")
    if schema_name == "fallback_event@1":
        if raw.get("ag_contract_id") is not None and args.ag_contract_sha256 is None:
            raise ValueError("fallback_event@1 has non-null ag_contract_id; pass --ag-contract-sha256")
        if raw.get("ag_contract_id") is None and args.ag_contract_sha256 is not None:
            raise ValueError("fallback_event@1 has null ag_contract_id; omit --ag-contract-sha256")
    record = migrate_v1_to_v2(
        raw,
        system_id=args.system_id,
        provenance_tier=args.provenance_tier,
        discrepancy_cert_sha256=args.discrepancy_cert_sha256,
        ag_contract_sha256=args.ag_contract_sha256,
    )
    validate_contract(record, system_id=args.system_id)
    if args.out:
        _write(args.out, record)
        return record, f"Wrote {record['schema']} to {args.out}"
    return record, _json(record)


def _demo_inputs(domain):
    if domain == "fixed-bed":
        fixed = dict(temperature_K=543, pressure_bar=90, space_velocity_per_h=35000)
        steps = [rt.catalyst_reduction(673, 300, 1), rt.pressurize_reactor(90),
                 rt.fixed_bed_catalysis(**fixed, duration_s=60), rt.depressurize_and_cool()]
        options = dict(system_id="bed-demo", operating_setpoints=fixed,
                       feed_material_ids=["CO2", "H2"], catalyst_material_ids=["CuMn_Al2O3"],
                       bed_temp_K=(540, 550), temp_ceiling_K=560, reduction_temp_ceiling_K=673,
                       reactor_pressure_bar=(85, 95), pressure_ceiling_bar=100,
                       max_thermal_drive_K=20, horizon_s=120, dwell_s=30)
        return rt.compile_fixed_bed_protocol, steps, options, "missing_depressurize_and_cool"

    fixed = dict(temperature_K="333", feed_electrolyte="1M_KOH")
    steps = [ec.electrolyte_dosing("50"), ec.electrode_conditioning("60")]
    if domain == "pulsed":
        steps.append(ec.pulsed_chronoamperometry("3.8", "70", "2.0", "20", "2"))
        options = dict(domain_profile="electrochem_mea", cell_voltage_V=("2.0", "3.8"),
                       measured_telemetry_channels=("cell_voltage_V", "current_density_A_cm2"),
                       voltage_ceiling_V="4.2", horizon_s="180", dwell_s="10")
    else:
        fixed["current_density_A_cm2"] = "1/2"
        steps.extend([ec.lsv_polarization("1.2", "1.8", "1/100"),
                      ec.chronopotentiometry("1/2", "60"), ec.eis_sweep("1/10", "10000")])
        options = dict(cell_voltage_V=("1.1", "1.9"), voltage_ceiling_V="2.2",
                       horizon_s="200", dwell_s="30")
    steps.append(ec.safe_cell_shutdown())
    options.update(system_id="cell-demo", operating_setpoints=fixed)
    return ec.compile_protocol, steps, options, "missing_safe_shutdown"


def _demo(args):
    domain = args.domain
    compiler, steps, options, fault = _demo_inputs(domain)
    options.update(spec_id=domain + "-spec", cert_id=domain + "-cert", contract_id=domain + "-ag",
                   provenance_tier="simulated_benchmark")
    records = compiler(steps, **options)
    for record in records:
        validate_contract(record, system_id=options["system_id"])
    cert = records[1]
    if cert["verdict"] != "compiled_safe":
        raise ValueError("demo failed static verification")
    try:
        compiler(steps[:-1], **options)
    except ValueError as error:
        if str(error) != fault:
            raise
    else:
        raise ValueError("compiler accepted missing shutdown")
    schemas = [record["schema"] for record in records]
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        for record in records:
            _write(args.out / (record["schema"].split("@")[0] + ".json"), record)
    return (dict(domain=domain, verdict=cert["verdict"], provenance_tier=cert["provenance_tier"],
                 lean_status=cert["lean_status"], validated=schemas, rejected_fault=fault),
            f"{domain}: {cert['verdict']} (static checks, provenance: {cert['provenance_tier']}, "
            f"Lean: {cert['lean_status']})\nValidated: {', '.join(schemas)}\nRejected fault: {fault}")


def _reconcile(args):
    result = reconcile_system_ref_with_protocol(_load(args.system_ref), _load(args.protocol))
    if args.out:
        _write(args.out, result)
    pairs = [f"{row['pair_id']} ({row['status']})" for row in result["incompatibility_evidence"]]
    return result, (f"Protocol admissible: {result['protocol_admissible']}\n"
                    f"Material mismatches: {_json(result['material_mismatches'])}\n"
                    f"Barrier gaps: {_json(result['barrier_gaps'])}\n"
                    f"Incompatibility evidence: {', '.join(pairs) or 'none'}")


def _load_v3(path):
    data = strict_loads(path.read_bytes())
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    return data


_PROTOCOL_COMPILERS = {
    "electrochem_cell": ec.compile_protocol,
    "reactor_thermal": rt.compile_fixed_bed_protocol,
}
_DISPATCH_FIELDS = ("protocol_spec", "protocol_cert", "protocol_ag_contract",
                    "bench_capability", "compile_inputs", "safety_assumptions_complete")


def _write_records(directory, records):
    directory.mkdir(parents=True, exist_ok=True)
    for name, record in records.items():
        _write(directory / f"{name}.json", record)


def _protocol_compile(args):
    inputs = _load_v3(args.inputs)
    # Static @2 compilation also supports simulated protocols with fixture IDs.
    _public_fields(inputs, allow_test_fixtures=True)
    arguments = {key: value for key, value in inputs.items() if key not in DISPATCH_CONTEXT}
    spec, cert, ag = _PROTOCOL_COMPILERS[args.domain](**arguments)
    result = dict(protocol_spec=spec, protocol_cert=cert, protocol_ag_contract=ag)
    for record in result.values():
        validate_contract(record, system_id=spec["system_id"])
    if args.out:
        _write_records(args.out, result)
    return result, f"{args.domain}: {cert['verdict']}"


def _dispatch(args):
    paths = [getattr(args, name) for name in _DISPATCH_FIELDS]
    if args.bundle:
        if any(paths):
            raise ValueError("--bundle cannot be combined with separate input files")
        request = _load_v3(args.bundle)
        if "allow_test_fixtures" in request:
            raise ValueError("fixture permission requires the CLI flag --allow-test-fixtures")
        if "now" in request and not args.allow_test_fixtures:
            raise ValueError("clock overrides require --allow-test-fixtures")
        for name in _DISPATCH_FIELDS:
            if not isinstance(request.get(name), dict):
                raise ValueError(f"expected an object for {name}")
    else:
        if not all(paths):
            raise ValueError("provide spec, cert, ag, bench, --compile-inputs and --assumptions or --bundle")
        request = {key: _load_v3(path) for key, path in zip(_DISPATCH_FIELDS, paths)}
    # Some source fields only survive projection as digests.
    _public_fields(request, args.allow_test_fixtures)
    result = compile_dispatch_package(**request, allow_test_fixtures=args.allow_test_fixtures)
    if args.out:
        _write(args.out, result)
    reasons = ", ".join(row["code"] for row in result["blocked_reasons"])
    return result, (f"Projection: {result['projection_status']} (human approval required)\n"
                    f"Reasons: {reasons or 'none'}\nPackage: {result['package_id']}")


def _wetlab_validate(args):
    report = validate_wetlab_return_bundle(
        _load_v3(args.bundle), verified_at=args.verified_at, allow_test_fixtures=args.allow_test_fixtures)
    return report, (f"Structurally valid bundle: {report['bundle_id']}\n"
                    f"Events: {len(report['new_event_digests'])}")


def _wetlab_ingest(args):
    if args.verified_at is not None and not args.allow_test_fixtures:
        raise ValueError("clock overrides require --allow-test-fixtures")
    intake = ingest_wetlab_return_bundle(
        _load_v3(args.bundle), dataset_license=args.license, private_custody_receipt_ref=args.custody_ref,
        verified_at=args.verified_at, allow_test_fixtures=args.allow_test_fixtures)
    if args.out_dir:
        _write_records(args.out_dir, intake)
    return intake, (f"Observations: {len(intake['observations'])}\n"
                    f"Custody: {intake['receipt']['custody_gate_status']}")


def _interval(value):
    if isinstance(value, list) and len(value) == 2:
        lo, hi = value
    elif isinstance(value, dict) and value.keys() == {"lo", "hi"}:
        lo, hi = value["lo"], value["hi"]
    else:
        raise ValueError("expected an exact interval [lo, hi] or {lo, hi}")
    return RatInterval(parse_rat(lo), parse_rat(hi))


def _wetlab_falsify(args):
    request = _load_v3(args.bundle)
    if "allow_unattested_fixture_simulation" in request:
        raise ValueError("fixture permission requires the CLI flag --allow-test-fixtures")
    _public_fields(request, args.allow_test_fixtures)
    if not isinstance(request.get("models"), dict):
        raise ValueError("expected an object for models")
    if "designs" in request and not isinstance(request["designs"], list):
        raise ValueError("expected an array for designs")
    for model in request["models"].values():
        model["prediction"] = _interval(model["prediction"])
    for design in request.get("designs", ()):
        for envelope in design["envelopes"].values():
            for quantity, bounds in envelope.items():
                envelope[quantity] = _interval(bounds)
    result = falsify_wetlab_observations(
        **request, allow_unattested_fixture_simulation=args.allow_test_fixtures)
    if args.out_dir:
        names = ("discrepancy_certs", "falsification_oed", "discovery_feedback")
        records = {name: result[name] for name in names}
        _write_records(args.out_dir, {"result": result, **records})
    return result, (f"Falsified: {len(result['falsified_ref_ids'])}\n"
                    f"Inconsistent at coverage: {len(result['inconsistent_at_coverage'])}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="formalchemlab", description=__doc__)
    commands = parser.add_subparsers(required=True)

    def command(name, handler, help_text):
        sub = commands.add_parser(name, help=help_text, description=help_text)
        sub.add_argument("--json", action="store_true", help="print machine-readable JSON")
        sub.set_defaults(handler=handler)
        return sub

    command("info", _info, "Show version, schemas, catalog and protocol domains.")
    validate = command("validate", _validate, "Validate a contract or external FormalChemGen system_ref@2.")
    validate.add_argument("path", type=Path, metavar="path.json")
    validate.add_argument("--system-id", metavar="ID", help="check the expected contract system ID")
    migrate = command("migrate", _migrate, "Upgrade a v1 contract and print JSON unless --out is given.")
    migrate.add_argument("path", type=Path, metavar="path.json")
    migrate.add_argument("--system-id", required=True, metavar="ID")
    migrate.add_argument("--provenance-tier", required=True, metavar="TIER", help="tier for untagged records")
    migrate.add_argument("--discrepancy-cert-sha256", metavar="HEX64",
                         help="SHA-256 digest of linked discrepancy cert for protocol_ag_contract@1")
    migrate.add_argument("--ag-contract-sha256", metavar="HEX64",
                         help="SHA-256 digest of linked A-G contract for fallback_event@1")
    demo = command("demo-protocol", _demo, "Compile a simulated protocol and check shutdown rejection.")
    demo.add_argument("--domain", required=True, choices=("electrochem", "pulsed", "fixed-bed"))
    demo.add_argument("--out", type=Path, metavar="DIR", help="write all three contracts")
    reconcile = command("reconcile", _reconcile, "Compare a FormalChemGen system reference with a protocol.")
    reconcile.add_argument("system_ref", type=Path, metavar="system_ref.json")
    reconcile.add_argument("protocol", type=Path, metavar="protocol_ag_contract.json")
    protocol = command("protocol-compile", _protocol_compile, "Compile and validate all three protocol contracts.")
    protocol.add_argument("--domain", required=True, choices=tuple(_PROTOCOL_COMPILERS))
    protocol.add_argument("--inputs", type=Path, required=True, metavar="INPUTS_JSON")
    protocol.add_argument("--out", type=Path, metavar="DIR", help="write all three contracts")
    dispatch = command("dispatch-compile", _dispatch, "Project a protocol without actuating a bench.")
    for field, label in zip(_DISPATCH_FIELDS[:4], ("spec", "cert", "ag", "bench_capability")):
        dispatch.add_argument(field, type=Path, nargs="?", metavar=label + ".json")
    dispatch.add_argument("--compile-inputs", type=Path, metavar="inputs.json")
    dispatch.add_argument("--assumptions", dest="safety_assumptions_complete", type=Path,
                          metavar="assumptions.json")
    dispatch.add_argument("--bundle", type=Path, metavar="req.json",
                          help="single object with compile_dispatch_package keyword arguments")
    check = command("wetlab-validate", _wetlab_validate, "Check a return bundle without replay state.")
    check.add_argument("--verified-at", metavar="ISO")
    ingest = command("wetlab-ingest", _wetlab_ingest, "Build observations and a structural intake receipt.")
    ingest.add_argument("--license", required=True)
    ingest.add_argument("--custody-ref")
    ingest.add_argument("--verified-at", metavar="ISO", help="override verification time for test fixtures only")
    ingest.add_argument("--out-dir", type=Path, help="write observations.json and receipt.json")
    falsify = command("wetlab-falsify", _wetlab_falsify, "Evaluate models against receipt-bound observations.")
    falsify.add_argument("--out-dir", type=Path, metavar="DIR", help="write result, certificates, OED and feedback")
    for sub in (check, ingest, falsify):
        sub.add_argument("bundle", type=Path, metavar="bundle.json")
    for sub in (dispatch, check, ingest, falsify):
        sub.add_argument("--allow-test-fixtures", action="store_true",
                         help="accept fixture: identifiers for offline simulations")
    for sub in (migrate, reconcile, dispatch):
        sub.add_argument("--out", type=Path, help="write result to a JSON file")

    args = parser.parse_args(argv)
    try:
        result, summary = args.handler(args)
        print(_json(result) if args.json else summary)
    except (OSError, ValueError, TypeError, ArithmeticError, LookupError, AttributeError, RecursionError) as error:
        # File errors can include private filesystem paths.
        message = str(error)
        if isinstance(error, OSError) and error.filename and args.handler in (
                _protocol_compile, _wetlab_ingest, _wetlab_falsify):
            message = error.strerror
        print(_json({"error": message}) if args.json else f"error: {message}", file=sys.stderr)
        return 1
    return 0
