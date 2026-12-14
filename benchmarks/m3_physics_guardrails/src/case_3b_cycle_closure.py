"""Exact cycle closure for the archived reversible RMG hydrogen subnetwork."""

import json
import random
import re
import subprocess
import tempfile
from collections import Counter
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction
from pathlib import Path

from formalchemlab.contracts import sha256_anchor
from formalchemlab.core.rational_linalg import (
    matmul_q, matTvec_q, matvec_q, norm_sq_q, rank_q, rat_to_obj, verify_cycle_basis,
)
from formalchemlab.engines.guardrails import (
    ALLOWED_AXIOMS,
    build_spanning_cycle_basis,
    evaluate_and_project_cycle,
    lean_env,
    validate_run_bundle,
    vec_to_lean,
)

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parents[1]
LEAN = ROOT / "outputs" / "GeneratedGuardCertB.lean"
OUTPUT = ROOT / "outputs/case_3b"
AUDIT = ROOT / "reports/m3_case3b_audit.json"
NAMESPACE = "FormalChemLab.M3.CertB"
REAL = "real_curated_mechanism"
SYNTHETIC = "synthetic_perturbation_over_real_data"
UNWEIGHTED = "unweighted_l2"
WEIGHTED = "weighted_inverse_variance"
R = Decimal("0.00831446261815324")  # kJ/(mol K)
SEEDS = {"hess": 3101, "wegscheider": 3102}


def _load():
    source = (ROOT / "data/manifest_3b_rmg.json").read_bytes()
    manifest = json.loads(source)
    raw = (ROOT / manifest["slice"]["path"]).read_bytes()
    if sha256_anchor(raw) != manifest["slice"]["sha256"]:
        raise ValueError("RMG slice SHA-256 mismatch")
    data = json.loads(raw)
    if data["commit"] != manifest["commit"]:
        raise ValueError("RMG commit mismatch")
    return manifest, sha256_anchor(source), data


def _network(manifest, data):
    species = manifest["exact"]["species_order"]
    reactions = data["reactions"]
    indices = [r["index"] for r in reactions]
    if indices != manifest["exact"]["reaction_indices"] or set(species) != set(data["species"]):
        raise ValueError("unexpected species or reaction order")
    E = [[data["species"][s]["elements"].get(e, 0) for s in species] for e in ("H", "O")]
    S = [[r["stoichiometry"].get(s, 0) for r in reactions] for s in species]
    C = build_spanning_cycle_basis(S)
    rs, rc = rank_q(S), rank_q(C)
    if (len(S), len(C), rs, rc) != (8, 18, 6, 12) or rc != len(C) - rs:
        raise ValueError("unexpected kernel dimensions")
    if any(map(any, matmul_q(E, S))) or any(map(any, matmul_q(S, C))):
        raise ArithmeticError("element balance or cycle closure failed")
    if C != list(map(list, zip(*manifest["exact"]["cycle_basis_columns"], strict=True))):
        raise ValueError("cycle order differs from the reference residuals")
    return S, C, {
        "provenance_tier": REAL, "species_order": species, "reaction_indices": indices,
        "species_count": len(S), "reaction_count": len(C), "rank_S": rs, "rank_C": rc,
        "nullity_S": len(C) - rs, "ES_zero": True, "SC_zero": True,
    }


def _open_system(S, network):
    # Reactions 3 and 13 sum to H2 -> 2 H. Feed H2 and export the two H atoms.
    species, indices = network["species_order"], network["reaction_indices"]
    internal = [row + [int(s == "H2"), -int(s == "H")] for s, row in zip(species, S, strict=True)]
    full = internal + [[0] * len(indices) + [-1, 0], [0] * len(indices) + [0, 1]]
    loop = [int(i in (3, 13)) for i in indices] + [1, 2]
    inside, outside = matvec_q(internal, loop), matvec_q(full, loop)
    if any(inside) or outside[-2:] != [-1, 2]:
        raise ArithmeticError("invalid boundary exchange example")
    valid = build_spanning_cycle_basis(full)
    # Preserve column count and rank so rejection tests the kernel itself.
    invalid = [[v, *row[1:]] for v, row in zip(loop, valid, strict=True)]
    if rank_q(invalid) != rank_q(valid):
        raise ArithmeticError("unexpected pseudo-cycle rank")
    try:
        verify_cycle_basis(full, invalid)
    except ValueError as exc:
        reason = str(exc)
    else:
        raise ArithmeticError("accepted a pseudo-cycle with reservoir exchange")
    return {
        "kernel": "openFullMatrix", "augmentation": "synthetic_boundary_exchange",
        "exchange_columns": ["H2_res -> H2", "H -> H_res"], "reservoir_rows": ["H2_res", "H_res"],
        "shape": [len(full), len(loop)], "rank": rank_q(full), "nullity": rank_q(valid),
        "pseudo_cycle": loop, "internal_residual": list(map(int, inside)),
        "full_residual": list(map(int, outside)), "rejected": True, "reason": reason,
    }


def _g_over_rt(record, t):
    if not record["Tmin_K"] <= t <= record["Tmax_K"]:
        raise ValueError("temperature outside archived NASA7 range")
    a = list(map(Decimal, record["low" if t <= record["Tmid_K"] else "high"]))
    h = sum(a[i] * t**i / (i + 1) for i in range(5)) + a[5] / t
    s = a[0] * t.ln() + sum(a[i] * t**i / i for i in range(1, 5)) + a[6]
    return h - s


def _transpose_product(matrix, vector):
    return [sum(a * b for a, b in zip(col, vector, strict=True))
            for col in zip(*matrix, strict=True)]


def _baseline(manifest, data, S, C, temperature):
    t = Decimal(temperature)
    rt = R * t
    g = [_g_over_rt(data["species"][s]["nasa7"], t) for s in manifest["exact"]["species_order"]]
    delta = _transpose_product(S, g)
    g_nano = [round(v * 10**9) for v in g]
    delta_nano = [round(v * 10**9) for v in delta]
    residual = _transpose_product(C, delta_nano)
    species_first = _transpose_product(C, _transpose_product(S, g_nano))
    check = {
        "g_over_RT_nano": g_nano, "delta_g_over_RT_nano": delta_nano,
        "cycle_residual_nano": residual, "max_abs_cycle_residual_nano": max(map(abs, residual)),
        "max_abs_species_first_cycle_residual_nano": max(map(abs, species_first)),
    }
    if check != manifest["thermochemistry"]["baseline"][temperature] or any(species_first):
        raise ArithmeticError("NASA7 quantization differs from manifest")
    g_kj = [v * rt for v in g]
    float_residual = _transpose_product(C, _transpose_product(S, list(map(float, g_kj))))
    values = {"hess": [v * rt for v in delta], "wegscheider": [-v for v in delta]}
    return values, {
        **check, "g_kJ_mol": list(map(float, g_kj)),
        "delta_g_kJ_mol": list(map(float, values["hess"])),
        "omega": list(map(float, values["wegscheider"])),
        "float_cycle_residual_kJ_mol": float_residual,
        "max_abs_float_cycle_residual_kJ_mol": max(map(abs, float_residual)),
    }


def _prediction(kind, values, reactions):
    # Synthetic uncertainty increases for reactions involving HO2 or H2O2.
    rng = random.Random(SEEDS[kind])
    base = Fraction(1) if kind == "hess" else Fraction(1, 8)
    sigma = [base * (4 if {"HO2", "H2O2"}.intersection(r["stoichiometry"]) else 1)
             for r in reactions]
    # Discrete approximation to centered Irwin-Hall noise, variance 1 - 1e-8.
    errors = [s * (sum(rng.randrange(10000) for _ in range(12)) - 59994) / 10000 for s in sigma]
    x = [round(Fraction(v) + e, 4) for v, e in zip(values, errors, strict=True)]
    return x, sigma


def _projections(S, C, x, sigma):
    inverse = [1 / s**2 for s in sigma]
    results, summary = {}, {}
    low, high = min(sigma), max(sigma)
    for mode, w in [(UNWEIGHTED, [Fraction(1)] * len(x)), (WEIGHTED, inverse)]:
        result = evaluate_and_project_cycle(C, x, weights=w, K=S)
        recovered = matTvec_q(S, result["mu_star"])
        potential_error = norm_sq_q([a - b for a, b in zip(recovered, result["x_star"], strict=True)])
        if result["projected_residual_sq"] or potential_error or not result["violation_witness"]:
            raise ArithmeticError("expected a violation followed by exact recovery")
        squares = [(a - b)**2 for a, b in zip(x, result["x_star"], strict=True)]
        results[mode] = dict(result, weights=w, x_raw=x, sigma=sigma)
        summary[mode] = {
            "raw_residual_sq": result["raw_residual_sq"],
            "projected_residual_sq": result["projected_residual_sq"],
            "potential_residual_sq": potential_error, "mu_star": result["mu_star"],
            "l2_sq": sum(squares),
            "inverse_variance_sq": sum(d * a for d, a in zip(squares, inverse, strict=True)),
            "high_confidence_l2_sq": sum(d for d, s in zip(squares, sigma, strict=True) if s == low),
            "high_sigma_l2_sq": sum(d for d, s in zip(squares, sigma, strict=True) if s == high),
        }
    return results, summary


def _matrix(rows):
    return "![" + ",\n   ".join(map(vec_to_lean, rows)) + "]"


def _generate_lean(S, C, results):
    parts = [f"""module
public import FormalChemLab.Guardrails.GuardrailFoundations
import all FormalChemLab.Guardrails.GuardrailFoundations

public section
namespace {NAMESPACE}

set_option autoImplicit false
set_option maxHeartbeats 3000000

def SInt : Fin 8 → Fin 18 → ℤ :=
  {_matrix(S)}

def CInt : Fin 18 → Fin 12 → ℤ :=
  {_matrix(C)}

theorem integer_kernel : ∀ s c, ∑ r, SInt s r * CInt r c = 0 := by
  decide +kernel

def S (s : Fin 8) (r : Fin 18) : ℚ := SInt s r
def C (r : Fin 18) (c : Fin 12) : ℚ := CInt r c

noncomputable section

def cycles (r : Fin 18) (c : Fin 12) : ℝ := C r c
def liftQ {{n : ℕ}} (x : Fin n → ℚ) (i : Fin n) : ℝ := x i

theorem stoich_orthogonality (g : Fin 8 → ℝ) :
    ∀ c, ∑ r, cycles r c * (∑ s, (S s r : ℝ) * g s) = 0 := by
  apply stoich_cycle_orthogonality_of_ker (S := fun s r => (S s r : ℝ)) (C := cycles) _ g
  intro s c
  unfold S cycles C
  exact_mod_cast integer_kernel s c

def Closed (x : Fin 18 → ℝ) : Prop := ∀ c, ∑ r, cycles r c * x r = 0

def cost (w : Fin 18 → ℚ) (y x : Fin 18 → ℝ) : ℝ :=
  ∑ r, liftQ w r * (y r - x r)^2

def Optimal (w raw star : Fin 18 → ℚ) : Prop :=
  Closed (liftQ star) ∧ ∀ y, Closed y →
    let best := cost w (liftQ star) (liftQ raw)
    let value := cost w y (liftQ raw)
    value = best + cost w y (liftQ star) ∧ best ≤ value ∧
    (value = best ↔ ∀ r, y r = liftQ star r)

private theorem optimal_of_potential (w raw star : Fin 18 → ℚ) (lam : Fin 12 → ℚ)
    (mu : Fin 8 → ℚ) (hw : ∀ r, 0 < w r)
    (hmu : ∀ r, ∑ s, S s r * mu s = star r)
    (hk : ∀ r, w r * (raw r - star r) = ∑ c, C r c * lam c) :
    Optimal w raw star := by
  have hfeas : Closed (liftQ star) := by
    have h := stoich_orthogonality (liftQ mu)
    have heq (r : Fin 18) : ∑ s, (S s r : ℝ) * liftQ mu s = liftQ star r := by
      unfold liftQ
      exact_mod_cast hmu r
    simp_rw [heq] at h
    exact h
  refine ⟨hfeas, fun y hy => cycle_proj_pythagorean_optimal (w := liftQ w)
    (C := cycles) (lam := liftQ lam) (x_hat := liftQ raw) ?_ hfeas ?_ y hy⟩
  · intro r
    unfold liftQ
    exact_mod_cast hw r
  · intro r
    unfold liftQ cycles
    exact_mod_cast hk r

private theorem reject (x : Fin 18 → ℚ) (c : Fin 12)
    (h : (∑ r, C r c * x r) ≠ 0) : ¬ Closed (liftQ x) := by
  apply cycle_violation_witness (C := cycles) (x_hat := liftQ x)
  refine ⟨c, ?_⟩
  unfold cycles liftQ
  exact_mod_cast h
"""]
    names = ["integer_kernel", "stoich_orthogonality"]
    for kind, modes in results.items():
        first = modes[UNWEIGHTED]
        j, _ = first["violation_witness"]
        parts.append(f"""
def {kind}Raw : Fin 18 → ℚ := {vec_to_lean(first["x_raw"])}
def {kind}Sigma : Fin 18 → ℚ := {vec_to_lean(first["sigma"])}

theorem {kind}_rejected : ¬ Closed (liftQ {kind}Raw) :=
  reject {kind}Raw {j} (by decide +kernel)
""")
        names.append(f"{kind}_rejected")
        for mode, result in modes.items():
            p = kind + ("Weighted" if mode == WEIGHTED else "L2")
            w = f"1 / {kind}Sigma r ^ 2" if mode == WEIGHTED else "1"
            parts.append(f"""
def {p}Weight ({"r" if mode == WEIGHTED else "_"} : Fin 18) : ℚ := {w}
def {p}Star : Fin 18 → ℚ := {vec_to_lean(result["x_star"])}
def {p}Lambda : Fin 12 → ℚ := {vec_to_lean(result["lambda_star"])}
def {p}Mu : Fin 8 → ℚ := {vec_to_lean(result["mu_star"])}

theorem {p}_potential : ∀ r : Fin 18, ∑ s : Fin 8, S s r * {p}Mu s = {p}Star r := by
  decide +kernel

theorem {p}_optimal : Optimal {p}Weight {kind}Raw {p}Star :=
  optimal_of_potential _ _ _ {p}Lambda {p}Mu (by decide +kernel)
    {p}_potential (by decide +kernel)
""")
            names.extend([p + "_potential", p + "_optimal"])
    parts.extend(f"\n#print axioms {name}" for name in names)
    parts.append(f"\n\nend\nend {NAMESPACE}\n")
    LEAN.parent.mkdir(exist_ok=True)
    LEAN.write_text("".join(parts), encoding="utf-8")
    return [f"{NAMESPACE}.{name}" for name in names]


def _bundle(manifest, digest):
    anchor = {
        "schema": "mechanism_ref@1", "mechanism_ref_id": "m3b-rmg-h2o2",
        "name": "RMG hydrogen oxidation subnetwork", "family": "elementary_kinetics",
        "source_type": "standalone_literature", "graph_sha256": None,
        "spec_sha256": None, "equation_sha256": None, "module_prefix": None,
        "required_theorems": [], "sibling_repo_ref": manifest["repository"] + "@" + manifest["commit"],
        "screen_status": "not_applicable", "cert_status": "not_run",
    }
    specs = []
    for kind in SEEDS:
        for mode in (UNWEIGHTED, WEIGHTED):
            specs.append({
                "schema": "guardrail_spec@1", "spec_id": f"m3b-{kind}-{mode}",
                "invariant_class": "wegscheider_hess_cycle", "epistemic_mode": mode,
                "mechanism_ref_id": anchor["mechanism_ref_id"], "graph_sha256": None, "molecule_id": None,
                "repair_policy": "certified_projection", "input_manifest_sha256": digest,
                "domain_parameters": {
                    "source_type": anchor["source_type"], "kernel": "S", "quantity": kind,
                    "units": "kJ/mol" if kind == "hess" else "dimensionless",
                },
                "tolerances": {"residual_sq_tolerance": rat_to_obj(0), "quadrature_tolerance": None,
                               "curl_ratio_sq_tolerance": None},
            })
    return {"specs": specs, "certs": [], "mechanism_refs": [anchor]}


def _certificate(bundle, S, C, kind, mode, temperature, stage, result, theorem=None):
    spec_id = f"m3b-{kind}-{mode}"
    verdict, witness = {
        "reference": ("pass", "pass_zero_residual"),
        "raw": ("rejected_hard_invariant", "violation_witness"),
        "projection": ("repaired_certified", "kkt_projection"),
    }[stage]
    integers = {
        "S_rows": len(S), "S_cols": len(C), "S": sum(S, []),
        "C_rows": len(C), "C_cols": len(C[0]), "C": sum(C, []),
    }
    rationals = {"temperature_K": Fraction(temperature), "x_raw": result["x_raw"],
                 "raw_residual": result["raw_residual"]}
    if stage != "reference":
        j, residual = result["violation_witness"]
        integers.update(cycle_index_zero_based=j, cycle=[row[j] for row in C], seed=SEEDS[kind])
        rationals.update(witness_residual=residual, sigma=result["sigma"])
    if stage != "raw":
        rationals.update({k: result[k] for k in ("x_star", "mu_star", "projected_residual")})
    if stage == "projection":
        rationals.update(weights=result["weights"], lambda_star=result["lambda_star"])
    bundle["certs"].append({
        "schema": "guardrail_cert@1", "spec_id": spec_id, "cert_id": f"{spec_id}-{stage}-{temperature}",
        "invariant_class": "wegscheider_hess_cycle", "verdict": verdict,
        "provenance_tier": REAL if stage == "reference" else SYNTHETIC,
        "raw_residual_sq": result["raw_residual_sq"],
        "projected_residual_sq": None if stage == "raw" else result["projected_residual_sq"],
        "projection_displacement_sq": result["projection_displacement_sq"] if stage == "projection" else None,
        "witness_payload": {
            "witness_kind": witness, "summary": f"{kind} {stage} at {temperature} K",
            "integer_witnesses": integers, "rational_witnesses": rationals,
        },
        "lean_status": "not_run", "lean_theorem_name": f"{NAMESPACE}.{theorem}" if theorem else None,
    })


def _json_ready(value):
    return json.loads(json.dumps(value, default=rat_to_obj))


def _lean_process(path):
    return subprocess.run(["lake", "env", "lean", str(path)],
                          cwd=REPO_ROOT / "lean", env=lean_env(),
                          text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def _verify_lean(names):
    run = _lean_process(LEAN)
    if run.returncode or "warning: declaration uses" in run.stdout:
        raise RuntimeError(run.stdout)
    axioms = {}
    for name in names:
        match = re.search(rf"'{re.escape(name)}' depends on axioms:\s*\[([^\]]*)\]", run.stdout)
        if not match:
            raise RuntimeError(f"missing axiom report for {name}\n{run.stdout}")
        deps = [a.strip() for a in match.group(1).split(",")]
        if set(deps) != ALLOWED_AXIOMS:
            raise ValueError(f"unexpected axioms for {name}: {deps}")
        axioms[name] = deps
    LEAN.with_suffix(".stdout").write_text(run.stdout)
    return {"status": "verified", "exit_code": run.returncode, "axioms": axioms}


def _tamper():
    original = LEAN.read_text(encoding="utf-8")
    prefix = "def wegscheiderWeightedLambda : Fin 12 → ℚ := !["
    start = original.index(prefix) + len(prefix)
    stop = original.index(",", start)
    altered = original[:start] + str(Fraction(original[start:stop].strip("()")) + 1) + original[stop:]
    line = altered[:altered.index("wegscheiderWeighted_potential (by")].count("\n") + 1
    with tempfile.TemporaryDirectory(dir=OUTPUT) as temp:
        copy = Path(temp) / LEAN.name
        copy.write_text(altered, encoding="utf-8")
        run = _lean_process(copy)
    # Reject only a failed stationarity proof, never a loader or invocation failure.
    if run.returncode != 1 or not re.search(rf"{re.escape(LEAN.name)}:{line}:\d+: error:", run.stdout):
        raise RuntimeError(f"expected failure at the weighted KKT proof\n{run.stdout}")
    return {"status": "rejected", "rejected": True, "exit_code": run.returncode,
            "mutation": "wegscheiderWeightedLambda[0] += 1", "theorem": f"{NAMESPACE}.wegscheiderWeighted_optimal"}


def run_case_3b(run_lean: bool = True, run_fault_injections: bool = True) -> dict:
    manifest, digest, data = _load()
    S, C, network = _network(manifest, data)
    network["open_system"] = _open_system(S, network)
    bundle = _bundle(manifest, digest)
    baseline = {
        "provenance_tier": REAL, "source": "BurkeH2O2.py", "commit": manifest["commit"],
        "interpretation": "numerical_quantization_consistency_only",
        "independent_reverse_arrhenius_count": manifest["omega"]["independent_reverse_pairs"],
        "omega_provenance": manifest["omega"]["provenance"], "omega_rule": manifest["omega"]["rule"],
        "R_kJ_mol_K": str(R), "temperature_audit": manifest["thermochemistry"]["temperature_audit"],
        "quantization": manifest["thermochemistry"]["basis"], "temperatures_K": {},
    }
    references = {}
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 55, ROUND_HALF_EVEN
        for t in ("298.15", "1000"):
            references[t], report = _baseline(manifest, data, S, C, t)
            baseline["temperatures_K"][t] = report
            # Only species-first quantization preserves exact reference closure.
            for kind, factor in [("hess", Fraction(R * Decimal(t))), ("wegscheider", -1)]:
                g = [Fraction(v, 10**9) * factor for v in report["g_over_RT_nano"]]
                reference = matTvec_q(S, g)
                result = evaluate_and_project_cycle(C, reference, K=S)
                if result["verdict"] != "pass":
                    raise ArithmeticError("species-first reference failed")
                _certificate(bundle, S, C, kind, UNWEIGHTED, t, "reference", dict(result, x_raw=reference))

    predictions = {
        "provenance_tier": SYNTHETIC, "temperature_K": 1000, "decimal_places": 4,
        "noise": "Independent sums of 12 discrete uniforms on [0,9999], centered and scaled by sigma/10000.",
        "uncertainty": "Fourfold sigma for reactions involving HO2 or H2O2.",
    }
    witnesses, results = {}, {}
    for kind, vector in references["1000"].items():
        x, sigma = _prediction(kind, vector, data["reactions"])
        modes, summary = _projections(S, C, x, sigma)
        results[kind] = modes
        predictions[kind] = {
            "units": "kJ/mol" if kind == "hess" else "dimensionless", "seed": SEEDS[kind],
            "sigma": sigma, "x_raw": x, **summary,
        }
        j, residual = modes[UNWEIGHTED]["violation_witness"]
        cycle = [row[j] for row in C]
        if not residual or matvec_q([cycle], x) != [residual] or any(matvec_q(S, cycle)):
            raise ArithmeticError("invalid raw rejection witness")
        witnesses[kind] = {"cycle_index_zero_based": j, "cycle": cycle, "residual": residual}
        _certificate(bundle, S, C, kind, UNWEIGHTED, "1000", "raw", modes[UNWEIGHTED], f"{kind}_rejected")
        for mode, result in modes.items():
            suffix = "Weighted" if mode == WEIGHTED else "L2"
            _certificate(bundle, S, C, kind, mode, "1000", "projection", result, f"{kind}{suffix}_optimal")

    bundle = _json_ready(bundle)
    validate_run_bundle(**bundle)
    names = _generate_lean(S, C, results)
    lean = _verify_lean(names) if run_lean else {"status": "not_run", "axioms": {}}
    for cert in bundle["certs"]:
        if cert["lean_theorem_name"] in lean["axioms"]:
            cert["lean_status"] = "verified"
    validate_run_bundle(**bundle)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    faults = {key: {"status": "not_run"} for key in ("3B-i", "3B-ii", "3B-iii")}
    if run_fault_injections:
        faults["3B-i"] = {"status": "rejected", **network["open_system"]}
        faults["3B-ii"] = {"status": "rejected", "rejected": True, "witnesses": witnesses}
        if run_lean:
            faults["3B-iii"] = _tamper()
    counts = {key: len(records) for key, records in bundle.items()}
    counts.update(validated=True, lean_status=Counter(c["lean_status"] for c in bundle["certs"]),
                  verdicts=Counter(c["verdict"] for c in bundle["certs"]))
    audit = _json_ready({
        "case": "3B", "input_manifest_sha256": digest, "slice_sha256": manifest["slice"]["sha256"],
        "network": network, "baseline": baseline, "predictions": predictions,
        "contracts": counts, "lean": lean, "fault_injections": faults,
    })
    AUDIT.parent.mkdir(exist_ok=True)
    (OUTPUT / "contracts_3b.json").write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    AUDIT.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    return audit


if __name__ == "__main__":
    audit = run_case_3b()
    print(json.dumps({"case": audit["case"], "contracts": audit["contracts"],
                      "lean": audit["lean"]["status"], "theorems": len(audit["lean"]["axioms"]),
                      "faults_rejected": [k for k, v in audit["fault_injections"].items() if v["rejected"]]}))
