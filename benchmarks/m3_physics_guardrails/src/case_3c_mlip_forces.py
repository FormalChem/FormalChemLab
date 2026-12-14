"""Case 3C: exact rMD17 momentum projections and sample-local path filters."""

import json
import re
import subprocess
import tempfile
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path

from formalchemlab.adapters import load_extxyz
from formalchemlab.contracts import sha256_anchor
from formalchemlab.core import obj_to_rat
from formalchemlab.core.rational_linalg import cross3_q, matvec_q, norm_sq_q, rat_to_obj
from formalchemlab.engines.guardrails import (
    ALLOWED_AXIOMS,
    evaluate_and_project_rigid_body,
    evaluate_path_work_conservatism,
    lean_env,
    pair_coupled_nonconservative_field,
    trapezoidal_work_q,
    validate_cert,
    validate_run_bundle,
    vec_to_lean,
)

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parents[1]
LEAN = ROOT / "outputs" / "GeneratedGuardCertC.lean"
DUMP = ROOT / "outputs/case_3c/contracts_3c.json"
REPORT = ROOT / "reports/m3_case3c_audit.json"
NS = "FormalChemLab.M3.CertC"
REAL = "real_ab_initio_md"
SYNTH = "synthetic_perturbation_over_real_data"
OPEN, LOOP, CURL = Q(1, 10), Q(1), Q(1, 100)
RAW_TOL = Q(1, 1000)
GAMMA = Q(-10)
PAIRS = [[4, 5], [5, 7]]
ORIGINS = [[0, 0, 0], [1, -2, 3], [-5, 7, 11]]
DRIFT = [1, -2, 3]


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _load():
    source = (ROOT / "data/manifest_3c_rmd17.json").read_bytes()
    manifest = json.loads(source)
    entry = manifest["slice"]
    path = ROOT / entry["path"]
    trajectory = load_extxyz(path)
    _require(trajectory["data_sha256"] == entry["sha256"], "slice digest mismatch")
    data = json.loads(path.read_bytes())
    _require(data["molecule"] == "uracil" and data["old_indices"] == list(range(110453, 110483))
             and data["loop_order"] == [*range(30), 0] and data["bond_pairs"] == PAIRS
             and len(data["energies"]) == 30 and len(data["nuclear_charges"]) == 12,
             "unexpected trajectory")
    frames = trajectory["frames"]

    def vectors(key):
        return [[list(map(obj_to_rat, atom)) for atom in frame[key]] for frame in frames]

    return (manifest, sha256_anchor(source), data["old_indices"],
            vectors("coords"), vectors("forces"), [obj_to_rat(f["energy"]) for f in frames])


def _add(a, b):
    return [x + y for x, y in zip(a, b, strict=True)]


def _drift(forces):
    return [_add(forces[0], DRIFT), *forces[1:]]


def _check_repair(r, result):
    p = result["F_star"]
    _require(result["verdict"] == "repaired_certified" and result["projected_residual_sq"] == 0
             and result["projection_displacement_sq"] > 0
             and matvec_q(result["I_geom"], result["b_star"]) == result["raw_net_torque"]
             and any(result["raw_net_force"]) and any(result["raw_net_torque"]),
             "invalid rigid-body repair")
    # The shared projector checks the KKT identity for each component.
    for origin in ORIGINS:
        torques = [cross3_q([x - y for x, y in zip(atom, origin, strict=True)], f)
                   for atom, f in zip(r, p, strict=True)]
        _require(not any(map(sum, zip(*torques))), "origin-dependent torque")


def _paths(r, forces, energies, overlay=None):
    # No DFT Hessian is available in rMD17; pass None for the raw trajectory
    # so curl is marked unmeasured rather than recording a vacuous 0/0 ratio.
    norms = ({k: overlay[k] for k in ("jacobian_anti_norm_sq", "jacobian_norm_sq")}
             if overlay else {"jacobian_anti_norm_sq": None, "jacobian_norm_sq": None})
    result = {}
    for kind, tolerance in (("open", OPEN), ("loop", LOOP)):
        closed = kind == "loop"
        path = evaluate_path_work_conservatism(
            r + r[:1] if closed else r, forces + forces[:1] if closed else forces,
            None if closed else energies,
            quadrature_tolerance=tolerance, curl_ratio_sq_tolerance=CURL, **norms)
        expected_curl = False if overlay else None
        _require(path["closed"] == closed and path["work_ok"] == (overlay is None)
                 and path["curl_ok"] is expected_curl
                 and path["jacobian_measured"] == (overlay is not None),
                 "unexpected work or curl bound")
        result[kind] = path
    return result


def _compute(manifest, indices, r, forces, energies):
    baseline = manifest["candidates"]["uracil"]["baseline"]
    refs, repairs, deltas, composites, balanced = [], [], [], [], []
    for i, (coords, f) in enumerate(zip(r, forces, strict=True)):
        ref = evaluate_and_project_rigid_body(coords, f)
        _require(ref["regular_at"] and ref["min_distance_sq"] > 0 and ref["det_I_geom"] > 0
                 and ref["raw_residual_sq"] <= RAW_TOL, "invalid reference geometry or moments")
        for name, value in (
            ("minimum_pair_distance_squared_A2", ref["min_distance_sq"]),
            ("inertia_determinant_A6", ref["det_I_geom"]),
            ("net_force_squared", norm_sq_q(ref["raw_net_force"])),
            ("centroid_net_torque_squared", norm_sq_q(ref["raw_net_torque"])),
        ):
            _require(value == Q(baseline[name]["per_frame"][i]), f"{name} at {indices[i]}")
        refs.append(ref)
        drift = evaluate_and_project_rigid_body(coords, _drift(f))
        _check_repair(coords, drift)
        repairs.append(drift)

        delta = pair_coupled_nonconservative_field(coords, *PAIRS, GAMMA)
        _require(delta["lambda_sq"] > CURL and not any(delta["net_force"] + delta["net_torque"]),
                 "invalid pair field")
        deltas.append(delta)
        composite = [_add(x, y) for x, y in zip(ref["F_star"], delta["delta_F"], strict=True)]
        composites.append(composite)
        check = evaluate_and_project_rigid_body(coords, composite)
        _require(check["verdict"] == "pass" and check["raw_residual_sq"] == 0
                 and check["F_star"] == composite, "composite fails momentum")
        balanced.append(check)

    raw = _paths(r, forces, energies)
    _require(raw["open"]["energy_change"] == Q(baseline["energy_change"]), "energy mismatch")
    for kind, name in (("open", "open_work"), ("loop", "closed_work")):
        _require(raw[kind]["work"] == Q(baseline[name]), "work differs from manifest")
    peak = max(range(len(deltas)), key=lambda i: deltas[i]["lambda_sq"])
    test = _paths(r, composites, energies, deltas[peak])
    projected = [ref["F_star"] for ref in refs]
    projected_loop = trapezoidal_work_q(r + r[:1], projected + projected[:1])
    _require(abs(projected_loop) <= LOOP and test["loop"]["work"] - projected_loop ==
             GAMMA * Q(baseline["perturbation_loop_work_per_gamma_A4"]), "loop decomposition")
    for path in test.values():
        _require(path["verdict"] == "rejected_non_conservative"
                 and path["projected_residual_sq"] is None
                 and path["projection_displacement_sq"] is None, "filter claimed repair")

    # Synthetic geometries use the same forces from the first three atoms.
    sample = forces[0][:3]
    line = [[Q(x), Q(), Q()] for x in (-1, 0, 1)]
    point = [[Q(), Q(), Q()]] * 3
    reduced = evaluate_and_project_rigid_body(line, sample)
    _check_repair(line, reduced)
    _require(reduced["rank_I_geom"] == 2 and reduced["b_star"][0] == 0, "invalid reduced solve")
    rejected = evaluate_and_project_rigid_body(point, sample)
    _require(not rejected["regular_at"] and rejected["rank_I_geom"] == 0
             and rejected["verdict"] == "rejected_hard_invariant"
             and all(rejected[k] is None for k in ("a_star", "b_star", "F_star",
                     "projected_residual_sq", "projection_displacement_sq")), "invalid hard reject")
    return dict(refs=refs, repairs=repairs, deltas=deltas, composites=composites,
                balanced=balanced, raw=raw, test=test, peak=peak, projected_loop=projected_loop,
                singular=[(line, sample, reduced), (point, sample, rejected)])


def _matrix(rows):
    return "![\n  " + ",\n  ".join(map(vec_to_lean, rows)) + "]"


def _lean_source(indices, r, forces, energies, case):
    i = case["peak"]
    p = case["repairs"][i]
    d = case["deltas"][i]
    paths = case["test"]
    text = f"""module

public import FormalChemLab.Guardrails.GuardrailFoundations
import all FormalChemLab.Guardrails.GuardrailFoundations

public section
noncomputable section
namespace {NS}
set_option maxHeartbeats 3000000

-- Exact slice frame {indices[i]}. Atom 0 receives the drift {vec_to_lean(DRIFT)}.
def coords : Fin 12 → Vec3 := {_matrix(r[i])}
def center : Vec3 := {vec_to_lean(p["centroid"])}
def offset (i : Fin 12) : Vec3 := fun k => coords i k - center k
def fHat : Fin 12 → Vec3 := {_matrix(_drift(forces[i]))}
def fStar : Fin 12 → Vec3 := {_matrix(p["F_star"])}
def aStar : Vec3 := {vec_to_lean(p["a_star"])}
def bStar : Vec3 := {vec_to_lean(p["b_star"])}

theorem centered (k : Fin 3) : ∑ i, offset i k = 0 := by
  fin_cases k <;> norm_num [Fin.sum_univ_succ, offset, coords, center]

def inertia : Fin 3 → Vec3 := {_matrix(p["I_geom"])}
theorem inertiaPositive :
    0 < dot3 (inertia 0) (cross3 (inertia 1) (inertia 2)) := by
  norm_num [inertia, dot3, cross3]

theorem forceZero (k : Fin 3) : ∑ i, fStar i k = 0 := by
  fin_cases k <;> norm_num [Fin.sum_univ_succ, fStar]

theorem torqueZero (k : Fin 3) : ∑ i, cross3 (offset i) (fStar i) k = 0 := by
  fin_cases k <;> norm_num [Fin.sum_univ_succ, cross3, offset, coords, center, fStar]

theorem stationarity (i : Fin 12) (k : Fin 3) :
    fHat i k - fStar i k = aStar k + cross3 bStar (offset i) k := by
  fin_cases i <;> fin_cases k <;> norm_num [cross3, offset, coords, center, fHat, fStar, aStar, bStar]

theorem torqueAnyOrigin (O : Vec3) :
    ∀ k, ∑ i, cross3 (fun j => coords i j - O j) (fStar i) k = 0 :=
  rigid_body_torque_origin_invariant (Rbar := center) forceZero torqueZero O

theorem projectionOptimal (G : Fin 12 → Vec3) (hf : ∀ k, ∑ i, G i k = 0)
    (ht : ∀ k, ∑ i, cross3 (offset i) (G i) k = 0) :
    let cost := ∑ i, normSq3 (fun k => G i k - fHat i k)
    let best := ∑ i, normSq3 (fun k => fStar i k - fHat i k)
    cost = best + (∑ i, normSq3 (fun k => G i k - fStar i k)) ∧ best ≤ cost ∧
      (cost = best ↔ ∀ i k, G i k = fStar i k) :=
  rigid_body_proj_pythagorean_optimal forceZero torqueZero stationarity G hf ht

-- Trapezoid totals computed over the rational composite samples in Python.
-- The loop includes one synthetic straight closing leg.
def loopWork : ℝ := {paths["loop"]["work"]}
def openWork : ℝ := {paths["open"]["work"]}

theorem loopRejected : ¬ (|loopWork| ≤ {LOOP}) := by
  apply loop_work_exceeds_bound_refutes
  norm_num [loopWork]

theorem openRejected : ¬ (|openWork + ({energies[-1]} - ({energies[0]}))| ≤ {OPEN}) := by
  apply path_work_exceeds_bound_refutes
  norm_num [openWork]

-- Analytic Jacobian of the overlay alone, in atom-major order.
def du : Vec3 := coords 4 - coords 5
def dv : Vec3 := coords 5 - coords 7
def su (a : Fin 36) : ℝ := if a.val / 3 = 4 then 1 else if a.val / 3 = 5 then -1 else 0
def sv (a : Fin 36) : ℝ := if a.val / 3 = 5 then 1 else if a.val / 3 = 7 then -1 else 0
def axis (a : Fin 36) : Fin 3 := ⟨a.val % 3, Nat.mod_lt _ (by decide)⟩
def jac (a b : Fin 36) : ℝ :=
  ({GAMMA}) * (su a * du (axis a) * (sv b * dv (axis b)) -
    sv a * dv (axis a) * (su b * du (axis b)) +
    (if axis a = axis b then
      normSq3 dv / 2 * su a * su b - normSq3 du / 2 * sv a * sv b else 0))

theorem jacobianRejected : ¬ (∀ a b, jac a b = jac b a) := by
  apply antisym_jacobian_nonzero_refutes_conservative
  refine ⟨12, 21, ?_⟩
  norm_num [jac, axis, su, sv, du, dv, coords, normSq3, dot3, Fin.ext_iff]

def antiSq : ℝ :=
  2 * ({GAMMA})^2 * ((2 * normSq3 du) * (2 * normSq3 dv) - (-dot3 du dv)^2)

theorem antiPositive : 0 < antiSq := by
  unfold antiSq
  apply pair_coupled_antisym_norm_pos
  · norm_num
  · norm_num [normSq3, dot3, du, dv, coords]

theorem curlRejected : antiSq = {d["jacobian_anti_norm_sq"]} ∧
    {CURL} < antiSq / ({d["jacobian_norm_sq"]}) := by
  norm_num [antiSq, normSq3, dot3, du, dv, coords]

"""
    names = re.findall(r"^theorem (\w+)", text, re.MULTILINE)
    text += "".join(f"#print axioms {name}\n" for name in names)
    return text + f"\nend {NS}\nend\n", names


def _flat(rows):
    return [x for row in rows for x in row]


def _contract_bundle(digest, indices, r, forces, case, verified):
    specs, certs = [], []
    peak = case["peak"]

    def spec(label, quad=None, **params):
        path = quad is not None
        item = {
            "schema": "guardrail_spec@1", "spec_id": f"3c.{label}",
            "invariant_class": "mlip_path_work_conservatism" if path else "mlip_rigid_body_momentum",
            "mechanism_ref_id": None, "graph_sha256": None,
            "molecule_id": label if label in ("collinear", "coincident") else "uracil",
            "epistemic_mode": "calibrated_quadrature_bound" if path else "rigid_body_l2",
            "repair_policy": "filter_only" if path else "certified_projection",
            "domain_parameters": {"source_type": "md", **params},
            "tolerances": {
                "residual_sq_tolerance": quad**2 if path else RAW_TOL if label == "raw" else Q(),
                "quadrature_tolerance": quad, "curl_ratio_sq_tolerance": CURL if path else None,
            },
            "input_manifest_sha256": digest,
        }
        specs.append(item)
        return item

    def cert(s, result, tier, integers, rationals, theorem=None):
        verdict = result["verdict"]
        kind = {"pass": "pass_zero_residual", "repaired_certified": "kkt_projection"}.get(
            verdict, "violation_witness")
        name = f"{NS}.{theorem}" if theorem else None
        if name and verified:
            _require(name in verified, "unverified theorem")
        certs.append({
            "schema": "guardrail_cert@1", "spec_id": s["spec_id"],
            "cert_id": f'{s["spec_id"]}.{integers.get("old_index", "path")}',
            "invariant_class": s["invariant_class"], "provenance_tier": tier,
            "verdict": verdict, "raw_residual_sq": result["raw_residual_sq"],
            "projected_residual_sq": result["projected_residual_sq"],
            "projection_displacement_sq": result["projection_displacement_sq"],
            "lean_theorem_name": name, "lean_status": "verified" if name in verified else "not_run",
            "witness_payload": {
                "witness_kind": kind, "summary": f'{s["spec_id"]} {verdict}',
                "integer_witnesses": integers, "rational_witnesses": rationals,
            },
        })

    def momentum(s, index, coords, f, result, tier=SYNTH, theorem=None):
        ints = {"old_index": index, "atoms": len(coords), "components": 3,
                "rank_I_geom": result["rank_I_geom"], "regular_at": int(result["regular_at"])}
        qs = {k: result[k] for k in ("centroid", "min_distance_sq", "det_I_geom",
                                      "raw_net_force", "raw_net_torque")}
        qs.update(R=_flat(coords), F_raw=_flat(f), I_geom=_flat(result["I_geom"]))
        if result["verdict"] == "repaired_certified":
            qs.update(a_star=result["a_star"], b_star=result["b_star"],
                      F_star=_flat(result["F_star"]), projected_net_force=result["projected_net_force"],
                      projected_net_torque=result["projected_net_torque"])
        if "violation_witness" in result:
            ints["violation"] = result["violation_witness"]
        cert(s, result, tier, ints, qs, theorem)

    raw = spec("raw", method="PBE/def2-SVP")
    drift = spec("drift", perturbed_atom=0)
    composite = spec("composite", gamma=GAMMA)
    for i, index in enumerate(indices):
        ref = case["refs"][i]
        # The raw audit retains the input within tolerance. Only the
        # synthetic benchmark uses the exact reference projection.
        unchanged = dict(ref, verdict="pass", projected_residual_sq=ref["raw_residual_sq"],
                         projection_displacement_sq=None)
        momentum(raw, index, r[i], forces[i], unchanged, REAL)
        momentum(drift, index, r[i], _drift(forces[i]), case["repairs"][i],
                 theorem="projectionOptimal" if i == peak else None)
        momentum(composite, index, r[i], case["composites"][i], case["balanced"][i])
    for label, (coords, f, result) in zip(("collinear", "coincident"), case["singular"], strict=True):
        momentum(spec(label, geometry="synthetic", forces="first three atoms"), indices[0],
                 coords, f, result)

    for group in ("raw", "test"):
        for kind, quad in (("open", OPEN), ("loop", LOOP)):
            path = case[group][kind]
            overlay = group == "test"
            synthetic_closing = kind == "loop"
            path_tier = SYNTH if (overlay or synthetic_closing) else REAL
            s = spec(f"{group}.{kind}", quad, gamma=GAMMA if overlay else Q(),
                     jacobian_scope=("added pair field only" if overlay
                                     else "unmeasured (no DFT Hessian in rMD17)"),
                     path=kind,
                     closing_leg="synthetic straight segment" if synthetic_closing else "none")
            ints = {"old_indices": indices + (indices[:1] if synthetic_closing else []),
                    "work_ok": int(path["work_ok"]),
                    "jacobian_measured": int(path["jacobian_measured"]),
                    "synthetic_closing_leg": int(synthetic_closing)}
            qs = {k: path[k] for k in ("work", "energy_change", "work_residual")}
            if overlay:
                ints["curl_ok"] = int(path["curl_ok"])
                qs.update({k: path[k] for k in ("jacobian_anti_norm_sq", "jacobian_norm_sq", "lambda_sq")})
                ints.update(jacobian_old_index=indices[peak], bond_pairs=_flat(PAIRS),
                            pair_count=2, atoms_per_pair=2, jacobian_indices=[12, 21])
                jac = case["deltas"][peak]["J"]
                qs.update(J_ab=jac[12][21], J_ba=jac[21][12])
            cert(s, path, path_tier, ints, qs, f"{kind}Rejected" if overlay else None)
    return {"specs": specs, "certs": certs, "mechanism_refs": []}


def _lean(path):
    return subprocess.run(["lake", "env", "lean", str(path)],
                          cwd=REPO_ROOT / "lean", env=lean_env(),
                          text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def _verify(names):
    run = _lean(LEAN)
    if run.returncode:
        raise RuntimeError(run.stdout)
    axioms = {}
    for short in names:
        name = f"{NS}.{short}"
        found = re.search(rf"'{re.escape(name)}' depends on axioms:\s*\[([^\]]+)\]", run.stdout)
        _require(found, f"missing axiom audit for {name}\n{run.stdout}")
        deps = [item.strip() for item in found[1].split(",")]
        _require(set(deps) == ALLOWED_AXIOMS, "unexpected axioms")
        axioms[name] = deps
    LEAN.with_suffix(".stdout").write_text(run.stdout)
    return {"status": "verified", "exit_code": run.returncode, "axioms": axioms}


def _tamper():
    text = LEAN.read_text()
    start = text.index("def aStar : Vec3 := ![") + len("def aStar : Vec3 := ![")
    stop = text.index(",", start)
    altered = text[:start] + str(Q(text[start:stop].strip("()")) + 1) + text[stop:]
    proof = text.index(":= by", text.index("theorem stationarity"))
    line = text[:proof].count("\n") + 1
    with tempfile.TemporaryDirectory(dir=DUMP.parent) as tmp:
        copy = Path(tmp) / LEAN.name
        copy.write_text(altered)
        run = _lean(copy)
    # Require the actual KKT proof to fail, not a toolchain or parser error.
    if run.returncode != 1 or not re.search(
            rf"{re.escape(LEAN.name)}:{line}:\d+: error: unsolved goals", run.stdout):
        raise RuntimeError(f"expected stationarity failure\n{run.stdout}")
    return {"status": "rejected", "exit_code": run.returncode,
            "mutation": "aStar[0] += 1", "theorem": f"{NS}.stationarity"}


def _faults(bundle, case, run_lean):
    spec = next(s for s in bundle["specs"] if s["spec_id"] == "3c.drift")
    drift = next(c for c in bundle["certs"] if c["spec_id"] == spec["spec_id"])
    false_pass = dict(drift, verdict="pass", projected_residual_sq=drift["raw_residual_sq"],
                      projection_displacement_sq=None, witness_payload=dict(
                          drift["witness_payload"], witness_kind="pass_zero_residual"))
    try:
        validate_cert(false_pass, spec)
    except ValueError as error:
        if "raw residual exceeds pass tolerance" not in str(error):
            raise
    else:
        raise ArithmeticError("false pass accepted")
    bad = case["singular"][1][2]
    loop = case["test"]["loop"]
    return {
        "3C-i": {"status": "rejected", "coincident_verdict": bad["verdict"],
                 "drift_pass_rejected": True, "drift_cert_id": drift["cert_id"],
                 "raw_residual_sq": drift["raw_residual_sq"],
                 "residual_sq_tolerance": spec["tolerances"]["residual_sq_tolerance"],
                 "repair_verdict": drift["verdict"],
                 "projected_residual_sq": drift["projected_residual_sq"]},
        "3C-ii": {"status": "rejected", "momentum_passes": len(case["balanced"]),
                  "verdict": loop["verdict"], "work_ok": loop["work_ok"], "curl_ok": loop["curl_ok"],
                  "projected_residual_sq": loop["projected_residual_sq"],
                  "projection_displacement_sq": loop["projection_displacement_sq"]},
        "3C-iii": _tamper() if run_lean else {"status": "not_run"},
    }


def _audit(manifest, indices, case):
    refs, repairs = case["refs"], case["repairs"]
    frame_metrics = []
    for index, ref, repair, test, delta in zip(indices, refs, repairs, case["balanced"],
                                                case["deltas"], strict=True):
        frame_metrics.append({
            "old_index": index, "regular_at": ref["regular_at"],
            "min_distance_sq": ref["min_distance_sq"], "det_I_geom": ref["det_I_geom"],
            "raw_net_force_sq": norm_sq_q(ref["raw_net_force"]),
            "raw_centroid_net_torque_sq": norm_sq_q(ref["raw_net_torque"]),
            "drift_raw_residual_sq": repair["raw_residual_sq"],
            "drift_projected_residual_sq": repair["projected_residual_sq"],
            "composite_net_force_sq": norm_sq_q(test["raw_net_force"]),
            "composite_net_torque_sq": norm_sq_q(test["raw_net_torque"]),
            "jacobian_anti_norm_sq": delta["jacobian_anti_norm_sq"],
            "jacobian_norm_sq": delta["jacobian_norm_sq"], "lambda_sq": delta["lambda_sq"],
        })
    raw = case["raw"]
    return {
        "case": "3C", "slice_sha256": manifest["slice"]["sha256"],
        "molecule": "uracil", "atoms": 12, "frames": len(indices),
        "work_unit": "kcal/mol", "quadrature_tolerance_open": OPEN,
        "quadrature_tolerance_loop": LOOP, "curl_ratio_sq_tolerance": CURL,
        "closing_leg": "Synthetic linear segment from frame 110482 to 110453 using endpoint forces.",
        "scope": "Sample-local necessary conditions only. Jacobian norms refer only to the added field.",
        "raw": {
            "provenance_tier": REAL, "provenance_tier_open": REAL,
            "provenance_tier_loop": SYNTH, "method": manifest["method"],
            "residual_sq_tolerance": RAW_TOL, "regular_frames": len(refs),
            "minimum_det_I_geom": min(x["det_I_geom"] for x in refs),
            "open_work": raw["open"]["work"], "energy_change": raw["open"]["energy_change"],
            "open_abs_residual": abs(raw["open"]["work_residual"]),
            "loop_work": raw["loop"]["work"], "loop_abs_residual": abs(raw["loop"]["work"]),
            "closing_leg_work": raw["loop"]["work"] - raw["open"]["work"],
            "open_verdict": raw["open"]["verdict"], "loop_verdict": raw["loop"]["verdict"],
            "jacobian": "DFT Hessian unavailable (jacobian_measured=0; curl witnesses omitted on raw certs).",
        },
        "rigid_body": {
            "provenance_tier": SYNTH, "atom": 0, "drift": DRIFT, "origins": ORIGINS,
            "repairs": len(repairs), "kkt_checks": len(repairs),
            "max_projected_net_force_sq": max(norm_sq_q(x["projected_net_force"]) for x in repairs),
            "max_projected_net_torque_sq": max(norm_sq_q(x["projected_net_torque"]) for x in repairs),
            "collinear": case["singular"][0][2], "coincident": case["singular"][1][2],
        },
        "non_conservatism": {
            "provenance_tier": SYNTH, "bond_pairs": PAIRS, "gamma": GAMMA,
            "momentum_passes": len(case["balanced"]), "peak_lambda_frame": indices[case["peak"]],
            "jacobian_indices": [12, 21],
            "J_ab": case["deltas"][case["peak"]]["J"][12][21],
            "J_ba": case["deltas"][case["peak"]]["J"][21][12],
            "projected_reference_loop_work": case["projected_loop"],
            "min_lambda_sq": min(x["lambda_sq"] for x in case["deltas"]), **case["test"],
        },
        "per_frame": frame_metrics,
    }


def run_case_3c(run_lean: bool = True, run_fault_injections: bool = True) -> dict:
    manifest, digest, indices, r, forces, energies = _load()
    case = _compute(manifest, indices, r, forces, energies)
    source, names = _lean_source(indices, r, forces, energies, case)
    LEAN.parent.mkdir(exist_ok=True)
    LEAN.write_text(source)
    audit = _audit(manifest, indices, case)
    audit["lean"] = _verify(names) if run_lean else {"status": "not_run"}
    audit["lean"]["projection_frame"] = indices[case["peak"]]
    audit["lean"]["work_inputs"] = "Python trapezoid totals checked against exact bounds in Lean."
    verified = audit["lean"].get("axioms", {})
    bundle = _contract_bundle(digest, indices, r, forces, case, verified)
    encoded = json.dumps(bundle, default=rat_to_obj, indent=2)
    bundle = json.loads(encoded)
    validate_run_bundle(**bundle)
    certs = bundle["certs"]
    audit["contracts"] = {"validated": True, "specs": len(bundle["specs"]), "certs": len(certs),
                          "mechanism_refs": 0, "lean_status": Counter(c["lean_status"] for c in certs),
                          "verdicts": Counter(c["verdict"] for c in certs)}
    DUMP.parent.mkdir(parents=True, exist_ok=True)
    audit["fault_injections"] = (_faults(bundle, case, run_lean) if run_fault_injections else
                                 {k: {"status": "not_run"} for k in ("3C-i", "3C-ii", "3C-iii")})
    DUMP.write_text(encoded + "\n")
    REPORT.parent.mkdir(exist_ok=True)
    output = json.dumps(audit, default=rat_to_obj, indent=2)
    REPORT.write_text(output + "\n")
    return json.loads(output)


if __name__ == "__main__":
    result = run_case_3c()
    print(json.dumps({"contracts": result["contracts"], "lean": result["lean"]["status"],
                      "fault_injections": result["fault_injections"]}, indent=2))
