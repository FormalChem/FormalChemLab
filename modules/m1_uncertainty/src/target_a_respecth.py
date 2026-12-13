"""Replay the ReSpecTh v2.1 ethanol + OH interval calculation and certificates."""

import hashlib
import json
import os
import re
import subprocess
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from fractions import Fraction as F
from functools import cache
from pathlib import Path
from zipfile import ZipFile

from .contracts import (canonical_json_sha256, evaluate_empirical_verdict,
                        validate_bundle, validate_contract)
from .intervals import Interval, outward_round
from .transcendentals import exp_point_enclosure, ln_interval, ln_point_enclosure

ROOT = Path(__file__).resolve().parents[1]
LEAN = ROOT / "lean" / "GeneratedCertA.lean"
REPORTS = ROOT / "reports"
OUTPUT = ROOT / "outputs" / "target_a"
UNIT = "cm3 mol-1 s-1"
EQUATION = {"reaction": "C2H5OH+OH=PRODUCTS", "law": "k=A*exp(-B/T)",
            "B": "Ea/R", "B_unit": "K", "T_unit": "K", "k_unit": UNIT, "A_unit": UNIT}
LOG_GRID = 10**10


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def archive(manifest):
    path = ROOT / manifest["path"]
    if path.exists():
        data = path.read_bytes()
    else:
        with urllib.request.urlopen(manifest["url"], timeout=60) as response:
            data = response.read(manifest["bytes"] + 1)
    if len(data) != manifest["bytes"] or hashlib.sha256(data).hexdigest() != manifest["sha256"]:
        raise ValueError("ReSpecTh archive mismatch")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)
    return path


def parse_group(z, member):
    root = ET.fromstring(z.read(f"{Path(z.filename).stem}/{member}"))
    group, = root.findall("dataGroup")
    fields = {p.attrib["name"]: p.attrib for p in group.findall("property")}
    rows = [{key: F(point.findtext(field["id"])) for key, field in fields.items()}
            for point in group.findall("dataPoint")]
    return root, fields, rows


def fixtures(z, members):
    result = {}
    for member in members:
        root, fields, rows = parse_group(z, member)
        tag = fields["uncertainty"]
        values = [row["uncertainty"] for row in rows]
        reference_unit = fields[tag["reference"]]["units"]
        result[member] = dict(doi=root.findtext("fileDOI"), count=len(rows), tag=tag,
                              values=list(map(str, values)), reference_unit=reference_unit,
                              reference_unit_matches=reference_unit == tag["units"])
    return result


def bounds(iv, unit):
    return dict(lower=str(iv.lo), upper=str(iv.hi), unit=unit)


@dataclass(frozen=True)
class Point:
    temperature: F
    rate: F
    domain: Interval
    observed: Interval
    record: dict


def ingest(manifest):
    with ZipFile(archive(manifest)) as z:
        root, fields, rows = parse_group(z, manifest["rate_member"])
        examples = fixtures(z, manifest["fixture_members"])
    units = fields["rate constant"]["units"]
    if (sorted(units.split()) != sorted(UNIT.split()) or fields["temperature"]["units"] != "K"
            or root.find("reaction").get("preferredKey") != EQUATION["reaction"]
            or root.findtext("bibliographyLink/referenceDOI") != manifest["fit"]["doi"]
            or "uncertainty" in fields):
        raise ValueError("Unexpected rate dataset or uncertainty metadata")
    meta = dict(doi=root.findtext("fileDOI"), method=root.findtext("method"),
                table=root.findtext("bibliographyLink/table"), properties=fields,
                native_uncertainty_columns=0, count=len(rows), normalized_unit=UNIT)
    assumptions = manifest["assumptions"]
    dt, dr = F(assumptions["temperature_K"]), F(assumptions["relative_rate"])
    points = []
    for index, row in enumerate(rows, 1):
        t, k = row["temperature"], row["rate constant"]
        domain = Interval(t - dt, t + dt)
        observed = k * Interval(1 - dr, 1 + dr)
        if min(domain.lo, observed.lo) <= 0:
            raise ValueError("Expected positive temperature and rate")
        record = dict(schema="observable_observation@1", observation_id=f"{meta['doi']}:{index}",
                      quantity="k", operating_conditions={"T": bounds(domain, "K")},
                      value_lower=str(observed.lo), value_upper=str(observed.hi), unit=UNIT,
                      uncertainty_type="assumed", bound_interpretation="expanded_uncertainty",
                      coverage_factor=assumptions["coverage_factor"], dataset_doi=manifest["doi"],
                      dataset_license=manifest["license"], data_sha256=manifest["sha256"],
                      source=f"{meta['doi']}, row {index}, {manifest['fit']['doi']} Table S1. "
                             f"{assumptions['source']} Expanded +/-{dr} relative k, +/-{dt} K.")
        points.append(Point(t, k, domain, observed, record))
    return points, meta, examples


@cache
def log_bounds(iv):
    # Leave one last-place unit for the independent inverse-exp proof.
    return outward_round(ln_interval(iv)[0], LOG_GRID) + Interval(-1, 1) / LOG_GRID


@dataclass(frozen=True)
class Box:
    name: str
    a: Interval
    b: Interval

    def model(self, point):
        return outward_round(log_bounds(self.a) - self.b / point.domain, LOG_GRID)


def boxes(fit):
    a = F(fit["A_cm3_molecule-1_s-1"]) * F(fit["molecules_per_mol"])
    b = F(fit["Ea_over_R_K"])
    db = F(fit["Ea_over_R_half_width_K"])
    da = F(fit["tight_relative_A"])
    tight_db = F(fit["tight_Ea_over_R_half_width_K"])
    tight = Box("tight", a * Interval(1 - da, 1 + da), Interval(b - tight_db, b + tight_db))
    literature = Box("literature", Interval(*fit["literature_A_molar"]), Interval(b - db, b + db))
    return tight, literature, Box("translated", tight.a, tight.b + 2500)


def minimum_delta(box, points):
    # Overlap iff both signed log gaps are <= delta. Bound the true threshold
    # before any output rounding, then use its upper endpoint on the sweep.
    gaps = [Interval.point(0)]
    for p in points:
        gaps.extend([ln_point_enclosure(p.observed.lo / box.a.hi)[0] + box.b.lo / p.domain.hi,
                     -ln_point_enclosure(p.observed.hi / box.a.lo)[0] - box.b.hi / p.domain.lo])
    return outward_round(Interval(max(g.lo for g in gaps), max(g.hi for g in gaps)), LOG_GRID)


@cache
def exp_witness(x):
    _, w = exp_point_enclosure(x, terms=8)
    reduced = outward_round(w["r_iv"], 10**16)
    full = outward_round(reduced ** (2 ** w["k"]), 1)
    return full, reduced, w


def envelope(model, delta):
    return Interval(exp_witness(model.lo - delta)[0].lo, exp_witness(model.hi + delta)[0].hi)


def exp_lemma(name, x):
    full, reduced, w = exp_witness(x)
    r, k, n = w["r"], w["k"], w["terms"] + 1
    return f"""private theorem {name} :
    (({full.lo} : ℚ) : ℝ) ≤ Real.exp (({x} : ℚ) : ℝ) ∧
    Real.exp (({x} : ℚ) : ℝ) ≤ (({full.hi} : ℚ) : ℝ) := by
  have h := Real.exp_bound (x := (({r} : ℚ) : ℝ)) (n := {n}) (by norm_num) (by decide)
  norm_num [Finset.sum_range_succ, Nat.factorial, abs_le] at h
  refine exp_enclosure_of_small_pow (x := {x}) (r := {r}) (k := {k})
    (lo_r := {reduced.lo}) (hi_r := {reduced.hi}) (by norm_num) (by norm_num) ?_ ?_ ?_ ?_
  · norm_num; linarith only [h]
  · norm_num; linarith only [h]
  · change ({full.lo} : ℚ) ≤ ({reduced.lo} : ℚ) ^ ((2 : ℕ) ^ {k})
    norm_num
  · change ({reduced.hi} : ℚ) ^ ((2 : ℕ) ^ {k}) ≤ ({full.hi} : ℚ)
    norm_num

"""


HEADER = """module
public import CertFoundations
public import Mathlib.Tactic.NormNum
public import Mathlib.Tactic.Linarith
import all CertFoundations

public section
namespace FormalChemLab.M1.TargetA
set_option maxHeartbeats 2000000

"""

def log_lemma(name, iv):
    logs = log_bounds(iv)
    return (exp_lemma(name + "Lo", logs.lo) + exp_lemma(name + "Hi", logs.hi) +
            f"""private theorem {name} (x : ℝ) (hx : {iv.lo} ≤ x ∧ x ≤ {iv.hi}) :
    (({logs.lo} : ℚ) : ℝ) ≤ Real.log x ∧ Real.log x ≤ (({logs.hi} : ℚ) : ℝ) := by
  have lower := {name}Lo.2
  have upper := {name}Hi.1
  have h₁ := log_enclosure_of_exp_bounds (x := {iv.lo})
    (lo := {logs.lo}) (hi := {logs.hi}) (by norm_num)
    (lower.trans (by norm_num)) (le_trans (by norm_num) upper)
  have h₂ := log_enclosure_of_exp_bounds (x := {iv.hi})
    (lo := {logs.lo}) (hi := {logs.hi}) (by norm_num)
    (lower.trans (by norm_num)) (le_trans (by norm_num) upper)
  have hm := log_mono_enclosure (by norm_num) hx.1 hx.2
  norm_num at h₁ h₂ ⊢
  exact ⟨h₁.1.trans hm.1, hm.2.trans h₂.2⟩

""")


RATE = "(A * Real.exp (-(B / (1 * T))))"


def hypotheses(box, p):
    return f"""(A B T : ℝ)
    (ha : {box.a.lo} ≤ A ∧ A ≤ {box.a.hi})
    (hb : {box.b.lo} ≤ B ∧ B ≤ {box.b.hi})
    (ht : {p.domain.lo} ≤ T ∧ T ≤ {p.domain.hi})"""


def model_lemma(box, p):
    model = box.model(p)
    a_name = "literatureA" if box.name == "literature" else "tightA"
    return f"""private theorem {box.name}Model {hypotheses(box, p)} :
    0 < {RATE} ∧ (({model.lo} : ℚ) : ℝ) ≤ Real.log {RATE} ∧
    Real.log {RATE} ≤ (({model.hi} : ℚ) : ℝ) := by
  have h := arrhenius_log_enclosure (R := 1) (by norm_num) ha.1 ha.2
    hb.1 hb.2 (by norm_num) (by norm_num) (by norm_num) ht.1 ht.2
  have hl := ({a_name} {box.a.lo} ⟨le_rfl, by norm_num⟩).1
  have hu := ({a_name} {box.a.hi} ⟨by norm_num, le_rfl⟩).2
  refine ⟨mul_pos (lt_of_lt_of_le (by norm_num) ha.1) (Real.exp_pos _), ?_, ?_⟩
  · apply le_trans _ h.1
    norm_num at hl ⊢
    linarith only [hl]
  · apply le_trans h.2
    norm_num at hu ⊢
    linarith only [hu]

"""


@dataclass(frozen=True)
class Case:
    name: str
    box: Box
    point: Point
    delta: F

    @property
    def interval(self):
        return envelope(self.box.model(self.point), self.delta)

    @property
    def verdict(self):
        return evaluate_empirical_verdict(self.interval, [self.point.record])


def forward(case):
    name, box, p, d = case.name, case.box, case.point, case.delta
    model = box.model(p)
    lo, hi = model.lo - d, model.hi + d
    env = case.interval
    upper = "envelope_H" if name == "tightStar" else str(env.hi)
    extra = f"def envelope_H : ℚ := {env.hi}\n\n" if name == "tightStar" else ""
    simplify = " [envelope_H]" if name == "tightStar" else ""
    return (exp_lemma(name + "Lo", lo) + exp_lemma(name + "Hi", hi) + extra +
            f"""theorem {name} {hypotheses(box, p)}
    (y : ℝ) (hy : 0 < y)
    (hd : |Real.log y - Real.log {RATE}| ≤ (({d} : ℚ) : ℝ)) :
    (({env.lo} : ℚ) : ℝ) ≤ y ∧ y ≤ (({upper} : ℚ) : ℝ) := by
  obtain ⟨hp, hl, hu⟩ := {box.name}Model A B T ha hb ht
  have h := log_discrepancy_enclosure (L_log := {lo}) (H_log := {hi})
    hp le_rfl le_rfl hy hd hl hu (by norm_num) (by norm_num)
  have e := exp_mono_enclosure h.1 h.2
  rw [Real.exp_log hy] at e
  refine ⟨{name}Lo.1.trans e.1, e.2.trans ({name}Hi.2.trans ?_)⟩
  norm_num{simplify}

#print axioms {name}

""")


def refutation(case):
    name, box, p, d = case.name, case.box, case.point, case.delta
    model, obs = box.model(p), log_bounds(p.observed)
    return f"""theorem {name}Refutation {hypotheses(box, p)}
    (y : ℝ) (hy : {p.observed.lo} ≤ y ∧ y ≤ {p.observed.hi}) :
    ¬ |Real.log y - Real.log {RATE}| ≤ (({d} : ℚ) : ℝ) := by
  obtain ⟨hp, hl, hu⟩ := {box.name}Model A B T ha hb ht
  let obs : RatInterval := ⟨{obs.lo}, {obs.hi}, by norm_num⟩
  let env : RatInterval := ⟨{model.lo - d}, {model.hi + d}, by norm_num⟩
  have ho : obs.mem (Real.log y) := observedLog y hy
  have hs : obs.disjoint env := Or.inr (by norm_num [env, obs])
  have hn := log_discrepancy_falsification (y_m := {RATE}) (δ_ln := (({d} : ℚ) : ℝ))
    hp (lt_of_lt_of_le (by norm_num) hy.1) ho hs hl hu
    (by norm_num [env]) (by norm_num [env])
  exact fun hd => hn ⟨le_rfl, le_rfl, hd⟩

#print axioms {name}Refutation

"""


def lean_source(cases):
    star, published, translated, tightened = cases
    p = star.point
    parts = [HEADER, log_lemma("tightA", star.box.a), log_lemma("literatureA", published.box.a),
             log_lemma("observedLog", p.observed)]
    parts.extend(model_lemma(c.box, p) for c in (star, published, translated))
    parts.extend(forward(c) for c in cases)
    parts.extend(refutation(c) for c in (translated, tightened))
    return "".join(parts) + "end FormalChemLab.M1.TargetA\n"


def select_cases(box_set, points):
    tight, literature, translated = box_set
    point, = [p for p in points if p.temperature == 1287]
    star = minimum_delta(tight, points).hi
    return (Case("tightStar", tight, point, star), Case("publishedZero", literature, point, F(0)),
            Case("translatedFault", translated, point, star),
            Case("tightenedFault", tight, point, star / 2))


def check_lean(cases):
    source = lean_source(cases)
    if re.search(r"\b(sorry|native_decide|admit)\b", source):
        raise ValueError("Unexpected proof bypass")
    LEAN.write_text(source, encoding="utf-8")
    env = os.environ.copy()
    env["PATH"] = str(Path.home() / ".elan" / "bin") + os.pathsep + env["PATH"]

    def run(argument):
        return subprocess.run(["lake", "env", "lean", argument], env=env, cwd=LEAN.parent,
                              text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    version = run("--version")
    if version.returncode or "version 4.36.0," not in version.stdout:
        raise RuntimeError(version.stdout)
    result = run(LEAN.name)
    names = [c.name for c in cases] + [c.name + "Refutation" for c in cases[2:]]
    expected = [f"'FormalChemLab.M1.TargetA.{name}' depends on axioms: "
                "[propext, Classical.choice, Quot.sound]" for name in names]
    if result.returncode or result.stdout.splitlines() != expected:
        raise RuntimeError(result.stdout)
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "target_a_axioms.txt").write_text(result.stdout, encoding="utf-8")

    star = cases[0]
    upper = star.interval.hi
    changed = upper - 1
    # Independently exclude the reduced upper endpoint at the locked log bound.
    x = star.box.model(star.point).hi + star.delta
    exp_upper = exp_point_enclosure(x, terms=16)[0]
    if not changed < exp_upper.lo <= exp_upper.hi <= upper:
        raise ArithmeticError("Python failed to reject endpoint perturbation")
    marker = f"def envelope_H : ℚ := {upper}"
    damaged = source.replace(marker, f"def envelope_H : ℚ := {changed}", 1)
    with tempfile.TemporaryDirectory() as directory:
        copy = Path(directory) / "Tampered.lean"
        copy.write_text(damaged, encoding="utf-8")
        negative = run(str(copy))
    if (negative.returncode <= 0 or "error: unsolved goals" not in negative.stdout
            or "⊢ False" not in negative.stdout or negative.stdout.count("error:") != 1):
        raise RuntimeError(f"Unexpected tamper result: {negative.stdout}")
    print(result.stdout, end="")
    print(f"Tampered.lean exit {negative.returncode}: unsolved goals, target False")
    return (dict(command="lake env lean GeneratedCertA.lean", cwd="lean", version="4.36.0",
                 exit_code=result.returncode, theorems=names, axioms_file="reports/target_a_axioms.txt",
                 axioms=["propext", "Classical.choice", "Quot.sound"], temperature_K=str(star.point.temperature)),
            dict(theorem=star.name, envelope_H=str(upper), tampered_H=str(changed),
                 python_rejected=True, lean_exit_code=negative.returncode, goal="False"))


def mechanism():
    return dict(schema="mechanism_ref@1", mechanism_ref_id="respecth-k10003002-arrhenius",
                source_type="standalone_literature", graph_sha256=None, spec_sha256=None,
                equation_sha256=canonical_json_sha256(EQUATION), family="elementary_kinetics",
                name=EQUATION["reaction"], module_prefix=None, required_theorems=[
                    "FormalChemLab.M1.arrhenius_log_enclosure",
                    "FormalChemLab.M1.log_discrepancy_enclosure"],
                sibling_repo_ref="FormalChem/FormalChem/ChemPaperLib/Kinetics/ArrheniusLaw.lean",
                screen_status="not_applicable", cert_status="verified")


def parameters(box, fit, mech):
    records = []
    for key, iv, unit in (("A", box.a, UNIT), ("Ea_over_R", box.b, "K")):
        if box.name == "literature":
            detail = fit["conversion"] if key == "A" else "Published slope interval in K."
        elif key == "A":
            detail = f"Assumed +/-{fit['tight_relative_A']} relative to the converted nominal A."
        else:
            detail = f"Assumed +/-{fit['tight_Ea_over_R_half_width_K']} K about nominal Ea/R."
            if box.name == "translated":
                detail += " Fault injection adds 2500 K to both endpoints."
        records.append(dict(schema="parameter_interval@1", mechanism_ref_id=mech["mechanism_ref_id"],
                            graph_sha256=None, parameter=key, **bounds(iv, unit),
                            basis="literature" if box.name == "literature" else "assumed",
                            provenance=f"{fit['doi']}, {fit['source']}. {detail}"))
    return records


def store_record(name, record):
    validate_contract(record)
    write_json(OUTPUT / f"{name}.json", record)


def save_certificate(case, mech, params, verified):
    obs = [case.point.record]
    env = case.interval
    digests = dict(mechanism_ref_sha256=canonical_json_sha256(mech),
                   parameter_intervals_sha256=canonical_json_sha256(params),
                   observations_sha256=canonical_json_sha256(obs))
    record = dict(schema="model_discrepancy_cert@1", cert_id=case.name,
                  mechanism_ref_id=mech["mechanism_ref_id"], input_digests=digests,
                  observation_ids=[obs[0]["observation_id"]], domain=obs[0]["operating_conditions"],
                  delta_bound=str(case.delta), delta_semantics="observable_residual", delta_space="log",
                  envelope_L=str(env.lo), envelope_H=str(env.hi), empirical_verdict=case.verdict,
                  initial_bound_d0=None, trajectory_bound_dX=None, input_bound_dU=None,
                  lipschitz_Lx=None, lipschitz_Lu=None,
                  checker_backend="lean4_rat" if verified else "python_interval",
                  lean_certificate_path="lean/GeneratedCertA.lean" if verified else None,
                  proof_status="verified" if verified else "not_run")
    validate_bundle(mech, params, obs, record)
    store_record("certificates/" + case.name, record)


def widths(values):
    return {"mean": str(sum(values) / len(values)), "max": str(max(values))}


def sweep(box, points, mech, params, proofs):
    star = minimum_delta(box, points)
    grid = [(f"grid_{i}", F(i, 20)) for i in range(7)] + [("delta_star", star.hi)]
    baseline = [envelope(box.model(p), 0).width() for p in points]
    rows = []
    for label, d in grid:
        cases = []
        for index, p in enumerate(points, 1):
            name = f"{box.name}_{label}_{index}"
            # One concrete theorem per box at the limiting temperature.
            proof = next((c for c in proofs if c.box == box and c.point == p and c.delta == d
                          and label == ("delta_star" if box.name == "tight" else "grid_0")), None)
            case = proof or Case(name, box, p, d)
            save_certificate(case, mech, params, proof is not None)
            cases.append(case)
        missed = [str(c.point.temperature) for c in cases if c.verdict != "consistent"]
        covered = len(points) - len(missed)
        total = [c.interval.width() for c in cases]
        increments = [w - b for w, b in zip(total, baseline, strict=True)]
        if min(increments) < 0 or (label == "delta_star" and missed):
            raise ArithmeticError("Invalid width or covering threshold")
        rows.append(dict(label=label, delta_ln=str(d), covered=covered, count=len(points),
                         coverage_rate=str(F(covered, len(points))), missed_K=missed,
                         baseline_width=widths(baseline), incremental_width=widths(increments),
                         total_width=widths(total), certificate_ids=[c.name for c in cases]))
    print(f"{box.name}: delta_star in [{star.lo}, {star.hi}], "
          f"coverage counts {[r['covered'] for r in rows]}")
    return dict(delta_star_lower=str(star.lo), delta_star_upper=str(star.hi), rows=rows)


def main():
    manifest = json.loads((ROOT / "data/manifest_a.json").read_text(encoding="utf-8"))
    points, meta, examples = ingest(manifest)
    fit = manifest["fit"]
    box_set = boxes(fit)
    cases = select_cases(box_set, points)
    if [c.verdict for c in cases] != ["consistent"] * 2 + ["inconsistent_at_coverage"] * 2:
        raise ArithmeticError("Unexpected empirical verdict")
    lean, tamper = check_lean(cases)
    mech = mechanism()
    store_record("mechanism", mech)
    params = {b.name: parameters(b, fit, mech) for b in box_set}
    for name, records in params.items():
        for record in records:
            store_record(f"parameters/{name}_{record['parameter']}", record)
    measurements = []
    for index, point in enumerate(points, 1):
        store_record(f"observations/row_{index}", point.record)
        measurements.append(dict(id=point.record["observation_id"], T_K=str(point.temperature),
                                 k=str(point.rate), observed=bounds(point.observed, UNIT),
                                 temperature=bounds(point.domain, "K")))
    results = {b.name: sweep(b, points, mech, params[b.name], cases[:2]) for b in box_set[:2]}
    faults = {}
    for case in cases[2:]:
        save_certificate(case, mech, params[case.box.name], True)
        faults[case.name] = dict(box=case.box.name, delta_ln=str(case.delta),
                                 temperature_K=str(case.point.temperature),
                                 envelope=bounds(case.interval, UNIT), empirical_verdict=case.verdict,
                                 observed=bounds(case.point.observed, UNIT),
                                 refutation=case.name + "Refutation")
    faults["tampered_endpoint"] = tamper
    center = F(fit["A_cm3_molecule-1_s-1"])
    offset = F(fit["A_half_width"])
    converted = Interval(center - offset, center + offset) * F(fit["molecules_per_mol"])
    count = sum(len(row["certificate_ids"]) for v in results.values() for row in v["rows"]) + 2
    audit = dict(manifest="data/manifest_a.json", dataset=meta, assumptions=manifest["assumptions"],
                 native_uncertainty_fixtures=examples, equation=EQUATION,
                 equation_sha256=mech["equation_sha256"], exact_converted_A=bounds(converted, UNIT),
                 parameters=params, measurements=measurements, width_unit=UNIT,
                 coverage_rule="Nonempty closed interval intersection at each row independently",
                 baseline="Parameter box and temperature tolerance at zero discrepancy",
                 delta_star="Upper bound on the minimum common log discrepancy before output rounding",
                 sweep=results, fault_injections=faults, lean=lean,
                 contracts=dict(directory="outputs/target_a", validated_certificates=count,
                                lean_verified_ids=[c.name for c in cases],
                                python_only_certificates=count - len(cases)))
    write_json(REPORTS / "target_a_audit.json", audit)
    print(f"Validated {count} bundles, {len(cases)} Lean certificates, {len(faults)} fault checks")


if __name__ == "__main__":
    main()
