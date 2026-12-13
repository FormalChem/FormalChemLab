"""Offline ODHE discrimination on low-conversion MoVTeNb runs."""

import csv
import hashlib
import json
import os
import subprocess
import tempfile
from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import cache
from pathlib import Path

from . import contracts_m2 as contracts
from . import oed_engine as oed
from .m1_bridge import (Interval, canonical_json_sha256, evaluate_empirical_verdict,
                        exp_interval, ln_interval, outward_round)
from .rat_sqrt import empirical_bernstein_halfwidth, sqrt_interval, sqrt_upper
from .subdivision import subdivide_enclosure

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/case_2a"
OUT = ROOT / "outputs/case_2a"
REPORTS = ROOT / "reports"
LEAN = ROOT / "lean/GeneratedDiscCertA.lean"
MANIFEST = ROOT / "data/manifest_2a_odhe.json"
ZIP = ROOT / "outputs/cache/Trustworthy_Heterogeneous_Kinetics_Zenodo_v2.zip"
LOW = "ethane_low_conversion_15pct_master.csv"
ALL = "ethane_feed_all_103.csv"
DOI = "10.5281/zenodo.24381513"
RATE = "rC2H6_cons_mmol_h_gcat"
UNIT = "mmol/(h gcat)"
AXES = {"T_K": "K", "pC2H6_in_bar": "bar", "pO2_in_bar": "bar"}
ALPHA, RANGE = Q(1, 20), Q(324)
CRITERIA = ("set_disjointness", "max_interval_separation", "cost_weighted_separation")
BASELINES = ("hunter_reiner", "box_hill", "buzzi_ferraris_forzatti")
LAWS = {
    "M1": "k590*f*pE*sqrt(pO)",
    "M2": "k590*f*pE*sqrt(pO)/(1+K_E*pE)",
    "M3": "f*x*y/(x+y), x=k_red590*pE, y=k_ox590*sqrt(pO), nu=1",
}
THERMAL = "f=exp(B*(1/590-1/T)), B=Ea/R, k590=A*exp(-B/590)"
PARAM_UNITS = {"k590": UNIT + "/bar^(3/2)", "B": "K", "K_E": "1/bar",
               "k_red590": UNIT + "/bar", "k_ox590": UNIT + "/bar^(1/2)"}
ENERGIES = range(4000, 16001, 500)
SHAPES = (Q(1, 4), Q(1, 2), *map(Q, range(1, 13)))
BUDGET = 8


def encode(value):
    if isinstance(value, Q):
        return str(value)
    if isinstance(value, Interval):
        return [str(value.lo), str(value.hi)]
    raise TypeError(type(value))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, default=encode, indent=2, allow_nan=False) + "\n")


def read_csv(name):
    with (RAW / name).open(newline="") as f:
        return [{key: Q(value) for key, value in row.items()} for row in csv.DictReader(f)]


def condition(row):
    return tuple(row[key] for key in AXES)


def nominal(row):
    t, e, o = condition(row)
    return round(t, 0), round(e, 2), round(o, 2)


def groups(rows, key=nominal):
    result = defaultdict(list)
    for row in rows:
        result[key(row)].append(row)
    return result


def ids(rows):
    return [int(r["id"]) for r in rows]


def extent(values):
    data = list(values)
    return Interval(min(data), max(data))


def replicate_stats(rows):
    result = []
    for u, group in groups(rows).items():
        if len(group) < 2:
            continue
        stats = empirical_bernstein_halfwidth([r[RATE] for r in group], RANGE, ALPHA)
        m, h = stats["mean"], stats["halfwidth"]
        result.append(dict(nominal=u, ids=ids(group), exact=len(groups(group, condition)) == 1,
                           empirical_bracket=[stats["sample_min"], stats["sample_max"]],
                           bernstein_bracket=[m - h, m + h], **stats))
    return result


def provenance(tables):
    # The tracked manifest allows replay from just the licensed slices.
    archive = (hashlib.sha256(ZIP.read_bytes()).hexdigest() if ZIP.exists() else
               json.loads(MANIFEST.read_text())["archive"]["sha256"])
    files = {}
    for name in (LOW, ALL, "LICENSE_DATA_AND_RIGHTS.md"):
        path = RAW / name
        entry = files[name] = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                   path=str(path.relative_to(ROOT)),
                                   member=("odhe/source/data/processed/" if name in tables else "") + name)
        if name in tables:
            rows = tables[name]
            entry.update(rows=len(rows), columns=list(rows[0]),
                         ranges={k: extent(r[k] for r in rows) for k in
                                 [*AXES, "carbon_balance_ratio", "X_C2H6", RATE]},
                         exact_replicate_ids=[ids(g) for g in groups(rows, condition).values()
                                              if len(g) > 1],
                         nominal_bins=len(groups(rows)),
                         replicate_groups=[ids(g) for g in groups(rows).values() if len(g) > 1])
            entry["replicate_count"] = len(entry["replicate_groups"])
    manifest = dict(
        primary={"attribution": "Hinrichsen (2020), ODHE over MoVTeNb mixed metal oxides",
                 "doi": "10.17632/dtvyn28tzx.1", "url": "https://doi.org/10.17632/dtvyn28tzx.1",
                 "article_doi": "10.1016/j.cej.2019.123195", "license": "CC-BY-4.0"},
        archive={"doi": DOI, "url": "https://zenodo.org/records/24381513/files/" + ZIP.name,
                 "path": str(ZIP.relative_to(ROOT)), "sha256": archive,
                 "member_root": "Trustworthy_Heterogeneous_Kinetics_Reproducibility_v2_PUBLIC/",
                 "scripts_license": "MIT", "rights": "Mixed rights. Only ODHE slices used."},
        files=files, observable=RATE, unit=UNIT,
        grouping="Nearest 1 K and 0.01 bar for each inlet pressure, ties to even. "
                 "Nominal repeats can differ in catalyst mass, feed rate and actual conditions.",
        subset="X_C2H6 < 3/20. Exact input values retained, including carbon imbalance.")
    if MANIFEST.exists():
        if json.loads(MANIFEST.read_text()) != json.loads(json.dumps(manifest, default=encode)):
            raise ValueError("ODHE provenance differs from the tracked manifest")
    else:
        write(MANIFEST, manifest)
    return files[LOW]["sha256"]


@cache
def thermal(t, b):
    return outward_round(exp_interval(b * (Q(1, 590) - 1 / t))[0], 10**12)


@cache
def oxygen(o):
    return outward_round(sqrt_interval(o), 10**12)


def factors(u, box):
    t, e, o = u
    return thermal(t, box["B"]), box["k_red590"] * e, box["k_ox590"] * oxygen(o)


def predict(model, u, box):
    t, e, o = u
    if model == "M3":
        f, x, y = factors(u, box)
        rate = f * x * y / (x + y)
    else:
        rate = box["k590"] * thermal(t, box["B"]) * e * oxygen(o)
        if model == "M2":
            rate /= 1 + box["K_E"] * e
    return outward_round(rate, 10**8)


def fit(model, train):
    """Profile a positive scale by least squares on a rational shape grid.

    Integer sufficient statistics give the full and delete-one-bin optima
    together. Rounding of features is confined to the calibration objective.
    """
    bins = list(groups(train).values())
    keys = [None, *range(len(bins))]
    best = {}
    scale = 10**9
    rates = [[round(r[RATE] * scale) for r in group] for group in bins]
    for shape in ((None,) if model == "M1" else SHAPES):
        def pressure(row):
            _, e, o = condition(row)
            s = oxygen(o).midpoint()
            if model == "M1":
                return e * s
            if model == "M2":
                return e * s / (1 + shape * e)
            # The redox grid coordinate is k_red590 / k_ox590.
            return e * s / (shape * e + s)

        terms = [[(row["T_K"], pressure(row)) for row in group] for group in bins]
        for b in ENERGIES:
            cross, squares = [], []
            for features, values in zip(terms, rates, strict=True):
                xs = [round(thermal(t, Interval.point(b)).midpoint() * p * scale)
                      for t, p in features]
                cross.append(sum(x * y for x, y in zip(xs, values, strict=True)))
                squares.append(sum(x * x for x in xs))
            total, norm = sum(cross), sum(squares)
            for i in keys:
                xy = total if i is None else total - cross[i]
                xx = norm if i is None else norm - squares[i]
                merit = Q(xy**2, xx)
                if i not in best or merit > best[i][0]:
                    k = round(Q(xy, xx), 6)
                    params = {"B": Q(b), "k590": k}
                    if model == "M2":
                        params["K_E"] = shape
                    if model == "M3":
                        params = {"B": Q(b), "k_red590": k, "k_ox590": k / shape}
                    best[i] = merit, params
    center = best[None][1]
    box = {key: extent(p[key] for _, p in best.values()) for key in center}
    point = {key: Interval.point(v) for key, v in center.items()}
    residuals = [predict(model, condition(row), point) - row[RATE] for row in train]
    delta = max(max(abs(r.lo), abs(r.hi)) for r in residuals)
    return dict(center=center, box=box, delta=outward_round(Interval.point(delta), 10**6).hi,
                fits=[p for _, p in best.values()])


def enclose(model, u, fit):
    def evaluate(box):
        return predict(model, u, box)

    single = evaluate(fit["box"])
    hull, leaves = subdivide_enclosure(evaluate, fit["box"], max_boxes=BUDGET)
    delta = fit["delta"]
    return dict(single=single, single_width=single.width(), hull=hull, hull_width=hull.width(),
                leaves=len(leaves), envelope=hull + Interval(-delta, delta))


def noise(train):
    stats = replicate_stats(train)
    df = sum(g["n"] - 1 for g in stats)
    variance = sum((g["n"] - 1) * g["variance"] for g in stats) / df
    return variance, 2 * sqrt_upper(variance)


def design(row, fits, variance, eps):
    u = condition(row)
    t, e, o = u
    cost = 1 + abs(t - 590) / 5 + abs(e - Q("0.24")) + abs(o - Q("0.25"))
    bounds = {m: enclose(m, u, f) for m, f in fits.items()}
    envelopes = {m: b["envelope"] for m, b in bounds.items()}
    scores = {c: oed.score_design(envelopes, eps, cost, c) for c in CRITERIA}
    first = scores[CRITERIA[0]]
    means, variances = [], []
    for m, f in fits.items():
        predictions = [predict(m, u, {k: Interval.point(v) for k, v in p.items()}).midpoint()
                       for p in f["fits"]]
        means.append(predictions[0])
        loo = predictions[1:]
        avg = sum(loo) / len(loo)
        variances.append(Q(len(loo) - 1, len(loo)) * sum((y - avg)**2 for y in loo))
    values = {c: s["score"] for c, s in scores.items()}
    values.update(hunter_reiner=oed.hunter_reiner_score(means),
                  box_hill=oed.box_hill_score(means, variances, variance, [1, 1, 1]),
                  buzzi_ferraris_forzatti=oed.buzzi_ferraris_forzatti_score(
                      means, variances, variance))
    return dict(id=int(row["id"]), u=u, o=RATE, cost=cost, epsilon_obs=eps, bounds=bounds,
                envelopes=envelopes, scores=values, means=means, prediction_variances=variances,
                gap_ij={"-".join(pair): gap for pair, gap in first["gap_matrix"].items()},
                guaranteed_pairs=first["guaranteed_pairs"], max_margin=first["max_margin"],
                min_margin=first["min_margin"])


def select(pool):
    selected = {}
    for criterion in CRITERIA:
        result = oed.select_design(pool, criterion)
        selected[criterion] = next(d for d in pool if d["u"] == result["witness"][0])
    for baseline in BASELINES:
        selected[baseline] = max(pool, key=lambda d: d["scores"][baseline])
    return selected


def summary(method, d):
    eliminated = [m for m, v in d["verdicts"].items() if v == "inconsistent_at_coverage"]
    surviving = [m for m in LAWS if m not in eliminated]
    return dict(id=d["id"], u=d["u"], score=d["scores"][method], cumulative_cost=d["cost"],
                gap_ij=d["gap_ij"], guaranteed_pairs=d["guaranteed_pairs"],
                falsified_ref_ids=eliminated, survivors=surviving, eliminated_count=len(eliminated),
                surviving_count=len(surviving), empirical_verdict=d["verdicts"],
                observation_id=d["observation_id"], cert_ids=d["cert_ids"])


def interval_entry(iv, unit):
    return dict(lower=str(iv.lo), upper=str(iv.hi), unit=unit)


def domain(points):
    return {name: interval_entry(extent(values), unit)
            for (name, unit), values in zip(AXES.items(), zip(*points), strict=True)}


def observation(row, eps, digest):
    y = row[RATE]
    return dict(schema="observable_observation@1", observation_id=f"odhe-{int(row['id'])}",
                quantity=RATE, operating_conditions=domain([condition(row)]),
                value_lower=str(y - eps), value_upper=str(y + eps), unit=UNIT,
                uncertainty_type="replicate_spread", bound_interpretation="expanded_uncertainty",
                coverage_factor="2", dataset_doi=DOI, dataset_license="CC-BY-4.0",
                data_sha256=digest, source=f"{LOW} id={int(row['id'])}. Two pooled training "
                "within-bin standard deviations. Transfer assumed, coverage unknown. "
                "Fixed-n 95% Bernstein sensitivity reported separately.")


def mechanism(m):
    return dict(schema="mechanism_ref@1", mechanism_ref_id=m, source_type="standalone_literature",
                graph_sha256=None, spec_sha256=None, module_prefix=None,
                equation_sha256=canonical_json_sha256([THERMAL, LAWS[m]]),
                family="catalytic_reactor", name={"M1": "Power law", "M2": "Ethane saturation",
                "M3": "Mars-van Krevelen redox"}[m], required_theorems=[],
                sibling_repo_ref="docs/m2_falsification_oed_plan.md#3.1",
                screen_status="not_applicable", cert_status="not_run")


def certificate(mech, params, obs, env, delta):
    m = mech["mechanism_ref_id"]
    digests = dict(mechanism_ref_sha256=canonical_json_sha256(mech),
                   parameter_intervals_sha256=canonical_json_sha256(params),
                   observations_sha256=canonical_json_sha256([obs]))
    cert = dict(schema="model_discrepancy_cert@1", cert_id=obs["observation_id"] + "-" + m,
                mechanism_ref_id=m, observation_ids=[obs["observation_id"]], input_digests=digests,
                domain=obs["operating_conditions"], delta_semantics="observable_residual",
                delta_space="linear", delta_bound=str(delta), envelope_L=str(env.lo),
                envelope_H=str(env.hi), initial_bound_d0=None, trajectory_bound_dX=None,
                input_bound_dU=None, lipschitz_Lx=None, lipschitz_Lu=None,
                checker_backend="python_interval", lean_certificate_path=None, proof_status="not_run",
                empirical_verdict=evaluate_empirical_verdict(env, [obs]))
    contracts.validate_bundle(mech, params, [obs], cert)
    return cert


def emit_contracts(pool, selected, held, fits, digest):
    counts = Counter()

    def emit(name, record):
        contracts.validate_contract(record)
        counts[record["schema"]] += 1
        write(OUT / (name + ".json"), record)

    mechs, parameters = {}, {}
    for m, f in fits.items():
        mechs[m] = mechanism(m)
        emit("mechanism_" + m, mechs[m])
        parameters[m] = []
        for key, iv in f["box"].items():
            record = dict(schema="parameter_interval@1", mechanism_ref_id=m, graph_sha256=None,
                          parameter=key, basis="fitted", **interval_entry(iv, PARAM_UNITS[key]),
                          provenance=f"{LOW}, T_K < 600, full and leave-one-nominal-bin-out hull")
            parameters[m].append(record)
            emit(f"parameter_{m}_{key}", record)

    observations = [observation(row, d["epsilon_obs"], digest)
                    for row, d in zip(held, pool, strict=True)]
    for d, obs in zip(pool, observations, strict=True):
        d["observation_id"] = obs["observation_id"]
        d["bracket"] = Interval(obs["value_lower"], obs["value_upper"])
        emit("observation_" + obs["observation_id"], obs)
        d["verdicts"], d["cert_ids"] = {}, {}
        for m, env in d["envelopes"].items():
            cert = certificate(mechs[m], parameters[m], obs, env, fits[m]["delta"])
            emit("certificate_" + cert["cert_id"], cert)
            d["verdicts"][m] = cert["empirical_verdict"]
            d["cert_ids"][m] = cert["cert_id"]
            if d is pool[0] and m == "M1":
                original = cert
    for criterion in CRITERIA:
        d = selected[criterion]
        task = dict(schema="discrimination_task@1", candidate_ref_ids=list(LAWS),
                    condition_domain=domain([p["u"] for p in pool]), criterion=criterion)
        result = dict(task, schema="discrimination_result@1", witness_conditions=domain([d["u"]]),
                      falsified_ref_ids=summary(criterion, d)["falsified_ref_ids"])
        contracts.validate_discrimination_bundle(task, result, list(mechs.values()))
        emit("task_" + criterion, task)
        emit("result_" + criterion, result)

    # Keep the expected ID. Only the digest can detect this substitution.
    swapped = dict(observations[1], observation_id=observations[0]["observation_id"])
    try:
        contracts.validate_bundle(mechs["M1"], parameters["M1"], [swapped], original)
    except ValueError as exc:
        if str(exc) != "certificate input digest mismatch":
            raise
        return counts, dict(rejected=True, reason=str(exc), swapped_ids=ids(held[:2]))
    raise AssertionError("misattributed observation accepted")


HEADER = """module
public import CertFoundations
import all CertFoundations
public import DiscriminationFoundations
import all DiscriminationFoundations
public import Mathlib.Tactic.NormNum
public import Mathlib.Tactic.Linarith

public section
namespace FormalChemLab.M2.ODHE
open FormalChemLab.M1

set_option maxHeartbeats 2000000

"""


def lean_iv(iv):
    return f"⟨{iv.lo}, {iv.hi}, by norm_num⟩"


def bernstein_proof(group):
    n, v, h = group["n"], group["variance"], group["halfwidth"]
    log = ln_interval(Interval.point(2 / group["alpha_eff"]))[0].hi
    root = sqrt_upper(2 * v * log / n)
    return f"""-- Exact repeats {group['ids']}. The supplied rational log ceiling is from M1.
theorem bernstein :
    Real.sqrt ((2 * (({v} : ℚ) : ℝ) * (({log} : ℚ) : ℝ)) / ({n} : ℝ)) +
      (7 * (({RANGE} : ℚ) : ℝ) * (({log} : ℚ) : ℝ)) /
        (3 * (({n} - 1 : ℕ) : ℝ)) ≤ (({h} : ℚ) : ℝ) := by
  apply empirical_bernstein_upper_sound (n := {n}) (vHat := {v}) (R := {RANGE})
    (lnBound := {log}) (sqrtUpper := {root}) (ebUpper := {h}) <;> norm_num

#print axioms bernstein

"""


REDOX = """-- Enclose the normalized thermal factor and two branch fluxes separately.
theorem splitInput {a b parent : RatInterval} {x : ℝ}
    (h : parent.mem x) (hl : a.lo ≤ parent.lo) (hm : b.lo ≤ a.hi)
    (hr : parent.hi ≤ b.hi) : a.mem x ∨ b.mem x := by
  rcases le_total x (a.hi : ℝ) with h1 | h1
  · exact Or.inl ⟨le_trans (by exact_mod_cast hl) h.1, h1⟩
  · exact Or.inr ⟨le_trans (by exact_mod_cast hm) h1, le_trans h.2 (by exact_mod_cast hr)⟩

theorem redoxBound {F X Y J : RatInterval} {f x y : ℝ}
    (hf : F.mem f) (hx : X.mem x) (hy : Y.mem y)
    (pf : 0 ≤ (F.lo : ℝ)) (px : 0 < (X.lo : ℝ)) (py : 0 < (Y.lo : ℝ))
    (hl : (J.lo : ℝ) ≤ (F.lo : ℝ) * X.lo * Y.lo / ((X.hi : ℝ) + Y.hi))
    (hh : (F.hi : ℝ) * X.hi * Y.hi / ((X.lo : ℝ) + Y.lo) ≤ (J.hi : ℝ)) :
    J.mem (f * x * y / (x + y)) := by
  have pf' := pf.trans hf.1
  have px' := px.le.trans hx.1
  have py' := py.le.trans hy.1
  have hlo := mul_le_mul (mul_le_mul hf.1 hx.1 px.le pf') hy.1 py.le (mul_nonneg pf' px')
  have hhi := mul_le_mul (mul_le_mul hf.2 hx.2 px' (pf'.trans hf.2)) hy.2 py'
    (mul_nonneg (pf'.trans hf.2) (px'.trans hx.2))
  have h := pos_div_enclosure (mul_nonneg (mul_nonneg pf px.le) py.le) hlo hhi
    (add_pos px py) (add_le_add hx.1 hy.1) (add_le_add hx.2 hy.2)
  exact ⟨hl.trans h.1, h.2.trans hh⟩

"""


def cover_proof(d, fit3):
    """Replay the actual eight leaves of the first held-out redox evaluation."""
    u = d["u"]
    hull, leaves = subdivide_enclosure(lambda b: predict("M3", u, b), fit3["box"], BUDGET)
    lines = [REDOX, f"-- Run {d['id']}, factors f, x, y from the fitted parameter box."]
    axes = ("f", "x", "y")
    children = [factors(u, leaf["box"]) for leaf in leaves]
    labels = {}
    for i, iv in enumerate(factors(u, fit3["box"])):
        name = axes[i]
        left, right = sorted({child[i] for child in children}, key=lambda v: v.lo)
        for suffix, value in (("", iv), ("L", left), ("R", right)):
            lines.append(f"def {name}{suffix}Box : RatInterval := {lean_iv(value)}")
            if suffix:
                labels[i, value] = suffix
    outputs = {"".join(labels[i, v] for i, v in enumerate(child)): leaf["enclosure"]
               for child, leaf in zip(children, leaves, strict=True)}
    for n in (2, 1, 0):
        for prefix in sorted({key[:n] for key in outputs}):
            outputs[prefix] = outputs[prefix + "L"].hull(outputs[prefix + "R"])
    if outputs[""] != hull or hull != d["bounds"]["M3"]["hull"]:
        raise ValueError("redox cover and audit hull differ")
    for label, iv in outputs.items():
        lines.append(f"def rate{label} : RatInterval := {lean_iv(iv)}")
    lines.append("""
theorem redoxCover {f x y : ℝ} (hf : fBox.mem f) (hx : xBox.mem x) (hy : yBox.mem y) :
    rate.mem (f * x * y / (x + y)) := by""")

    def branch(prefix, indent):
        if len(prefix) == 3:
            defs = ", ".join(a + b + "Box" for a, b in zip(axes, prefix, strict=True))
            lines.append(indent + "apply redoxBound hf' hx' hy' <;> "
                         f"norm_num [{defs}, rate{prefix}]")
            return
        axis = axes[len(prefix)]
        lines.append(indent + f"refine interval_hull_pair_mem (a := rate{prefix}L) "
                     f"(b := rate{prefix}R) ?_ (by decide +kernel) (by decide +kernel) (by decide +kernel) (by decide +kernel)")
        lines.append(indent + f"rcases splitInput (a := {axis}LBox) (b := {axis}RBox) h{axis} "
                     f"(by decide +kernel) (by decide +kernel) (by decide +kernel) with h{axis}' | h{axis}'")
        for direction, side in (("L", "left"), ("R", "right")):
            lines.append(indent + "· " + side)
            branch(prefix + direction, indent + "  ")

    branch("", "  ")
    lines.extend(["", "#print axioms redoxCover", ""])
    return "\n".join(lines) + "\n"


def pool_proof(pool, fits):
    lines = [f"def eps : ℚ := {pool[0]['epsilon_obs']}", ""]
    for d in pool:
        name = f"run{d['id']}"
        obs = name + "Obs"
        lines.append(f"def {obs} : RatInterval := {lean_iv(d['bracket'])}")
        facts = [f"{obs}.hi - {obs}.lo = 2 * eps"]
        for m, env in d["envelopes"].items():
            lines.append(f"def {name}{m} : RatInterval := {lean_iv(env)}")
            disjoint = f"{obs}.disjoint {name}{m}"
            eliminated = d["verdicts"][m] == "inconsistent_at_coverage"
            facts.append(disjoint if eliminated else "¬ " + disjoint)
            if eliminated or (d is pool[0] and m == "M3"):
                hull, delta = d["bounds"][m]["hull"], fits[m]["delta"]
                # Without an elimination, prove only the implication for a future bracket.
                y = obs if eliminated else "Y"
                arg = "" if eliminated else "{Y : RatInterval} "
                premise = "" if eliminated else f" (hd : Y.disjoint {name}{m})"
                proof = "(by unfold RatInterval.disjoint; decide +kernel)" if eliminated else "hd"
                lines.append(f"""
theorem {name}{m}Refutation {arg}{{z r : ℝ}} (hz : {y}.mem z){premise} :
    ¬ (({hull.lo} : ℝ) ≤ r ∧ r ≤ ({hull.hi} : ℝ) ∧ |z - r| ≤ ({delta} : ℝ)) := by
  exact linear_discrepancy_falsification (env := {name}{m}) hz {proof}
    (by norm_num [{name}{m}]) (by norm_num [{name}{m}])

#print axioms {name}{m}Refutation
""")
        if d is pool[0] and d["verdicts"]["M3"] == "consistent":
            delta = fits["M3"]["delta"]
            lines.append(f"""
-- Disjointness is a premise for a future observation, not a finding for this run.
theorem redoxContrapositive {{Y : RatInterval}} {{z f x y : ℝ}}
    (hz : Y.mem z) (hd : Y.disjoint {name}M3)
    (hf : fBox.mem f) (hx : xBox.mem x) (hy : yBox.mem y) :
    ¬ |z - f * x * y / (x + y)| ≤ ({delta} : ℝ) := by
  intro herr
  have hr := redoxCover hf hx hy
  apply {name}M3Refutation hz hd (r := f * x * y / (x + y))
  norm_num [RatInterval.mem, rate] at hr
  exact ⟨hr.1, hr.2, herr⟩

#print axioms redoxContrapositive
""")
        for pair, gap in d["gap_ij"].items():
            a, b = pair.split("-")
            facts.append(f"intervalGap {name}{a} {name}{b} = ({gap} : ℚ)")
            if gap <= 2 * d["epsilon_obs"]:
                facts.append(f"intervalGap {name}{a} {name}{b} ≤ 2 * eps")
            else:
                lines.append(f"""theorem {name}{a}{b}Split :
    {obs}.disjoint {name}{a} ∨ {obs}.disjoint {name}{b} := by
  exact guaranteed_bracket_falsification (eps_obs := eps) (by decide +kernel) (by decide +kernel)
#print axioms {name}{a}{b}Split""")
        lines.extend([f"theorem {name}Audit :", "    " + " ∧\n    ".join(facts) + " := by",
                      "  unfold RatInterval.disjoint intervalGap", "  decide +kernel",
                      f"#print axioms {name}Audit", ""])
    lines.extend(["end FormalChemLab.M2.ODHE", ""])
    return "\n".join(lines)


def check_lean(path):
    env = os.environ.copy()
    env["PATH"] = str(Path.home() / ".elan/bin") + os.pathsep + env["PATH"]
    return subprocess.run(["lake", "env", "lean", os.path.relpath(path, LEAN.parent)],
                          cwd=LEAN.parent, env=env, text=True, capture_output=True)


def negative_lean(directory, name, source, line):
    path = directory / f"{name}.lean"
    path.write_text(source)
    result = check_lean(path)
    errors = [s for s in result.stdout.splitlines()
              if f"{path.name}:{line}:" in s and "error:" in s]
    if result.returncode != 1 or not errors:
        raise RuntimeError(f"Unexpected negative check for {name}: "
                           f"{result.returncode}\n{result.stdout}\n{result.stderr}")
    return dict(rejected=True, exit_code=result.returncode, line=line,
                error=errors[0].split("error:", 1)[1].strip())


def verify(pool, fits, repeats, swap):
    exact = next(g for g in repeats if g["exact"])
    d = pool[0]
    source = (HEADER + bernstein_proof(exact) + cover_proof(d, fits["M3"])
              + pool_proof(pool, fits))
    LEAN.write_text(source)
    checked = check_lean(LEAN)
    if checked.returncode:
        raise RuntimeError(checked.stdout + checked.stderr)
    axioms = [s for s in checked.stdout.splitlines(keepends=True) if "depends on axioms:" in s]
    if len(axioms) != source.count("#print axioms") or any(
            not s.rstrip().endswith("[propext, Classical.choice, Quot.sound]") for s in axioms):
        raise RuntimeError(checked.stdout)
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "m2_case_a_axioms.txt").write_text("".join(axioms))

    bad_pair = next(pair for pair, gap in d["gap_ij"].items() if gap <= 2 * d["epsilon_obs"])
    a, b = bad_pair.split("-")
    if (a, b) in d["guaranteed_pairs"]:
        raise AssertionError("accepted an overlapping witness")
    # Ask the kernel to accept the same invalid strict inequality.
    invalid = (HEADER + f"def a : RatInterval := {lean_iv(d['envelopes'][a])}\n"
               + f"def b : RatInterval := {lean_iv(d['envelopes'][b])}\n"
               + f"example : 2 * ({d['epsilon_obs']} : ℚ) < intervalGap a b := by\n")
    hull = d["bounds"]["M3"]["hull"]
    smaller = Interval(hull.lo, hull.hi - Q(1, 1000))
    tampered = source.replace("def rate : RatInterval := " + lean_iv(hull),
                              "def rate : RatInterval := " + lean_iv(smaller), 1)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        overlap = negative_lean(Path(tmp), "Overlap", invalid +
                                "  norm_num [intervalGap, a, b, max_def]\nend FormalChemLab.M2.ODHE\n",
                                invalid.count("\n"))
        line = source[:source.index("refine interval_hull_pair_mem")].count("\n") + 1
        endpoint = negative_lean(Path(tmp), "Tampered", tampered, line)
    overlap.update(python_rejected=True, pair=bad_pair, id=d["id"],
                   gap=d["gap_ij"][bad_pair], diameter=2 * d["epsilon_obs"])
    endpoint.update(original_upper=hull.hi, altered_upper=smaller.hi)
    return (dict(exit_code=checked.returncode, source=str(LEAN.relative_to(ROOT)),
                 toolchain=(LEAN.parent / "lean-toolchain").read_text().strip(),
                 axioms_printed=len(axioms), bernstein_ids=exact["ids"], redox_cover_id=d["id"],
                 scope="Rational Bernstein arithmetic given log ceiling, eight redox leaves given "
                       "factor bounds, all pool gaps and observation comparisons. "
                       "Refutation requires a disjoint bracket. Fits and transcendental inputs "
                       "computed in Python."),
            dict(overlapping_witness=overlap, swapped_observation=swap, tampered_endpoint=endpoint))


def main():
    tables = {name: read_csv(name) for name in (LOW, ALL)}
    digest = provenance(tables)
    repeats = {name: replicate_stats(rows) for name, rows in tables.items()}
    train = [r for r in tables[LOW] if r["T_K"] < 600]
    held = [r for r in tables[LOW] if r["T_K"] >= 600]
    variance, eps = noise(train)
    fits = {m: fit(m, train) for m in LAWS}
    pool = [design(r, fits, variance, eps) for r in held]
    selected = select(pool)
    counts, swap = emit_contracts(pool, selected, held, fits, digest)
    comparison = {method: summary(method, d) for method, d in selected.items()}
    gaps = {}
    for pair in pool[0]["gap_ij"]:
        maximum = max(d["gap_ij"][pair] for d in pool)
        gaps[pair] = dict(max_gap=maximum, diameter=2 * eps, max_gap_over_diameter=maximum / (2 * eps),
                          max_margin=maximum - 2 * eps,
                          strictly_separated_ids=[d["id"] for d in pool if d["gap_ij"][pair] > 2 * eps])
    widths = {}
    for m in LAWS:
        widths[m] = {k: sum(d["bounds"][m][k] for d in pool) / len(pool)
                     for k in ("single_width", "hull_width")}
    lean, faults = verify(pool, fits, repeats[LOW], swap)
    audit = dict(
        case="2A", evidence="wet_lab", quantity=RATE, unit=UNIT, axes=AXES,
        manifest=str(MANIFEST.relative_to(ROOT)),
        split=dict(rule="All low conversion rows with T_K < 600 train. Hold out T_K >= 600.",
                   train_ids=ids(train), held_out_ids=ids(held),
                   training_bins=[ids(group) for group in groups(train).values()]),
        bernstein=dict(population_range=[0, RANGE], R=RANGE, two_sided_confidence=1-ALPHA,
                       alpha_per_tail=ALPHA / 2, log_argument=4 / ALPHA,
                       log_upper=ln_interval(Interval.point(4 / ALPHA))[0].hi,
                       max_feed_per_mass=max(1000 * r["Fin_C2H6"] / r["mcat_mg"] for r in tables[ALL]),
                       assumptions="Nonnegative consumption capped by inlet ethane per catalyst mass "
                       "under the recorded feed limits. Fixed n, independent identically distributed "
                       "bounded samples required. Nominal groups are sensitivity calculations. "
                       "Independence and identical distributions are unverified.",
                       groups=repeats),
        observation=dict(uncertainty_type="replicate_spread", bound_interpretation="expanded_uncertainty",
                         coverage_factor=2, confidence="unknown", epsilon_obs=eps, diameter=2 * eps,
                         pooled_variance=variance, rule="Pool within-bin training sums of squares "
                         "over sum(n-1). Transfer twice the upper standard deviation to each "
                         "held-out run. Homoscedasticity assumed."),
        calibration=dict(basis="fitted", thermal=THERMAL, equations=LAWS,
                         parameter_units=PARAM_UNITS, B_grid=list(ENERGIES), shape_grid=SHAPES,
                         shape="K_E for M2, k_red590/k_ox590 for M3 with shared activation energy",
                         objective="Profile linear scale by least squares on training runs, "
                         "features and rates rounded to 1e-9, scale to 1e-6. First grid optimum.",
                         parameter_box="Coordinate hull of full and delete-one-training-bin refits, "
                         "in training bin order. Sensitivity range without confidence claim.",
                         delta="Maximum absolute full-fit training residual upper bound rounded up "
                         "to 1e-6. Linear additive transfer assumed.", models=fits),
        oed=dict(mode="Independent single-run offline selections. Ground truth unknown.",
                 cost="Assumed relative units: 1 + abs(T_K-590)/5 + abs(pE-0.24) + abs(pO-0.25).",
                 ties="Set disjointness uses max margin then min cost. Remaining ties use CSV order.",
                 baselines="Full fit predictions, delete-bin jackknife variances, pooled observation "
                 "variance, uniform prior. Only comparator scores use float.",
                 comparison=comparison, pair_summary=gaps),
        subdivision=dict(max_boxes=BUDGET, mean_model_widths_before_delta=widths,
                         rounding="Outward grids: thermal and oxygen 1e-12, rate 1e-8."),
        pool=pool, contracts=counts, lean=lean, fault_injection=faults)
    write(REPORTS / "m2_case_a_audit.json", audit)
    print(f"Case 2A: train={len(train)}, held_out={len(held)}, contracts={sum(counts.values())}")
    print(f"max_gap={max(g['max_gap'] for g in gaps.values())}, 2*eps_obs={2 * eps}")
    for method, result in comparison.items():
        print(method, result["id"], result["eliminated_count"], result["surviving_count"])
    print("Lean", lean["exit_code"], "axioms", lean["axioms_printed"],
          "rejected faults", sum(f["rejected"] for f in faults.values()))


if __name__ == "__main__":
    main()
