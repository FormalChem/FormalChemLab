"""Replay the PEM point envelopes and the independent AEM drift measurements.

Run with --extract to regenerate the three small input tables from Zenodo.
The default replay uses the tracked slices and requires no network access.
"""
import argparse
import csv
import hashlib
import json
import os
import subprocess
from fractions import Fraction as F
from io import BytesIO
from math import ceil
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from urllib.request import urlretrieve
from zipfile import ZipFile

from openpyxl import load_workbook

from .contracts import (
    canonical_json_sha256, evaluate_empirical_verdict, validate_bundle, validate_contract,
)
from .intervals import Interval, outward_round
from .transcendentals import exp_interval, exp_point_enclosure, ln_interval

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/target_b"
CACHE = ROOT / "outputs/cache"
MANIFEST = ROOT / "data/manifest_b.json"
REPORTS = ROOT / "reports"
LEAN = ROOT / "lean/GeneratedCertB.lean"
TEMPERATURES = (40, 50, 60)
SHIFT = F("0.2")
LICENSE = "CC-BY-4.0"
PEM = "10.5281/zenodo.23086317"
AEM = "10.5281/zenodo.14868077"
EQUATION = "E_cell = E_rev + b * ln(j / j0) + j * R_ohm"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def exact_json(value):
    if isinstance(value, F):
        return str(value)
    if isinstance(value, Interval):
        return {"lower": str(value.lo), "upper": str(value.hi)}
    raise TypeError(type(value).__name__)


def save_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False, default=exact_json) + "\n")


def fetch(doi, name, key, expected):
    url = f"https://zenodo.org/api/records/{doi.split('.')[-1]}/files/{key}/content"
    path = CACHE / name
    if not path.exists():
        with TemporaryDirectory(dir=CACHE) as temp:
            candidate = Path(temp) / name
            urlretrieve(url, candidate)
            if digest(candidate) != expected:
                raise ValueError(f"Unexpected download for {doi}")
            candidate.replace(path)
    sha = digest(path)
    if sha != expected:
        raise ValueError(f"Unexpected cached file for {doi}")
    return path, dict(doi=doi, url=url, sha256=sha, license=LICENSE,
                      attribution=f"https://doi.org/{doi}", bytes=path.stat().st_size)


def table(name, rows, doi, **metadata):
    path = RAW / name
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return dict(path=str(path.relative_to(ROOT)), sha256=digest(path), rows=len(rows),
                source_doi=doi, **metadata)


def durability(path):
    book = load_workbook(path, read_only=True, data_only=True)
    sheet = "20-h durability"
    headers, *rows = book[sheet].iter_rows(min_row=2, values_only=True)
    book.close()
    if headers != ("time/h", "<Ewe/V>", "time/h", "Ewe/V", "time/h", "Ewe/V"):
        raise ValueError("Unexpected durability columns")
    summary = []
    for i in (0, 2, 4):
        series = [(F(str(row[i])), F(str(row[i+1]))) for row in rows if row[i] is not None]
        start, end = series[0][0], series[-1][0]
        bot = [v for t, v in series if 0 <= t - start < F(1, 12)]
        eot = [v for t, v in series if 0 <= end - t < F(1, 12)]
        summary.append(dict(replicate=i//2+1, temperature_C=70, j_A_cm2=2,
                            start_h=start, end_h=end, samples=len(series),
                            bot_n=len(bot), eot_n=len(eot), bot_V=mean(bot),
                            eot_V=mean(eot), drift_V=mean(eot)-mean(bot)))
    return table("durability.csv", summary, AEM, sheet=sheet, columns=list(headers),
                 protocol="10.1126/science.adw7100 Fig. 2C-D",
                 transformation="Per trace, sample means within < 1/12 h of each end. EOT minus BOT.")


def pem_table(archive, eis):
    prefix = "EIS_" if eis else ""
    member = f"Model/experiment_data/{prefix}Polarization_DataPoint_End10Mean.xlsx"
    book = load_workbook(BytesIO(archive.read(member)), read_only=True, data_only=True)
    rows = []
    columns = ["Tset_C", "Currentset_A", "Current_A", "Voltage_V"]
    if eis:
        columns += ["Relec_cell_Ohm", "ASRelec_cell_Ohm_m2"]
    for t in TEMPERATURES:
        sheet = book[f"LCWE_25_10_{t}C_1bara_1L"]
        headers, *data = sheet.values
        if len(data) != (5 if eis else 19) or any("std" in str(h).lower() for h in headers):
            raise ValueError(f"Unexpected data layout in {member}")
        for values in data:
            row = dict(zip(headers, values, strict=True))
            if row["Tset_C"] != t or row["Pset_bar"] != 1:
                raise ValueError("Unexpected operating conditions")
            rows.append({key: row[key] for key in columns})
    book.close()
    return table("hfr.csv" if eis else "polarization.csv", rows, PEM, member=member,
                 sheets=book.sheetnames, std_column=False, transformation="Selected columns, no scaling")


def extract():
    RAW.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    model, pem = fetch(PEM, "Model.zip", "Model.zip",
                       "a85d97de6694c0c36a0b60b8a672330e85b9fcee16cc754a541a379dfd61725d")
    traces, aem = fetch(AEM, "durability.xlsx", "Fig.%202%20IrOx-additives-ionomer.xlsx",
                        "1868c088ddf176d16271d7758c49c74d93fc195e67b3967f6a26ea96c2e5c9c3")
    with ZipFile(model) as archive:
        tables = dict(polarization=pem_table(archive, False), hfr=pem_table(archive, True),
                      durability=durability(traces))
    save_json(MANIFEST, dict(sources=[pem, aem], tables=tables,
                            license_url="https://creativecommons.org/licenses/by/4.0/",
                            pem=dict(stack="LCWE_25_10", series_cells=10, area_cm2=25,
                                     pressure_bar_abs=1, flow_L_min=1)))


def read_table(meta):
    path = ROOT / meta["path"]
    if digest(path) != meta["sha256"]:
        raise ValueError(f"Changed data slice {path.name}")
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def centered(x, radius):
    return Interval(x-radius, x+radius)


def domain(t, j):
    return {"temperature": bounds(Interval.point(t), "degC"),
            "j": bounds(Interval.point(j), "A/cm^2")}


def bounds(iv, unit):
    return dict(lower=str(iv.lo), upper=str(iv.hi), unit=unit)


def observation(metadata, oid, kind, t, j, values, uncertainty):
    hard = uncertainty == "bot_eot_drift"
    obs = dict(schema="observable_observation@1", observation_id=oid, quantity=kind,
               operating_conditions=domain(t, j), unit="V", value_lower=str(values.lo),
               value_upper=str(values.hi), uncertainty_type=uncertainty,
               bound_interpretation="hard_bound" if hard else "standard_uncertainty",
               coverage_factor=None if hard else "1", dataset_doi=metadata["source_doi"],
               dataset_license=LICENSE, data_sha256=metadata["sha256"], source=metadata["path"])
    validate_contract(obs)
    return obs


def drift_audit(rows, metadata):
    observations = []
    for row in rows:
        value = F(row["eot_V"]) - F(row["bot_V"])
        if value != F(row["drift_V"]):
            raise ValueError("Inconsistent drift summary")
        observations.append(observation(metadata, "aem-" + row["replicate"], "EOT_minus_BOT",
                                        row["temperature_C"], row["j_A_cm2"],
                                        Interval.point(value), "bot_eot_drift"))
    values = [F(r["drift_V"]) for r in rows]
    return dict(observations=observations, windows=rows, mean_V=mean(values),
                min_V=min(values), max_V=max(values),
                interpretation="Exact sample differences only. No hard population or PEM transfer bound.")


def fit(t, samples, asr):
    """Enclose OLS at nominal E_rev and R. Fit widths reflect numeric rounding only."""
    erev = centered(F("1.2") + (60-t)*F("0.00085"), F("0.005"))
    resistance = outward_round(Interval(min(asr), max(asr)), 10000) + centered(0, F("0.0005"))
    pairs = [(outward_round(ln_interval(Interval.point(j))[0], 10**12),
              e - j * resistance.midpoint()) for j, e in samples if F("0.02") <= j <= F("0.5")]
    n = len(pairs)
    xm = sum(x for x, _ in pairs) / n
    ym = sum(y for _, y in pairs) / n
    slope = sum((x-xm)*(y-ym) for x, y in pairs) / sum((x-xm)**2 for x, _ in pairs)
    intercept = ym - slope*xm
    log_j0 = outward_round((erev.midpoint() - intercept) / slope, 10**10)
    j0 = outward_round(exp_interval(log_j0)[0], 10**10)
    if not (slope.lo > 0 and 0 < j0.lo <= j0.hi <= min(j for j, _ in samples)):
        raise ValueError("Polarization monotonicity hypotheses failed")
    return dict(E_rev=erev, b=outward_round(slope, 10**6), j0=j0, R_ohm=resistance)


def evaluate(j, box):
    ratios = j / box["j0"]
    # Additional unit in the last place for the independently replayed Taylor remainder.
    log = outward_round(ln_interval(ratios)[0], 10**6) + centered(0, F("0.000001"))
    model = box["E_rev"] + box["b"]*log + j*box["R_ohm"]
    return ratios, log, model


def parameters(t, box, translated=False):
    info = {
        "E_rev": ("V", "assumed", "1.2 + (60 - T_C)*0.00085 V +/- 5 mV"
                  + (" plus 0.2 V injected shift" if translated else "")),
        "b": ("V", "fitted", "OLS slope vs ln(j) at setpoints 0.02 to 0.50 A/cm^2, 1e-6 V grid"),
        "j0": ("A/cm^2", "fitted", "exp((mid E_rev - OLS intercept)/b), 1e-10 A/cm^2 grid"),
        "R_ohm": ("ohm cm^2", "assumed", f"{PEM}, {t} C ASRelec_cell_Ohm_m2 times 10000, "
                  "min/max rounded outward to 0.0001 plus assumed +/- 0.0005 contact tolerance"),
    }
    return [dict(schema="parameter_interval@1", mechanism_ref_id="pem-polarization",
                 graph_sha256=None, parameter=name, **bounds(iv, info[name][0]),
                 basis=info[name][1], provenance=info[name][2]) for name, iv in box.items()]


def curve(t, data, meta):
    samples = [(F(r["Currentset_A"])/25, F(r["Voltage_V"])/10) for r in data["polarization"]
               if int(r["Tset_C"]) == t]
    asr = [F(r["ASRelec_cell_Ohm_m2"])*10000 for r in data["hfr"] if int(r["Tset_C"]) == t]
    box = fit(t, samples, asr)
    points = []
    for i, (j, e) in enumerate(samples):
        obs_iv = centered(e, F("0.001"))
        obs = observation(meta, f"pem-{t}-{i+1}", "mean_cell_voltage", t, j, obs_iv, "assumed")
        ratios, log, model = evaluate(j, box)
        gap = max(F(0), obs_iv.lo-model.hi, model.lo-obs_iv.hi)
        points.append(dict(j=j, observation=obs, ratios=ratios, log=log, model=model,
                           gap_V=gap, fit_point=j <= F("0.5")))
    star = max(p["gap_V"] for p in points)
    sweep = []
    for d in [F(s) for s in ("0", "0.005", "0.01", "0.02", "0.03", "0.05")] + [star]:
        missed = [p["j"] for p in points if evaluate_empirical_verdict(
            p["model"] + centered(0, d), [p["observation"]]) != "consistent"]
        sweep.append(dict(delta_V=d, covered=len(points)-len(missed), missed_j_A_cm2=missed))
    return dict(temperature_C=t, measured_ASR_ohm_cm2=[min(asr), max(asr)],
                box=box, parameters=parameters(t, box), points=points, delta_star_V=star, sweep=sweep)


LEAN_HEADER = """module
public import CertFoundations
public import Mathlib.Tactic.NormNum
public import Mathlib.Tactic.Linarith
import all CertFoundations

public section
namespace FormalChemLab.M1.TargetB
open FormalChemLab.M1

set_option autoImplicit false
set_option maxHeartbeats 2000000

private theorem reduced {r lo hi : ℚ} (hr : |r| ≤ 1 / 2)
    (hl : lo ≤ expPartialSum r 10 - 2 * |r| ^ 10 / 3628800)
    (hh : expPartialSum r 10 + 2 * |r| ^ 10 / 3628800 ≤ hi) :
    (lo : ℝ) ≤ Real.exp (r : ℝ) ∧ Real.exp (r : ℝ) ≤ (hi : ℝ) := by
  have h := exp_bound_small (n := 10) (by decide) hr
  rw [abs_le] at h
  norm_num [Nat.factorial] at h
  constructor
  · have h' : (lo : ℝ) ≤ (expPartialSum r 10 : ℝ) - 2 * |(r : ℝ)| ^ 10 / 3628800 := by
      exact_mod_cast hl
    linarith
  · have h' : (expPartialSum r 10 : ℝ) + 2 * |(r : ℝ)| ^ 10 / 3628800 ≤ (hi : ℝ) := by
      exact_mod_cast hh
    linarith

"""


def exp_proof(name, x, target, lower):
    """One side of an exponential comparison, rounded before powering."""
    _, witness = exp_point_enclosure(x, terms=0)
    k, r = witness["k"], witness["r"]
    _, witness = exp_point_enclosure(x, terms=9-k)
    small = outward_round(witness["r_iv"], 10**11)
    power = 2**k
    if lower:
        lo, hi = 0, target
        claim = f"Real.exp (({x} : ℚ) : ℝ) ≤ (({target} : ℚ) : ℝ)"
    else:
        lo, hi = target, ceil(small.hi**power)
        claim = f"(({target} : ℚ) : ℝ) ≤ Real.exp (({x} : ℚ) : ℝ)"
    if not Interval(lo, hi).contains(small.pow_int(power)):
        raise ValueError("Insufficient exponential precision")
    return f"""private theorem {name} : {claim} := by
  have h := reduced (r := {r}) (lo := {small.lo}) (hi := {small.hi})
    (by norm_num) (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
    (by norm_num [expPartialSum, Finset.sum_range_succ, Nat.factorial])
  have hp := exp_enclosure_of_small_pow (x := {x}) (r := {r}) (k := {k})
    (lo := {lo}) (hi := {hi}) (by norm_num) (by norm_num : (0 : ℚ) ≤ {small.lo})
    h.1 h.2 (by change ({lo} : ℚ) ≤ ({small.lo} : ℚ) ^ ((2 : ℕ) ^ {k}); norm_num)
    (by change ({small.hi} : ℚ) ^ ((2 : ℕ) ^ {k}) ≤ ({hi} : ℚ); norm_num)
  exact hp.{2 if lower else 1}

"""


def hypotheses(box):
    return "\n".join(f"    (h{name} : ({iv.lo} : ℝ) ≤ {name} ∧ {name} ≤ ({iv.hi} : ℝ))"
                     for name, iv in box.items())


def expression(j):
    return f"E_rev + b * Real.log (({j} : ℝ) / j0) + ({j} : ℝ) * R_ohm"


def model_proof(i, point, box):
    j, ratios, log, m = (point[k] for k in ("j", "ratios", "log", "model"))
    prefix = exp_proof(f"expLo{i}", log.lo, ratios.lo, True)
    prefix += exp_proof(f"expHi{i}", log.hi, ratios.hi, False)
    return prefix + f"""theorem model{i} (E_rev b j0 R_ohm : ℝ)
{hypotheses(box)} :
    ({m.lo} : ℝ) ≤ {expression(j)} ∧
    {expression(j)} ≤ ({m.hi} : ℝ) := by
  have order : (({ratios.lo} : ℚ) : ℝ) ≤ (({ratios.hi} : ℚ) : ℝ) := by norm_num
  have left := (log_enclosure_of_exp_bounds (by norm_num) expLo{i}
    (order.trans expHi{i})).1
  have right := (log_enclosure_of_exp_bounds (by norm_num)
    (expLo{i}.trans order) expHi{i}).2
  have h := polarization_enclosure hE_rev.1 hE_rev.2 (by norm_num) hb.1 hb.2
    (by norm_num) hj0.1 hj0.2 (j := {j}) (j_lo := {j}) (j_hi := {j})
    (by norm_num) le_rfl le_rfl (by norm_num) (by norm_num) hR_ohm.1 hR_ohm.2
  constructor
  · apply le_trans _ h.1
    norm_num at left ⊢
    linarith only [left]
  · apply le_trans h.2
    norm_num at right ⊢
    linarith only [right]

"""


def point_proof(i, p, box, delta):
    env = p["model"] + centered(0, delta)
    expr = expression(p["j"])
    return model_proof(i, p, box) + f"""def envelope_L{i} : ℚ := {env.lo}
def envelope_H{i} : ℚ := {env.hi}

theorem envelope{i} (E_rev b j0 R_ohm y : ℝ)
{hypotheses(box)}
    (hd : |y - ({expr})| ≤ ({delta} : ℝ)) :
    (envelope_L{i} : ℝ) ≤ y ∧ y ≤ (envelope_H{i} : ℝ) := by
  exact linear_discrepancy_enclosure
    (model{i} E_rev b j0 R_ohm hE_rev hb hj0 hR_ohm) hd
    (by norm_num [envelope_L{i}]) (by norm_num [envelope_H{i}])

#print axioms envelope{i}

"""


def refutation(i, p, box, delta, shift):
    translated = dict(box, E_rev=box["E_rev"] + shift)
    model = p["model"] + shift
    env = model + centered(0, delta)
    obs = p["observation"]
    expr = expression(p["j"])
    return f"""def measured : RatInterval :=
  ⟨{obs['value_lower']}, {obs['value_upper']}, by norm_num⟩
def shifted : RatInterval := ⟨{env.lo}, {env.hi}, by norm_num⟩

theorem refuteTranslation (E_rev b j0 R_ohm y : ℝ)
{hypotheses(translated)}
    (hy : measured.mem y) : ¬ |y - ({expr})| ≤ ({delta} : ℝ) := by
  have original := model{i} (E_rev - ({shift} : ℝ)) b j0 R_ohm
    (by constructor <;> linarith only [hE_rev]) hb hj0 hR_ohm
  have disjoint : measured.disjoint shifted := by
    left
    norm_num [measured, shifted]
  have h := linear_discrepancy_falsification (y_m := {expr}) (δ := {delta})
    (L_m := {model.lo}) (H_m := {model.hi}) hy disjoint
    (by norm_num [shifted]) (by norm_num [shifted])
  intro hd
  exact h ⟨by linarith only [original.1], by linarith only [original.2], hd⟩

#print axioms refuteTranslation
end FormalChemLab.M1.TargetB
"""


def render(primary):
    box, delta, points = primary["box"], primary["delta_star_V"], primary["points"]
    proofs = [point_proof(i, p, box, delta) for i, p in enumerate(points, 1)]
    return LEAN_HEADER + "".join(proofs) + refutation(len(points), points[-1], box, delta, SHIFT)


def mechanism():
    return dict(schema="mechanism_ref@1", mechanism_ref_id="pem-polarization",
                source_type="standalone_literature", graph_sha256=None, spec_sha256=None,
                equation_sha256=hashlib.sha256(EQUATION.encode()).hexdigest(),
                family="electrolysis_polarization", name="PEM single-cell Tafel plus ohmic voltage",
                module_prefix=None, required_theorems=["FormalChemLab.M1.TargetB.envelope" + str(i)
                                                       for i in range(1, 20)],
                sibling_repo_ref="doi:" + PEM, screen_status="not_applicable", cert_status="verified")


def certificate(mech, params, obs, model, delta, *, lean=False, suffix=""):
    env = model + centered(0, delta)
    digests = dict(mechanism_ref_sha256=canonical_json_sha256(mech),
                   parameter_intervals_sha256=canonical_json_sha256(params),
                   observations_sha256=canonical_json_sha256([obs]))
    cert = dict(schema="model_discrepancy_cert@1", cert_id=obs["observation_id"] + suffix,
                mechanism_ref_id=mech["mechanism_ref_id"], input_digests=digests,
                observation_ids=[obs["observation_id"]], domain=obs["operating_conditions"],
                delta_bound=str(delta), delta_semantics="observable_residual", delta_space="linear",
                envelope_L=str(env.lo), envelope_H=str(env.hi), initial_bound_d0=None,
                trajectory_bound_dX=None, input_bound_dU=None, lipschitz_Lx=None, lipschitz_Lu=None,
                checker_backend="lean4_rat" if lean else "python_interval",
                lean_certificate_path=str(LEAN.relative_to(ROOT)) if lean else None,
                proof_status="verified" if lean else "not_run",
                empirical_verdict=evaluate_empirical_verdict(env, [obs]))
    validate_bundle(mech, params, [obs], cert)
    return cert


def negative_cases(mech, primary):
    point = primary["points"][-1]
    delta = primary["delta_star_V"]
    if point["fit_point"] or point["j"] != 2 or point["gap_V"] != delta or delta <= 0:
        raise ValueError("Expected a limiting held-out high-current observation")
    shifted = dict(primary["box"], E_rev=primary["box"]["E_rev"] + SHIFT)
    params = parameters(60, shifted, translated=True)
    translated = certificate(mech, params, point["observation"], evaluate(point["j"], shifted)[2],
                             delta, suffix="-translated")
    tightened = certificate(mech, primary["parameters"], point["observation"], point["model"],
                            delta/2, suffix="-tightened")
    for cert in (translated, tightened):
        if cert["empirical_verdict"] != "inconsistent_at_coverage":
            raise RuntimeError("Unexpected agreement after perturbation")
    return dict(translation=dict(parameters=params, certificate=translated,
                                 refutation="FormalChemLab.M1.TargetB.refuteTranslation",
                                 refutation_status="verified"),
                tightened_delta=dict(certificate=tightened))


def check_lean(primary):
    env = {**os.environ, "PATH": str(Path.home()/".elan/bin") + os.pathsep + os.environ["PATH"]}

    def run(arg):
        return subprocess.run(["lake", "env", "lean", str(arg)], cwd=LEAN.parent, env=env,
                              capture_output=True, text=True)

    version = run("--version")
    if version.returncode or "version 4.36.0," not in version.stdout:
        raise RuntimeError(version.stdout + version.stderr)
    source = render(primary)
    LEAN.write_text(source)
    result = run(LEAN.name)
    if result.returncode or "sorry" in source + result.stdout or "native_decide" in source:
        raise RuntimeError(result.stdout + result.stderr)
    expected = {f"envelope{i}" for i in range(1, len(primary["points"])+1)} | {"refuteTranslation"}
    axiom_lines = [s for s in result.stdout.splitlines(keepends=True) if "depends on axioms:" in s]
    if len(axiom_lines) != len(expected) or any(
        f"'FormalChemLab.M1.TargetB.{name}'" not in result.stdout for name in expected
    ):
        raise RuntimeError("Incomplete axiom output")
    (REPORTS / "target_b_axioms.txt").write_text("".join(axiom_lines))
    with TemporaryDirectory() as directory:
        bad = Path(directory) / "TamperedB.lean"
        declaration = "def envelope_H19 : ℚ := "
        bad.write_text(source.replace(declaration, declaration + "-1/1000 + ", 1))
        rejected = run(bad)
        line = next(i for i, s in enumerate(source.splitlines(), 1) if "norm_num [envelope_H19]" in s)
        diagnostic = rejected.stdout + rejected.stderr
        if rejected.returncode <= 0 or not any(
            f"{bad.name}:{line}:" in s and "error:" in s for s in diagnostic.splitlines()
        ):
            raise RuntimeError("Expected an endpoint proof error\n" + diagnostic)
    return (dict(version="4.36.0", exit_code=result.returncode, axioms="reports/target_b_axioms.txt",
                 point_theorems=len(expected)-1, certificate=str(LEAN.relative_to(ROOT))),
            dict(endpoint="envelope_H19", change_V="-1/1000", error_line=line,
                 exit_code=rejected.returncode))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", action="store_true", help="refresh slices from pinned workbooks")
    if parser.parse_args().extract:
        extract()
    REPORTS.mkdir(parents=True, exist_ok=True)
    meta = json.loads(MANIFEST.read_text())["tables"]
    data = {k: read_table(v) for k, v in meta.items()}
    drift = drift_audit(data["durability"], meta["durability"])
    curves = [curve(t, data, meta["polarization"]) for t in TEMPERATURES]
    primary = next(c for c in curves if c["temperature_C"] == 60)
    lean, tamper = check_lean(primary)
    mech = mechanism()
    negatives = negative_cases(mech, primary)
    negatives["tampered_endpoint"] = tamper
    for c in curves:
        for i, p in enumerate(c["points"], 1):
            p["certificate"] = certificate(mech, c["parameters"], p["observation"], p["model"],
                                           c["delta_star_V"], lean=c is primary)
            if c is primary:
                p["theorem"] = f"FormalChemLab.M1.TargetB.envelope{i}"
        del c["box"]
        print(f"{c['temperature_C']} C: delta_star={float(c['delta_star_V'])*1000:.6f} mV, "
              f"coverage counts={[s['covered'] for s in c['sweep']]}")
    drift["mean_over_pem_60C_delta_star"] = drift["mean_V"] / primary["delta_star_V"]
    audit = dict(
        equation=EQUATION, equation_encoding="UTF-8", mechanism=mech,
        manifest="data/manifest_b.json", primary_temperature_C=60,
        current_density="Currentset_A / 25 cm^2. Current_A is retained separately.",
        voltage="Voltage_V / 10. Assumed standard uncertainty 0.001 V per mean cell, k=1.",
        fit="OLS of E_cell minus j times midpoint R_ohm on ln(j), at midpoint E_rev. "
            "Fitted intervals enclose numerical rounding only.",
        coverage="Closed interval intersection per setpoint. Maximum gap over all points gives "
                 "delta_star for this sample. No joint parameter fit or predictive guarantee.",
        lean_scope="60 C only. Conditional on the parameter intervals and pointwise residual bound.",
        curves=curves, aem_durability=drift, lean=lean, negative_checks=negatives,
    )
    save_json(REPORTS / "target_b_audit.json", audit)
    print(f"AEM mean drift={float(drift['mean_V'])*1000:.6f} mV")
    print("translation:", negatives["translation"]["certificate"]["empirical_verdict"])
    print("tightened delta:", negatives["tightened_delta"]["certificate"]["empirical_verdict"])
    print("Lean exit:", lean["exit_code"], "tampered exit:", tamper["exit_code"])


if __name__ == "__main__":
    main()
