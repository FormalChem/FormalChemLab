"""Exact Case 3A census, controlled perturbations and concrete Lean certificates."""

import csv
import io
import json
import os
import re
import subprocess
import tempfile
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
from random import Random

from .contracts_m3 import validate_m0_record, validate_run_bundle
from .guard_stoich_barrier import (
    Reaction,
    check_stoichiometry_charge,
    check_unbalanceable_row_witness,
    evaluate_and_project_barrier_enthalpy,
    naive_clip_after_affine,
    parse_reaction_smiles,
)
from .rational_linalg import rat_to_obj

ROOT = Path(__file__).resolve().parents[1]
LEAN = ROOT / "lean" / "GeneratedGuardCertA.lean"
NAMESPACE = "FormalChemLab.M3.CertA"
REAL = "real_dft_benchmark"
SYNTH = "synthetic_perturbation_over_real_data"
AFFINE, CONE = "affine_only", "nonnegative_cone"
REJECT = "rejected_hard_invariant"
REPAIR = "repaired_certified"


def _bundle(manifest, digest):
    anchor = {
        "schema": "mechanism_ref@1", "mechanism_ref_id": "m3a-wb97xd3-slice200",
        "name": "wb97xd3 elementary reactions", "family": "elementary_kinetics",
        "source_type": "standalone_literature", "sibling_repo_ref": "doi:" + manifest["doi"],
        "graph_sha256": None, "spec_sha256": None, "equation_sha256": None,
        "module_prefix": None, "required_theorems": [],
        "screen_status": "not_applicable", "cert_status": "not_run",
    }
    specs = []
    for mode in ("exact_integer", AFFINE, CONE):
        discrete = mode == "exact_integer"
        specs.append({
            "schema": "guardrail_spec@1", "spec_id": "m3a-" + mode,
            "invariant_class": "stoichiometry_charge" if discrete else "barrier_enthalpy_cone",
            "epistemic_mode": mode, "repair_policy": "filter_only" if discrete else "certified_projection",
            "mechanism_ref_id": anchor["mechanism_ref_id"], "graph_sha256": None, "molecule_id": None,
            "domain_parameters": {"source_type": anchor["source_type"],
                                  "units": "atom counts and charge" if discrete else manifest["units"]},
            "tolerances": {"residual_sq_tolerance": rat_to_obj(0), "quadrature_tolerance": None,
                           "curl_ratio_sq_tolerance": None},
            "input_manifest_sha256": digest,
        })
    return {"mechanism_refs": [anchor], "specs": specs, "certs": []}


def _validate(bundle):
    validate_run_bundle(**bundle)
    # The reference has no rational fields. Replay an actual string interval too,
    # keeping this unrelated compatibility pair separate from the DFT anchor.
    source = ROOT.parent / "m1_uncertainty" / "reports" / "target_c_audit.json"
    records = json.loads(source.read_text())["full"]["contracts"]
    interval = next(p for p in records["parameter_intervals"] if p["parameter"] == "Ea_over_R")
    reused = [records["mechanism_ref"], interval]
    for record in reused:
        validate_m0_record(record["schema"], record)
    return reused


def _cert(bundle, mode, idx, variant, result, integers, rationals=None):
    spec = next(s for s in bundle["specs"] if s["epistemic_mode"] == mode)
    kind = {"pass": "pass_zero_residual", REJECT: "violation_witness", REPAIR: "kkt_projection"}
    cert = {
        "schema": "guardrail_cert@1", "cert_id": f"m3a-{idx}-{variant}-{mode}",
        "spec_id": spec["spec_id"], "invariant_class": spec["invariant_class"],
        "verdict": result["verdict"], "provenance_tier": REAL if variant == "raw" else SYNTH,
        "lean_status": "not_run", "lean_theorem_name": None,
        "witness_payload": {
            "witness_kind": kind[result["verdict"]], "summary": f"wb97xd3 row {idx}, {variant}, {mode}",
            "integer_witnesses": {"idx": idx, "variant": variant, **integers},
            "rational_witnesses": rationals or {},
        },
    }
    for key in ("raw_residual_sq", "projected_residual_sq", "projection_displacement_sq"):
        cert[key] = None if result[key] is None else rat_to_obj(result[key])
    bundle["certs"].append(cert)
    return cert


def _stoich(bundle, idx, variant, reaction):
    E, nu, labels = reaction
    result = check_stoichiometry_charge(*reaction)
    data = {"E": [a for row in E for a in row], "rows": len(E), "cols": len(nu),
            "row_labels": ",".join(labels), "nu": nu, "residual": result["raw_residual"]}
    if result["violation_witness"]:
        i, label, value = result["violation_witness"]
        data.update(row_index=i, row_label=label, row=E[i], row_residual=value)
    if variant == "unbalanceable":
        er, ep = _split(reaction)
        witness = check_unbalanceable_row_witness(er, ep, labels)
        if witness is None:
            raise ArithmeticError("missing constant-sign witness")
        data.update(sign_row_index=witness[0], sign_row_label=witness[1], signed_row=witness[2])
    return _cert(bundle, "exact_integer", idx, variant, result, data)


def _split(reaction):
    return tuple([[a for a, n in zip(row, reaction.nu, strict=True) if n * sign > 0]
                  for row in reaction.E] for sign in (-1, 1))


def _faults(reaction):
    # Expand repeated occurrences before editing just one product molecule.
    left, right = (sum(abs(n) for n in reaction.nu if sign*n > 0) for sign in (-1, 1))
    nu = [-1] * left + [1] * right
    labels = reaction.row_labels
    columns = [j for sign in (-1, 1) for j, n in enumerate(reaction.nu) if sign*n > 0
               for _ in range(abs(n))]
    rows = {k: [row[j] for j in columns]
            for k, row in zip(labels, reaction.E, strict=True)}

    def edited(source, target=None):
        matrix = {k: row.copy() for k, row in rows.items()}
        j = next(j for j in range(left, left + right) if matrix[source][j])
        matrix[source][j] -= 1
        if target:
            matrix.setdefault(target, [0] * len(nu))[j] += 1
        keys = sorted(matrix.keys() - {"charge"}) + ["charge"]
        return Reaction([matrix[k] for k in keys], nu, keys)

    yield "atom_drop", edited("H" if "H" in rows else "C")
    source = next(k for k in ("O", "N", "C") if k in rows)
    yield "heteroatom_swap", edited(source, "O" if source == "N" else "N")
    shifted = [row.copy() for row in rows.values()]
    shifted[-1][left] += 1
    yield "charge_shift", Reaction(shifted, nu, labels)
    template = [row.copy() for row in rows.values()]
    target_row = labels.index("C") if "C" in labels else next(i for i, k in enumerate(labels[:-1]) if any(rows[k]))
    template[target_row][left:] = [0] * right
    yield "unbalanceable", Reaction(template, nu, labels)


def _raw(bundle, rows, manifest, examples):
    balanced, charges, submerged = {}, [], []
    for row in rows:
        idx = int(row["idx"])
        reaction = parse_reaction_smiles(row["rsmi"], row["psmi"])
        cert = _stoich(bundle, idx, "raw", reaction)
        x, z = Q(row["ea"]), Q(row["dh"])
        triple = (x, x - z, z)
        if cert["verdict"] == "pass":
            balanced[idx] = (reaction, triple)
            examples.setdefault("balanced", (cert, reaction))
        else:
            w = cert["witness_payload"]["integer_witnesses"]
            if w["row_label"] != "charge":
                raise ArithmeticError(f"unexpected element imbalance at {idx}")
            charges.append({"idx": idx, "row_label": w["row_label"], "row_index": w["row_index"],
                            "row": w["row"], "nu": reaction.nu, "residual": w["row_residual"],
                            "verdict": cert["verdict"]})
            examples.setdefault("chargeImbalance", (cert, reaction))
        if min(triple[:2]) < 0:
            submerged.append(idx)
        result = evaluate_and_project_barrier_enthalpy(*triple, mode=AFFINE)
        if result["verdict"] != "pass":
            raise ArithmeticError(f"inconsistent raw energies at {idx}")
        energy = _cert(bundle, AFFINE, idx, "raw", result, {}, {"raw": triple})
        if idx in balanced:
            examples.setdefault("arrhenius", (energy, triple))

    census = manifest["slice_census"]
    observed = [{"idx": w["idx"], "reactant": w["row"][0], "product": w["row"][1]} for w in charges]
    if (len(rows) != census["rows"] or len(balanced) != census["balanced"]
            or observed != census["charge_witnesses"] or submerged != census["submerged_indices"]):
        raise ValueError("slice and manifest census disagree")
    full = manifest["full_census"]
    return balanced, {
        "provenance_tier": REAL, "rows": len(rows), "pass": len(balanced), REJECT: len(charges),
        "charge_witnesses": charges, "reverse_barrier": "derived as ea - dh",
        "affine_consistent": len(rows), "submerged_rows": len(submerged), "submerged_indices": submerged,
        "manifest_full_census": {k: full[k] for k in ("rows", "unbalanced", "submerged_rows")},
    }


def _hallucinations(bundle, balanced, examples):
    counts = Counter()
    for idx, (reaction, _) in balanced.items():
        for variant, fault in _faults(reaction):
            cert = _stoich(bundle, idx, variant, fault)
            if (cert["verdict"] != REJECT or cert["projected_residual_sq"] is not None
                    or cert["projection_displacement_sq"] is not None):
                raise ArithmeticError(f"invalid {variant} rejection at {idx}")
            counts[variant] += 1
            if variant in ("atom_drop", "unbalanceable", "charge_shift"):
                examples.setdefault(variant, (cert, fault))
    return {"provenance_tier": SYNTH, "by_variant": dict(counts), "total": counts.total(),
            REJECT: counts.total(), "projections": 0}


def _perturbations(balanced):
    rng = Random(3)
    for idx, (_, triple) in balanced.items():
        # Independent signed tenths, conditioning on a nonzero affine error.
        while True:
            noise = tuple(Q(rng.choice((-1, 1)) * rng.randint(20, 60), 10) for _ in triple)
            if noise[0] - noise[1] != noise[2]:
                break
        yield idx, "independent", triple, noise

    low = min(balanced, key=lambda i: balanced[i][1][1])
    small = min(balanced, key=lambda i: max(balanced[i][1][:2]))
    x, y, z = balanced[low][1]
    yield low, "reverse_direction", (y, x, -z), (-5, 2, -4)
    yield low, "low_reverse", (x, y, z), (2, -5, 4)
    # No measured pair lies close to the vertex. Scale the lowest maximum
    # barrier pair along its feasible ray before adding the independent errors.
    yield small, "scaled_tenth", tuple(v / 10 for v in balanced[small][1]), (-5, -6, 2)


def _barriers(bundle, balanced, examples):
    counts, failures = Counter(), Counter()
    regions = {}
    totals = {mode: Counter() for mode in (AFFINE, CONE)}
    for idx, variant, base, noise in _perturbations(balanced):
        x, y = (round(v, 2) for v in base[:2])
        center = (x, y, x - y)
        raw = tuple(v + d for v, d in zip(center, noise, strict=True))
        clipped = naive_clip_after_affine(*raw)
        gap = clipped[0] - clipped[1] - clipped[2]
        for mode in (AFFINE, CONE):
            # The solver checks stationarity, dual feasibility and complementarity.
            result = evaluate_and_project_barrier_enthalpy(*raw, mode=mode)
            if result["verdict"] != REPAIR or result["projected_residual_sq"] != 0:
                raise ArithmeticError(f"missing exact repair at {idx}")
            values = {"center": center, "noise": tuple(map(Q, noise)), "raw": raw,
                      "projected": result["projected"], "mu_x": result["mu_x"], "mu_y": result["mu_y"]}
            region = result["region"]
            if region:
                values.update(affine=result["affine"], clipped=clipped, clipped_affine_residual=gap)
            cert = _cert(bundle, mode, idx, variant, result, {"region": region} if region else {}, values)
            totals[mode][REPAIR] += 1
            for key in ("raw_residual_sq", "projected_residual_sq", "projection_displacement_sq"):
                totals[mode][key + "_sum"] += result[key]
            if not region:
                examples.setdefault("affine", (cert, values))
                continue
            counts[region] += 1
            failures[region] += int(gap != 0)
            if region not in regions or variant != "independent":
                regions[region] = {"idx": idx, "variant": variant, **values}
                examples[f"coneRegion{region}"] = (cert, values)
    if set(counts) != {1, 2, 3, 4} or not all(failures[k] for k in (2, 3, 4)):
        raise ArithmeticError("missing region or clipping counterexample")
    return {
        "provenance_tier": SYNTH, "units": "kcal/mol", "independent": len(balanced),
        "targeted": counts.total() - len(balanced), "seed": 3,
        "center_rule": "round both barriers to 0.01, then take their difference",
        "noise_rule": "signed tenths from 2 to 6, resample zero affine errors",
        "modes": totals, "regions": {str(k): {"count": counts[k], "naive_clip_failures": failures[k],
                                            "example": regions[k]} for k in sorted(counts)},
        "naive_clip_failures": failures.total(),
    }


def _matrix(rows):
    entries = ", ".join("!" + str(row) for row in rows)
    return f"(![{entries}] : Fin {len(rows)} → Fin {len(rows[0])} → ℤ)"


def _integer_proof(name, cert, reaction):
    w = cert["witness_payload"]["integer_witnesses"]
    header = f"-- {w['row_labels']}\ntheorem {name} :\n"
    if name == "unbalanceable":
        er, ep = _split(reaction)
        return header + f"""    let er := {_matrix(er)}
    let ep := {_matrix(ep)}
    ¬ ∃ (a : Fin {len(er[0])} → ℤ) (b : Fin {len(ep[0])} → ℤ),
      (∀ i, 0 < a i) ∧ (∀ j, 0 < b j) ∧
      ∀ e, ∑ i, er e i * a i = ∑ j, ep e j * b j := by
  intro er ep
  exact row_sign_refutes_pos_balancing (ER := er) (EP := ep)
    ⟨{w['sign_row_index']}, by decide, by decide, Or.inl ⟨0, by decide⟩⟩"""
    setup = f"""    let E := {_matrix(reaction.E)}
    let nu := (!{reaction.nu} : Fin {len(reaction.nu)} → ℤ)
"""
    balance = "(∀ e, ∑ j, E e j * nu j = 0)"
    if name == "balanced":
        return header + setup + f"    {balance} := by decide"
    return header + setup + f"""    ¬ {balance} := by
  intro E nu
  exact stoich_imbalance_refutes_balanced (E := E) (nu := nu) ⟨{w['row_index']}, by decide⟩"""


def _energy_proof(name, values):
    if name == "arrhenius":
        x, y, z = (f"({q})" for q in values)
        return f"""theorem {name} (Af Ar R T : ℝ) (hf : 0 < Af) (hr : 0 < Ar)
    (hR : 0 < R) (hT : 0 < T) :
    ({x} : ℝ) - {y} = {z} ∧
    Real.log ((Af * Real.exp (-({x} / (R * T)))) / (Ar * Real.exp (-({y} / (R * T))))) =
      Real.log (Af / Ar) - {z} / (R * T) := by
  have he : ({x} : ℝ) - {y} = {z} := by norm_num
  exact ⟨he, arrhenius_barrier_enthalpy_consistent hf hr hR hT he⟩"""

    x, y, z = (f"({q})" for q in values["raw"])
    u, v, t = (f"({q})" for q in values["projected"])
    raw, star = f"{x} {y} {z}", f"{u} {v} {t}"
    if name == "affine":
        return f"""theorem {name} (a b c : ℝ) (hc : a - b = c) :
    ({u} : ℝ) - {v} = {t} ∧
    (let cost := barrierDistSq a b c {raw}
     let best := barrierDistSq {star} {raw}
     cost = best + barrierDistSq a b c {star} ∧ best ≤ cost ∧
       (cost = best ↔ a = {u} ∧ b = {v} ∧ c = {t})) := by
  have hx : affineX {raw} = {u} := by norm_num [affineX]
  have hy : affineY {raw} = {v} := by norm_num [affineY]
  have hz : affineZ {raw} = {t} := by norm_num [affineZ]
  rw [← hx, ← hy, ← hz]
  exact ⟨barrier_affine_proj_feasible .., barrier_affine_proj_optimal _ _ _ a b c hc⟩"""

    region = name[-1]
    kkt = f"BarrierConeKKT {raw} {star} ({values['mu_x']}) ({values['mu_y']})"
    return f"""theorem {name} :
    {kkt} ∧
    ∀ a b c : ℝ, a - b = c → 0 ≤ a → 0 ≤ b →
      let cost := barrierDistSq a b c {raw}
      let best := barrierDistSq {star} {raw}
      best ≤ cost ∧ (cost = best ↔ a = {u} ∧ b = {v} ∧ c = {t}) := by
  have hk : {kkt} := by
    have h := barrier_cone_region_sound_{region} (x_hat := {x}) (y_hat := {y}) (z_hat := {z})
      (by norm_num [affineX, affineY]) (by norm_num [affineX, affineY])
    norm_num [affineX, affineY, affineZ] at h ⊢
    exact h
  refine ⟨hk, ?_⟩
  intro a b c hc ha hb
  exact (barrier_cone_kkt_optimal hk.hz_star hk.hx_star hk.hy_star hk.hmu_x_def hk.hmu_y_def
    hk.hmu_x_nonneg hk.hmu_y_nonneg hk.hcs_x hk.hcs_y a b c hc ha hb).2"""


def _generate(examples):
    parts = [f"""module
public import Mathlib
public import GuardrailFoundations
import all GuardrailFoundations

set_option maxHeartbeats 3000000
public section
namespace {NAMESPACE}"""]
    for name, (cert, value) in examples.items():
        proof = (_integer_proof(name, cert, value) if isinstance(value, Reaction)
                 else _energy_proof(name, value))
        parts.append(f"-- {cert['cert_id']}\n{proof}")
        cert["lean_theorem_name"] = f"{NAMESPACE}.{name}"
    parts.append("\n".join(f"#print axioms {name}" for name in examples))
    parts.append(f"end {NAMESPACE}\n")
    LEAN.write_text("\n\n".join(parts), encoding="utf-8")


def _lean(path):
    env = dict(os.environ)
    env["PATH"] = str(Path.home() / ".elan" / "bin") + os.pathsep + env["PATH"]
    return subprocess.run(["lake", "env", "lean", str(path)], cwd=LEAN.parent, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def _verify(examples):
    run = _lean(LEAN.name)
    if run.returncode:
        raise RuntimeError(run.stdout)
    lines, axioms = [], {}
    for name, (cert, _) in examples.items():
        theorem = cert["lean_theorem_name"]
        match = re.search(rf"'{re.escape(theorem)}' (?:does not depend on any axioms|"
                          r"depends on axioms:\s*\[([^\]]*)\])", run.stdout)
        if not match:
            raise RuntimeError(f"missing axiom audit for {name}: {run.stdout}")
        deps = [s.strip() for s in (match.group(1) or "").split(",") if s.strip()]
        if set(deps) - {"propext", "Classical.choice", "Quot.sound"}:
            raise RuntimeError(match.group())
        lines.append(match.group())
        axioms[theorem] = deps
        cert["lean_status"] = "verified"
    return {"status": "verified", "exit_code": run.returncode, "axioms": axioms, "print_axioms": lines}


def _tamper(example):
    cert, values = example
    old = values["mu_x"]
    source = LEAN.read_text()
    before, marker, after = source.partition("theorem coneRegion4 :")
    target = f"({old}) ({values['mu_y']}) ∧"
    if not marker or after.count(target) != 1:
        raise ValueError("missing unique vertex multiplier")
    changed = after.replace(target, f"({old + 1}) ({values['mu_y']}) ∧")
    with tempfile.TemporaryDirectory(dir=ROOT / "outputs/case_3a") as directory:
        copy = Path(directory) / LEAN.name
        copy.write_text(before + marker + changed)
        run = _lean(copy)
    if run.returncode <= 0 or not re.search(r"error: .*type mismatch", run.stdout, re.I):
        raise RuntimeError(f"expected proof mismatch on changed multiplier: {run.stdout}")
    return {"status": "rejected", "rejected": True, "theorem": cert["lean_theorem_name"], "mu_x": old,
            "tampered_mu_x": old + 1, "exit_code": run.returncode}


def _injections(examples, run_lean):
    rows = []
    for name in ("atom_drop", "charge_shift"):
        cert, reaction = examples[name]
        result = check_stoichiometry_charge(*reaction)
        if result["verdict"] != REJECT or not result["violation_witness"]:
            raise ArithmeticError("expected stoichiometric rejection")
        i, label, value = result["violation_witness"]
        rows.append({"cert_id": cert["cert_id"], "row_index": i, "row_label": label,
                     "row": reaction.E[i], "nu": reaction.nu, "residual": value})
    cert, values = examples["coneRegion2"]
    x, y, z = naive_clip_after_affine(*values["raw"])
    if x - y == z:
        raise ArithmeticError("expected clipping to violate the affine constraint")
    return {
        "3A-i": {"status": "rejected", "rejected": True, "verdict": REJECT, "witnesses": rows},
        "3A-ii": {"status": "rejected", "rejected": True, "source_cert_id": cert["cert_id"], "clipped": [x, y, z],
                  "affine_residual": x - y - z, "affine_residual_sq": (x - y - z)**2},
        "3A-iii": _tamper(examples["coneRegion4"]) if run_lean else {"status": "not_run"},
    }


def run_case_3a(run_lean: bool = True, run_fault_injections: bool = True) -> dict:
    manifest_bytes = (ROOT / "data/manifest_3a_grambow.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    data = (ROOT / manifest["slice"]["path"]).read_bytes()
    digest = sha256(data).hexdigest()
    if digest != manifest["slice"]["sha256"]:
        raise ValueError("slice SHA-256 mismatch")
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    bundle = _bundle(manifest, sha256(manifest_bytes).hexdigest())
    examples = {}
    balanced, raw = _raw(bundle, rows, manifest, examples)
    audit = {"case": "3A", "input_manifest_sha256": bundle["specs"][0]["input_manifest_sha256"],
             "slice_sha256": digest, "raw_dft": raw,
             "hallucinations": _hallucinations(bundle, balanced, examples),
             "barrier_perturbations": _barriers(bundle, balanced, examples)}
    dump = ROOT / "outputs/case_3a/contracts_3a.json"
    dump.parent.mkdir(parents=True, exist_ok=True)
    _generate(examples)
    audit["lean"] = _verify(examples) if run_lean else {"status": "not_run"}
    audit["fault_injections"] = (_injections(examples, run_lean) if run_fault_injections else
                                 {k: {"status": "not_run"} for k in ("3A-i", "3A-ii", "3A-iii")})
    # Validate the exact JSON representation, including canonical rational pairs.
    bundle = json.loads(json.dumps(bundle, default=rat_to_obj))
    reused = _validate(bundle)
    audit["contracts"] = {"validated": True, "specs": len(bundle["specs"]), "certs": len(bundle["certs"]),
                          "mechanism_refs": len(bundle["mechanism_refs"]),
                          "reused_m0": [r["schema"] for r in reused],
                          "verdicts": Counter(c["verdict"] for c in bundle["certs"]),
                          "lean_status": Counter(c["lean_status"] for c in bundle["certs"])}
    dump.with_name("reused_m0.json").write_text(json.dumps(reused, indent=2) + "\n")
    dump.write_text(json.dumps(bundle, indent=2) + "\n")
    report = ROOT / "reports/m3_case3a_audit.json"
    report.parent.mkdir(exist_ok=True)
    output = json.dumps(audit, indent=2, default=rat_to_obj)
    report.write_text(output + "\n")
    return json.loads(output)


if __name__ == "__main__":
    result = run_case_3a()
    print(json.dumps({"contracts": result["contracts"], "lean": result["lean"]["status"],
                      "fault_injections": result["fault_injections"]}, indent=2))
