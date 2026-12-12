"""Sequential BFF83 model discrimination with bounded simulated observations."""

import json
import random
import subprocess
import tempfile
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product
from math import ceil
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.stats import chi2

from . import contracts_m2 as contracts
from . import oed_engine as oed
from .m1_bridge import Interval, canonical_json_sha256, evaluate_empirical_verdict
from .subdivision import subdivide_enclosure

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/case_2c"
LEAN = ROOT / "lean/GeneratedDiscCertC.lean"
REPORTS = ROOT / "reports"
SOURCE = ("https://github.com/cog-imperial/GPdoemd/blob/"
          "485265a66585a8ebe88d1ba3da957199159dbcbf/GPdoemd/case_studies/analytic/bff1983.py")
TAGS = dict(uncertainty_type="simulated_benchmark", dataset_license="MIT",
            dataset_doi="10.1016/0009-2509(83)85004-0",
            bound_interpretation="hard_bound", coverage_factor=None)
NUM = "(x1*x2^2 - x3/Keq)"
EQUATIONS = {
    "M1": NUM + " / (K1 + K2*x1 + K3*x2 + K4*x3)^2",
    "M2": NUM + " / (K1 + K2*x1 + K3*x2 + K4*x1*x2)",
    "M3": NUM + " / (x2^2*(K1 + K2*x3 + K3*x2) + K4*x2*x3)",
    "M4": NUM + " / (x2*(K1 + K2*x1 + K3*x3/x2 + K4*x3)^2)",
    "M5": NUM + " / (K1 + K2*x2 + K3*x1*x2 + K4*x3)^2",
}
MODELS = tuple(EQUATIONS)
DETERMINISTIC = ("set_disjointness", "max_interval_separation", "cost_weighted_separation")
STATISTICAL = ("hunter_reiner", "box_hill", "buzzi_ferraris_forzatti")
AXES = ("x1", "x2", "x3")
GRID = ((15, 20, 25), (200, 210, 220, 230, 240, 250), (5, 7, 10))
INITIAL = ((23, 218, 6), (21, 234, 9), (20, 206, 7),
           (23, 227, 6), (22, 206, 6), (23, 218, 9))
KEYS = ("K1", "K2", "K3", "K4")
LOW = (1, Q("0.01"), Q("0.0001"), 1)
HIGH = (10000, 10, 1, 1000)
KEQ = Q("0.000017")
TRUE = (1704, Q("4.25"), Q("0.241"), Q("444.6"))
EPS = Q(1, 1000)
VAR = float(EPS**2 * Q(2, 5))
NOISE = {"symmetric": (-1, *([-Q(1, 2)] * 4), *([Q(1, 2)] * 4), 1),
         "skewed": (*([-Q(2, 5)] * 5), 1, 1)}
SEEDS = range(10)
LIMIT = 12
Point = tuple[int, int, int]


def cost(u: Point) -> Q:
    a, b, _ = u
    return 1 + Q(a - 15, 5)**2 + Q(b - 200, 25)**2


def factors(model, u):
    """Numerator, denominator scale, linear coefficients and exponent."""
    a, b, c = u
    s, w, n = {
        "M1": (1, (1, a, b, c), 2),
        "M2": (1, (1, a, b, a*b), 1),
        "M3": (1, (b*b, b*b*c, b**3, b*c), 1),
        "M4": (b, (1, a, Q(c, b), c), 2),
        "M5": (1, (1, b, a*b, c), 2),
    }[model]
    return a*b*b - c/KEQ, s, w, n


def rate(model, u, params):
    num, scale, w, n = factors(model, u)
    linear = sum(v*k for v, k in zip(w, params, strict=True))
    return num / (scale * linear**n)


def truth(u):
    return rate("M5", u, TRUE)


@dataclass(frozen=True)
class Fit:
    center: tuple
    box: dict[str, Interval]
    delta: Q


def calibrate(m):
    # Keq is a known common equilibrium constant. Only the four kinetic
    # parameters are fitted. No sequential observations enter this step.
    data = [factors(m, u) for u in INITIAL]
    w = np.array([d[2] for d in data], float)
    y = np.array([truth(u) for u in INITIAL], float)
    a = np.array([d[0] / d[1] for d in data], float)
    n = data[0][3]
    fit = least_squares(lambda p: 1000 * (a / (w @ p)**n - y),
                        np.array(HIGH) / 10, bounds=(np.array(LOW, float), HIGH),
                        x_scale="jac", ftol=1e-13, xtol=1e-13, gtol=1e-13)
    if not fit.success:
        raise RuntimeError(fit.message)
    p = tuple(Q(round(float(v) * 10**6), 10**6) for v in fit.x)
    box = {key: Interval(max(lo, v - v/1000), min(hi, v + v/1000))
           for key, v, lo, hi in zip(KEYS, p, LOW, HIGH, strict=True)}
    err = max(abs(rate(m, u, p) - truth(u)) for u in INITIAL)
    return Fit(p, box, Q(ceil(err * 10**8), 10**8))


def subdivide(m, u, fit):
    return subdivide_enclosure(lambda box: rate(m, u, (box[k] for k in KEYS)),
                               fit.box, max_boxes=2)


def design(u, fits):
    env = {}
    for m, fit in fits.items():
        hull, _ = subdivide(m, u, fit)
        env[m] = hull + Interval(-fit.delta, fit.delta)
    return dict(u=u, o="rate", envelopes=env, epsilon_obs=EPS, cost=cost(u))


def bounds(lo, hi):
    return dict(lower=str(lo), upper=str(hi), unit="1")


def conditions(u):
    return {k: bounds(v, v) for k, v in zip(AXES, u, strict=True)}


def observation(name, u, error, radius):
    if abs(error) > radius:
        raise ValueError("simulated noise exceeds hard bound")
    y = truth(u) + error
    raw = dict(observation_id=name, operating_conditions=conditions(u),
               value_lower=str(y-radius), value_upper=str(y+radius), **TAGS)
    return dict(schema="observable_observation@1", quantity="rate", unit="1",
                data_sha256=canonical_json_sha256(raw), source=SOURCE, **raw)


def references(fits):
    refs, params = {}, {}
    for m, fit in fits.items():
        refs[m] = dict(schema="mechanism_ref@1", mechanism_ref_id=m,
                       source_type="standalone_literature", graph_sha256=None,
                       spec_sha256=None, equation_sha256=canonical_json_sha256(EQUATIONS[m]),
                       family="catalytic_reactor", name="BFF83 " + m, module_prefix=None,
                       required_theorems=[], sibling_repo_ref=SOURCE,
                       screen_status="not_applicable", cert_status="not_run")
        params[m] = [
            dict(schema="parameter_interval@1", mechanism_ref_id=m, graph_sha256=None,
                 parameter=k, **bounds(iv.lo, iv.hi),
                 basis="assumed" if k == "Keq" else "fitted",
                 provenance="manifest_2c_bff83.json")
            for k, iv in {**fit.box, "Keq": Interval.point(KEQ)}.items()
        ]
    return refs, params


def certificate(ref, params, obs, env, delta):
    m = ref["mechanism_ref_id"]
    cert = dict(
        schema="model_discrepancy_cert@1", cert_id=obs["observation_id"] + "_" + m,
        mechanism_ref_id=m, observation_ids=[obs["observation_id"]],
        input_digests=dict(mechanism_ref_sha256=canonical_json_sha256(ref),
                           parameter_intervals_sha256=canonical_json_sha256(params),
                           observations_sha256=canonical_json_sha256([obs])),
        domain=obs["operating_conditions"], delta_bound=str(delta),
        delta_semantics="observable_residual", delta_space="linear",
        envelope_L=str(env.lo), envelope_H=str(env.hi),
        initial_bound_d0=None, trajectory_bound_dX=None, input_bound_dU=None,
        lipschitz_Lx=None, lipschitz_Lu=None, checker_backend="python_interval",
        lean_certificate_path=None, proof_status="not_run",
        empirical_verdict=evaluate_empirical_verdict(env, [obs]))
    contracts.validate_bundle(ref, params, [obs], cert)
    return cert


def deterministic_step(method, active, pool, fits, refs, params, name, noise):
    choice = oed.select_design(pool.values(), method, active)
    u, _ = choice.pop("witness")
    if not choice["guaranteed_pairs"]:
        raise ValueError("no certified witness among remaining designs")
    obs = observation(name, u, noise, EPS)
    certs = [certificate(refs[m], params[m], obs, pool[u]["envelopes"][m], fits[m].delta)
             for m in active]
    rejected = [c["mechanism_ref_id"] for c in certs
                if c["empirical_verdict"] == "falsified_hard_bound"]
    domain = {k: bounds(min(v), max(v)) for k, v in zip(AXES, GRID, strict=True)}
    task = dict(schema="discrimination_task@1", candidate_ref_ids=active,
                condition_domain=domain, criterion=method)
    result = {**task, "schema": "discrimination_result@1",
              "witness_conditions": conditions(u), "falsified_ref_ids": rejected}
    contracts.validate_discrimination_bundle(task, result, list(refs.values()))
    choice.pop("cost")
    choice["gap_matrix"] = {"-".join(pair): v for pair, v in choice["gap_matrix"].items()}
    choice["verdicts"] = {c["cert_id"]: c["empirical_verdict"] for c in certs}
    choice["bound_interpretation"] = obs["bound_interpretation"]
    return u, rejected, choice, [obs, *certs, task, result]


def prediction(m, u, fit):
    # First-order propagation of independent uniform kinetic intervals.
    _, _, weights, n = factors(m, u)
    w = np.array(weights, float)
    mu = float(rate(m, u, fit.center))
    grad = -n * mu * w / (w @ np.array(fit.center, float))
    widths = np.array([fit.box[k].width() for k in KEYS], float)
    return mu, float(np.sum((grad * widths)**2) / 12)


def statistical_step(method, active, pool, predictions, weights, rss, t, name, noise):
    prior = [weights[m] for m in active]

    def score(u):
        means, variances = zip(*(predictions[u][m] for m in active))
        if method == "hunter_reiner":
            return oed.hunter_reiner_score(means)
        if method == "box_hill":
            return oed.box_hill_score(means, variances, VAR, prior)
        return oed.buzzi_ferraris_forzatti_score(means, variances, VAR)

    u = max(pool, key=score)
    y = float(truth(u) + noise)
    detail = {"score": score(u)}
    if method == "box_hill":
        means, variances = zip(*(predictions[u][m] for m in active))
        post = oed.bayesian_weight_update(means, variances, VAR, prior, y)
        weights.update(zip(active, map(float, post), strict=True))
        detail["posterior"] = {m: weights[m] for m in active}
        rejected = [m for m in active if weights[m] < 0.01]
    else:
        threshold = float(chi2.ppf(0.95, t))
        for m in active:
            mu, var = predictions[u][m]
            rss[m] += (y - mu)**2 / (VAR + var)
        detail.update(chi2_threshold=threshold, chi2={m: rss[m] for m in active})
        rejected = [m for m in active if rss[m] > threshold]
    return u, rejected, detail, [observation(name, u, noise, EPS)]


def simulate(method, regime, seed, grid, predictions, fits, refs, params):
    pool = grid.copy()
    active = list(MODELS)
    weights = dict.fromkeys(active, 1 / len(active))
    rss = dict.fromkeys(active, 0.0)
    rng = random.Random(seed)
    steps, records = [], []
    for t in range(1, LIMIT + 1):
        if len(active) < 2:
            break
        name = f"{regime}_{seed}_{method}_{t}"
        noise = EPS * rng.choice(NOISE[regime])
        if method in DETERMINISTIC:
            u, rejected, detail, bundle = deterministic_step(
                method, active, pool, fits, refs, params, name, noise)
        else:
            u, rejected, detail, bundle = statistical_step(
                method, active, pool, predictions, weights, rss, t, name, noise)
        pool.pop(u)
        records.extend(bundle)
        steps.append(dict(observation_id=name, u=u, cost=cost(u), rejected=rejected,
                          active_before=active, **detail))
        active = [m for m in active if m not in rejected]
    false = int("M5" not in active)
    if method in DETERMINISTIC and false:
        raise ValueError("true mechanism rejected under valid bounds")
    complete = not set(active).intersection(MODELS[:-1])
    return dict(method=method, regime=regime, seed=seed, rounds=len(steps),
                rounds_to_eliminate_four=len(steps) if complete else None,
                cumulative_cost=sum(s["cost"] for s in steps),
                false_falsification_count=false, survivors=active, steps=steps), records


def prepare():
    fits = {m: calibrate(m) for m in MODELS}
    if not all(fits["M5"].box[k].contains(v) for k, v in zip(KEYS, TRUE, strict=True)):
        raise ValueError("M5 box excludes generating parameters")
    grid = {u: design(u, fits) for u in product(*GRID)}
    predictions = {u: {m: prediction(m, u, f) for m, f in fits.items()} for u in grid}
    refs, params = references(fits)
    return grid, predictions, fits, refs, params


def lean_iv(name, iv):
    return f"def {name} : RatInterval := ⟨{iv.lo}, {iv.hi}, by norm_num⟩\n"


def lean_enclosure(m, u, fit, label):
    """Specialize the actual binary partition and prove both children over reals."""
    raw, leaves = subdivide(m, u, fit)
    left, right = leaves
    axis, = [k for k in KEYS if left["box"][k] != right["box"][k]]
    split = left["box"][axis].hi
    _, scale, w, n = factors(m, u)
    a, b, c = u
    linear = " + ".join(f"({v}) * {k}" for v, k in zip(w, KEYS, strict=True))
    num = f"({a} * {b} ^ 2 - {c} / (17 / 1000000))"
    formula = f"{num} / ({scale} * ({linear}) ^ {n})"
    hypotheses = "\n".join(
        f"    (h{k} : ({iv.lo} : ℝ) ≤ {k} ∧ {k} ≤ {iv.hi})"
        for k, iv in fit.box.items())
    inputs = " ".join(KEYS)
    call = f"{label}Rate {inputs}"
    env = raw + Interval(-fit.delta, fit.delta)
    code = (lean_iv(label + "Raw", raw) + lean_iv(label + "Env", env)
            + lean_iv(label + "Left", left["enclosure"])
            + lean_iv(label + "Right", right["enclosure"]))
    code += f"""
noncomputable def {label}Rate ({inputs} : ℝ) : ℝ := {formula}

theorem {label}Enclosure ({inputs} : ℝ)
{hypotheses} :
    {label}Raw.mem ({call}) := by
  refine interval_hull_pair_mem (a := {label}Left) (b := {label}Right) ?_
    (by norm_num [{label}Raw, {label}Left]) (by norm_num [{label}Raw, {label}Left])
    (by norm_num [{label}Raw, {label}Right]) (by norm_num [{label}Raw, {label}Right])
  rcases le_total {axis} ({split} : ℝ) with hs | hs
"""
    for leaf, side in zip(leaves, ("Left", "Right"), strict=True):
        iv = sum(v * leaf["box"][k] for v, k in zip(w, KEYS, strict=True))
        code += f"""  · {'left' if side == 'Left' else 'right'}
    have hlo : ({iv.lo} : ℝ) ≤ {linear} := by linarith
    have hhi : {linear} ≤ ({iv.hi} : ℝ) := by linarith
    have hp : (0 : ℝ) ≤ {iv.lo} := by norm_num
    have dl := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ hp hlo {n})
      (show (0 : ℝ) ≤ {scale} by norm_num)
    have dh := mul_le_mul_of_nonneg_left (pow_le_pow_left₀ (hp.trans hlo) hhi {n})
      (show (0 : ℝ) ≤ {scale} by norm_num)
    have h := pos_div_enclosure (num := ({num} : ℝ)) (num_lo := {num}) (num_hi := {num})
      (by norm_num) le_rfl le_rfl (by norm_num) dl dh
    norm_num [RatInterval.mem, {label}{side}, {label}Rate] at h ⊢
    exact h
"""
    return code, hypotheses, call


def lean_refutation(label, y, m5, fit, hypotheses, call):
    args = " ".join(KEYS)
    delta = fit.delta
    return f"""
theorem {label}Gap : 2 * eps < intervalGap {label}Env {m5}Env := by
  norm_num [intervalGap, {label}Env, {m5}Env, eps, max_def]

theorem {label}Separation :
    ∀ y : ℝ, (∀ z : ℝ, |z - y| ≤ (eps : ℝ) → ¬ {label}Env.mem z) ∨
      (∀ z : ℝ, |z - y| ≤ (eps : ℝ) → ¬ {m5}Env.mem z) :=
  guaranteed_single_experiment_falsification (by norm_num [eps]) {label}Gap

theorem {label}Disjoint : {y}.disjoint {label}Env :=
  (guaranteed_bracket_falsification (Y_obs := {y}) (by norm_num [{y}, eps])
    {label}Gap).resolve_right {m5}Consistent

theorem {label}FalsifiedHardBound ({args} z : ℝ)
{hypotheses}
    (hz : {y}.mem z) : ¬ |z - {call}| ≤ ({delta} : ℝ) := by
  have h := {label}Enclosure {args} hK1 hK2 hK3 hK4
  intro hd
  exact linear_discrepancy_falsification (y_m := {call})
    (L_m := ({label}Raw.lo : ℝ)) (H_m := ({label}Raw.hi : ℝ)) (δ := {delta})
    hz {label}Disjoint (by norm_num [{label}Env, {label}Raw])
    (by norm_num [{label}Env, {label}Raw]) ⟨h.1, h.2, hd⟩
"""


def lean_source(run, records, fits, overlap):
    code = """module
public import CertFoundations
import all CertFoundations
public import DiscriminationFoundations
import all DiscriminationFoundations
public import Mathlib.Tactic.NormNum
public import Mathlib.Tactic.Linarith

public section
namespace FormalChemLab.M2.BFF83
open FormalChemLab.M1

-- Simulated benchmark, symmetric noise, seed 0, max_interval_separation.
-- Keq is fixed at 17 / 1000000 in every specialized rate law.
"""
    code += f"def eps : ℚ := {EPS}\n"
    names = []
    for i, step in enumerate(run["steps"], 1):
        obs = next(o for o in records if o.get("observation_id") == step["observation_id"])
        u = step["u"]
        y = f"obs{i}"
        m5 = f"round{i}M5"
        code += f"\n-- Round {i} at {u}.\n"
        code += lean_iv(y, Interval(obs["value_lower"], obs["value_upper"]))
        fragment, _, _ = lean_enclosure("M5", u, fits["M5"], m5)
        code += fragment
        args = " ".join(f"({v})" for v in TRUE)
        code += f"""
theorem {m5}Truth :
    {y}.mem ({m5}Rate {args}) ∧ {m5}Env.mem ({m5}Rate {args}) := by
  norm_num [RatInterval.mem, {m5}Rate, {y}, {m5}Env]

theorem {m5}Consistent : ¬ {y}.disjoint {m5}Env := by
  exact fun hd => RatInterval.not_mem_of_disjoint hd {m5}Truth.1 {m5}Truth.2

"""
        names.extend([m5 + "Enclosure", m5 + "Consistent"])
        for m in step["rejected"]:
            label = f"round{i}{m}"
            fragment, hypotheses, call = lean_enclosure(m, u, fits[m], label)
            code += fragment + lean_refutation(label, y, m5, fits[m], hypotheses, call)
            names.extend([label + "Separation", label + "FalsifiedHardBound"])
    a, b = overlap
    code += lean_iv("overlapA", a) + lean_iv("overlapB", b)
    code += """
theorem rejectOverlap : ¬ 2 * eps < intervalGap overlapA overlapB := by
  norm_num [intervalGap, overlapA, overlapB, eps, max_def]

"""
    names.append("rejectOverlap")
    code += "".join(f"#print axioms {name}\n" for name in names)
    return code + "\nend FormalChemLab.M2.BFF83\n"


def check_lean(source):
    LEAN.write_text(source, encoding="utf-8")
    cmd = ["lake", "env", "lean"]
    result = subprocess.run([*cmd, LEAN.name], cwd=LEAN.parent, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    lines = result.stdout.splitlines()
    if len(lines) != source.count("#print axioms") or not all(
            line.endswith("depends on axioms: [propext, Classical.choice, Quot.sound]")
            for line in lines):
        raise ValueError(result.stdout)
    (REPORTS / "m2_case_c_axioms.txt").write_text(result.stdout, encoding="utf-8")

    # Move the lower endpoint below M5, preserving interval well-formedness.
    prefix = "def round1M1Env : RatInterval := ⟨"
    before, tail = source.split(prefix)
    old, rest = tail.split(",", 1)
    corrupted = before + prefix + "0," + rest
    gap_line = source[:source.index("theorem round1M1Gap")].count("\n") + 1
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        copy = Path(tmp) / LEAN.name
        copy.write_text(corrupted, encoding="utf-8")
        bad = subprocess.run([*cmd, str(copy)], cwd=LEAN.parent, text=True, capture_output=True)
    diagnostic = next((line for line in bad.stdout.splitlines()
                       if f"{LEAN.name}:{gap_line}:" in line and "error" in line), "")
    if bad.returncode != 1 or not diagnostic:
        raise RuntimeError(bad.stdout + bad.stderr)
    return (dict(command=" ".join([*cmd, LEAN.name]), exit_code=result.returncode,
                 axiom_declarations=len(lines), source="lean/" + LEAN.name),
            dict(rejected=True, endpoint="round1M1Env.lo", original=old, replacement="0",
                 exit_code=bad.returncode, diagnostic=LEAN.name + diagnostic.split(LEAN.name)[-1]))


def verify_reference(run, records, args):
    grid, _, fits, refs, params = args
    u = (15, 200, 10)
    row = grid[u]
    pair = ("M1", "M5")
    score = oed.score_design(row["envelopes"], EPS, row["cost"], run["method"], pair)
    if score["guaranteed_pairs"]:
        raise ValueError("accepted overlapping witness")
    overlap = tuple(row["envelopes"][m] for m in pair)

    obs = [r for r in records if r["schema"] == "observable_observation@1"]
    certs = [r for r in records if r["schema"] == "model_discrepancy_cert@1"]
    first = certs[0]
    m = first["mechanism_ref_id"]
    try:
        contracts.validate_bundle(refs[m], params[m], [obs[1]], first)
    except ValueError as exc:
        reason = str(exc)
        if "observation IDs" not in reason:
            raise
    else:
        raise ValueError("accepted swapped observation")

    lean, tamper = check_lean(lean_source(run, records, fits, overlap))
    verified = []
    for cert in certs:
        m = cert["mechanism_ref_id"]
        if m == "M5" or cert["empirical_verdict"] == "falsified_hard_bound":
            cert.update(checker_backend="lean4_rat", proof_status="verified",
                        lean_certificate_path=lean["source"])
            observed = [o for o in obs if o["observation_id"] in cert["observation_ids"]]
            contracts.validate_bundle(refs[m], params[m], observed, cert)
            verified.append(cert["cert_id"])
    lean.update(verified_cert_ids=verified, method=run["method"],
                regime=run["regime"], seed=run["seed"])
    faults = {
        "overlapping_witness": dict(rejected=True, u=u, pair=pair, gap=score["gap_matrix"][pair],
                                    diameter=2*EPS, lean_theorem="rejectOverlap"),
        "swapped_observation": dict(rejected=True, reason=reason, cert_id=first["cert_id"],
                                    supplied_id=obs[1]["observation_id"]),
        "tampered_certificate": tamper,
    }
    return lean, faults


def manifest(fits):
    return dict(
        **TAGS, source=SOURCE, equations=EQUATIONS, ground_truth="M5",
        source_license="https://github.com/cog-imperial/GPdoemd/blob/"
                       "485265a66585a8ebe88d1ba3da957199159dbcbf/LICENSE",
        reference="Buzzi-Ferraris and Forzatti, Chemical Engineering Science 38(2), 225-232 (1983)",
        true_parameters=dict(zip(KEYS, TRUE), Keq=KEQ),
        grid=dict(zip(AXES, GRID)), units="Normalized benchmark coordinates and rate.",
        initial_design=INITIAL, initial_cost=sum(map(cost, INITIAL)),
        calibration={
            "observations": "Six noiseless simulated M5 references shared by every run.",
            "design_selection": "Interior points selected in a pilot to give distinct rival maxima.",
            "method": "Bounded NLS for K1-K4 with known common Keq. Centers rounded to 1e-6.",
            "limits": dict(zip(KEYS, zip(LOW, HIGH))),
            "radius": "center/1000 clipped to GPdoemd limits. Keq has zero radius.",
            "delta": "Maximum absolute center residual on calibration points rounded up to 1e-8.",
            "scope": "Locked box and discrepancy assumptions apply to sequential rounds only.",
            "subboxes_per_prediction": 2,
            "models": {
                m: dict(center=fit.center, delta_bound=fit.delta,
                        intervals={k: [iv.lo, iv.hi] for k, iv in fit.box.items()})
                for m, fit in fits.items()
            },
        },
        cost="1 + ((x1-15)/5)^2 + ((x2-200)/25)^2",
        cost_units="Assumed relative time for setup and increasing feed compression loads.",
        noise=dict(epsilon_obs=EPS, variance="1/2500000", seeds=list(SEEDS),
                   equiprobable_multipliers_of_epsilon=NOISE,
                   sampling="Random(seed).choice per round, paired across methods within regime.",
                   adaptation="Bounded zero-mean errors replace Gaussian noise at matched variance."),
        stopping="Stop at fewer than two survivors or 12 distinct sequential designs.",
        statistical_assumptions={
            "predictions": "Frozen NLS means. Linearized variances use independent uniform box widths.",
            "likelihood": "Independent Gaussian predictive errors, measurement plus prediction variance.",
            "box_hill": "Equal prior. Update by predictive density and discard posterior below 0.01.",
            "hunter_reiner_and_bff": "Cumulative squared standardized residual above chi2(0.95, t).",
            "scope": "Pointwise adequacy thresholds without sequential error control.",
        },
    )


def summarize(runs):
    rows = []
    for regime, method in product(NOISE, DETERMINISTIC + STATISTICAL):
        group = [r for r in runs if r["regime"] == regime and r["method"] == method]
        completed = [r for r in group if r["rounds_to_eliminate_four"] is not None]
        rows.append(dict(
            regime=regime, method=method, runs=len(group), eliminated_four=len(completed),
            mean_rounds_to_eliminate_four=(sum(r["rounds"] for r in completed) / len(completed)
                                           if completed else None),
            mean_cumulative_cost=float(sum(r["cumulative_cost"] for r in group) / len(group)),
            false_falsification_count=sum(r["false_falsification_count"] for r in group),
        ))
    return rows


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, default=str, allow_nan=False) + "\n",
                    encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    args = prepare()
    _, _, fits, refs, params = args
    config = manifest(fits)
    common = [*refs.values(), *(p for group in params.values() for p in group)]
    common.extend(observation(f"initial_{i}", u, 0, 0) for i, u in enumerate(INITIAL, 1))
    bundles = {"calibration.json": common}
    runs = []
    for regime, seed, method in product(NOISE, SEEDS, DETERMINISTIC + STATISTICAL):
        run, records = simulate(method, regime, seed, *args)
        filename = f"{regime}_{seed}_{method}.json"
        if (regime, seed, method) == ("symmetric", 0, "max_interval_separation"):
            lean, faults = verify_reference(run, records, args)
        bundles[filename] = records
        runs.append(dict(run, contracts=filename))
    counts = Counter()
    for filename, records in bundles.items():
        for record in records:
            contracts.validate_contract(record)
            counts[record["schema"]] += 1
        write_json(OUT / filename, records)

    summary = summarize(runs)
    audit = dict(**TAGS, equations=EQUATIONS, manifest="data/manifest_2c_bff83.json",
                 cost_scope="Sequential rounds only. Calibration is common to all methods.",
                 contracts_validated=counts, lean=lean, fault_injection=faults,
                 summary=summary, runs=runs)
    write_json(ROOT / "data/manifest_2c_bff83.json", config)
    write_json(REPORTS / "m2_case_c_audit.json", audit)
    for row in summary:
        print(*row.values())
    print("Validated", dict(counts))
    print("Lean", lean["exit_code"], "tampered", faults["tampered_certificate"]["exit_code"])


if __name__ == "__main__":
    main()
