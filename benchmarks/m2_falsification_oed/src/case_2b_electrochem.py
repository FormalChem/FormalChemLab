"""Case 2B. Offline design, rational data reduction and Lean interval certificates."""

import csv
import json
import re
import tempfile
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from pathlib import Path

from formalchemlab.adapters import load_polarization_csv
from formalchemlab.core import parse_rat
from formalchemlab.contracts import sha256_anchor
from formalchemlab.core.intervals import Interval, outward_round
from formalchemlab.core.transcendentals import exp_interval, ln_interval
from formalchemlab.core.rat_sqrt import empirical_bernstein_halfwidth, sqrt_interval
from formalchemlab.core.subdivision import subdivide_enclosure
from formalchemlab.engines import falsification as oed
from formalchemlab.engines.uncertainty import evaluate_empirical_verdict, propagate_envelope

from .kernel import lake, verify_certificate

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/case_2b"
REPORTS = ROOT / "reports"
LEAN = OUT / "GeneratedDiscCertB.lean"
PEM = ROOT.parent / "m1_uncertainty/data/raw/target_b"
OER = ROOT / "data/raw/case_2b"
CHEN = "10.5281/zenodo.23086317"
BERGER = "10.5281/zenodo.8031660"
FORMAL = "FormalChem/FormalChem@93e34e5a926e40d3750dcba853da72cecb1233c1"
P = Interval.point
EPS, DELTA = Q("0.001"), Q("0.005")
CRITERIA = ("set_disjointness", "max_interval_separation", "cost_weighted_separation")
VT, VH, EC = "temkinVTIntermediate", "temkinVHIntermediate", "ecIrrev2"
BASE = "E_rev + b*ln(j/j0) + j*R_ohm"
EQUATIONS = {
    "M1": BASE,
    "M2": BASE + " - c_mt*ln(1-j/j_lim)",
    "M3": BASE.replace("b*", "b1*") + " + (b2-b1)*ln(1+j/j_tr)",
    VT: "theta=gamma=1/2: alpha=1, rho=1",
    VH: "theta=gamma=beta=1/2: alpha=1, rho=3/2",
    EC: "alpha=(k1m+kc*beta)/(c*k1p+k1m+kc), rho=1-c*k1p/(c*k1p+k1m+kc)",
}
OER_RANGES = {
    "alpha_app": {VT: P(1), VH: P(1), EC: Interval(0, 1)},
    "reactionOrder": {VT: P(1), VH: P("3/2"), EC: Interval(0, 1)},
}


def encode(value):
    if isinstance(value, Interval):
        return [str(value.lo), str(value.hi)]
    if isinstance(value, Q):
        return str(value)
    raise TypeError(type(value))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, default=encode, indent=2, allow_nan=False) + "\n")


def bounds(iv, unit):
    return dict(lower=str(iv.lo), upper=str(iv.hi), unit=unit)


def provenance():
    prior = json.loads((PEM.parents[1] / "manifest_b.json").read_text())
    files = {}
    for path in (PEM / "polarization.csv", PEM / "hfr.csv", OER / "Material.csv",
                 OER / "Figure_4.csv", OER / "Figure_5.csv"):
        blob = path.read_bytes()
        doi = CHEN if path.parent == PEM else BERGER
        entry = dict(path=path.relative_to(ROOT.parents[1]).as_posix(),
                     sha256=sha256_anchor(blob), bytes=len(blob),
                     doi=doi, url="https://doi.org/" + doi, license="CC-BY-4.0")
        if doi == CHEN:
            original = prior["tables"][path.stem]
            if entry["sha256"] != original["sha256"]:
                raise ValueError("Input differs from the Module 1 manifest")
            entry.update(member=original["member"], sheet=original["sheets"][-1])
        files[path.stem] = entry
    manifest = dict(files=files, **{
        "2B-1": dict(attribution="Chen (2026)", source=prior["sources"][0],
                     temperature_C=60, polarization_points=19, hfr_points=5,
                     transformation="Currentset_A / 25 cm^2, Voltage_V / 10 cells, ASR in ohm m^2 times 10000",
                     delta_V=DELTA, assumed_observation_radius_V=EPS),
        "2B-2": dict(attribution="Berger et al. (2023)", article_doi="10.1002/celc.202300235",
                     raw_header_Figure_4="1 M KOH (pH 16.67)", measured_pH_Figure_5_at_1M="13.68",
                     treatment="Figure 5 records pH 13.68 at 1 M. Preserve the Figure 4 anomaly. "
                               "A constant reference offset leaves its slopes unchanged.",
                     duplicate_current="Figure 4 NiFeB M2, 0.500 and 0.525 V, 300 identical samples.",
                     material="Material.csv describes NiFeC, NiFeP and NiFeB preparation.",
                     figure_4_replicates={"NiFeC": 2, "NiFeP": 1, "NiFeB": 2},
                     figure_5_replicates={"NiFeC": 2, "NiFeP": 1, "NiFeB": 1})
    })
    expected = json.loads((ROOT / "data/manifest_2b_electrochem.json").read_text())
    # Only the repository layout changed since the historical manifest.
    for entry in expected["files"].values():
        entry["path"] = str(Path(ROOT.parent.name, *Path(entry["path"]).parts[1:]))
    if json.loads(json.dumps(manifest, default=encode)) != expected:
        raise ValueError("Electrochemistry provenance differs from the tracked manifest")
    return manifest


@cache
def log(iv):
    return outward_round(ln_interval(iv)[0], 10**15)


def centered(values):
    mean = sum(values) / len(values)
    return [v - mean for v in values]


def dot(x, y):
    return sum(a * b for a, b in zip(x, y, strict=True))


def regression(x, y, z=None):
    """OLS with intercept, using centered normal equations for one or two predictors."""
    u, v = centered(x), centered(y)
    a, d = dot(u, u), dot(u, v)
    if z is None:
        slope, extra = d / a, P(0)
        z = [P(0)] * len(x)
    else:
        w = centered(z)
        b, c, e = dot(u, w), dot(w, w), dot(w, v)
        det = a*c - b*b
        slope, extra = (c*d - b*e) / det, (a*e - b*d) / det
    return (sum(y) - slope*sum(x) - extra*sum(z)) / len(x), slope, extra


def load_pem():
    records = load_polarization_csv(
        PEM / "polarization.csv", voltage_column="Voltage_V", stack_cell_count=10,
        conditions={"Tset_C": "C", "Currentset_A": "A"}, uncertainty_mode="assumed",
        assumed_half_width=10 * EPS, bound_interpretation="standard_uncertainty",
        coverage_factor=1, system_id="PEMWE", provenance_tier="wet_lab",
        evidence_strength="single_trace", dataset_doi=CHEN, dataset_license="CC-BY-4.0")
    samples = []
    for record in records:
        conditions = record["operating_conditions"]
        if parse_rat(conditions["Tset_C"]["lower"]) == 60:
            current = parse_rat(conditions["Currentset_A"]["lower"]) / 25
            voltage = (parse_rat(record["value_lower"]) + parse_rat(record["value_upper"])) / 2
            samples.append((current, voltage))
    with (PEM / "hfr.csv").open() as stream:
        asr = [Q(r["ASRelec_cell_Ohm_m2"]) * 10000 for r in csv.DictReader(stream)
               if r["Tset_C"] == "60"]
    resistance = outward_round(Interval(min(asr), max(asr)), 10000) + Interval("-0.0005", "0.0005")
    return samples, asr, resistance


def calibration(samples, resistance):
    # Same low-current setpoints and reference potential as Module 1.
    train = [(j, y - j*resistance.midpoint()) for j, y in samples if j <= Q("0.5")]
    x = [log(P(j)) for j, _ in train]
    boxes = {}
    for name in ("M1", "M2", "M3"):
        y = [P(v) for _, v in train]
        z = None
        box = dict(E_rev=Interval("1.195", "1.205"), R_ohm=resistance)
        if name == "M2":
            box.update(c_mt=Interval("0.01", "0.03"), j_lim=Interval(4, 6))
            y = [v + box["c_mt"].midpoint()*log(P(1-j/box["j_lim"].midpoint()))
                 for j, v in train]
        if name == "M3":
            box["j_tr"] = P("0.3")
            z = [log(1 + j/box["j_tr"]) for j, _ in train]
        intercept, b, extra = regression(x, y, z)
        log_j0 = outward_round((box["E_rev"].midpoint()-intercept)/b, 10**10)
        box["j0"] = outward_round(exp_interval(log_j0)[0], 10**15)
        if name == "M3":
            box.update(b1=outward_round(b, 10**6), b2=outward_round(b+extra, 10**6))
        else:
            box["b"] = outward_round(b, 10**6)
        boxes[name] = box
    return boxes


def voltage(j, box):
    slope = box["b1"] if "b1" in box else box["b"]
    v = box["E_rev"] + slope*log(j/box["j0"]) + j*box["R_ohm"]
    if "c_mt" in box:
        v -= box["c_mt"]*log(1 - j/box["j_lim"])
    if "b1" in box:
        v += (box["b2"] - slope)*log(1 + j/box["j_tr"])
    return v


def bv_check(box, j):
    # Symmetric BV, eta=b*asinh(j/(2*j0)). Difference decreases with j.
    x = 1 + 4*(box["j0"]/j)**2
    root = Interval(sqrt_interval(x.lo).lo, sqrt_interval(x.hi).hi)
    diff = 1000*box["b"]*log((1 + root)/2)
    if diff.hi >= Q("1e-6"):
        raise ValueError("BV exclusion threshold exceeded")
    return dict(j_A_cm2=j, symmetric_BV_minus_forward_Tafel_mV=outward_round(diff, 10**14),
                formula="1000*b*ln((1+sqrt(1+4*(j0/j)^2))/2), M1 fit, decreasing in j",
                exclusion="Upper bound below 1e-6 mV throughout the grid, assumed radius 1 mV.")


def pem_conditions(j):
    return dict(j=bounds(j, "A/cm^2"), temperature=bounds(P(60), "degC"))


def design_row(j, y, boxes):
    bare, means, variances, leaves = {}, [], [], {}
    for name, box in boxes.items():
        hull, cover = subdivide_enclosure(lambda p: voltage(j, p), box, max_boxes=4)
        bare[name] = outward_round(hull, 10**8)
        leaves[name] = len(cover)
        means.append(voltage(j, {k: P(v.midpoint()) for k, v in box.items()}).midpoint())
        variances.append(bare[name].width()**2/12)
    env = {k: propagate_envelope(v, DELTA) for k, v in bare.items()}
    cost = 1 + j*j
    scores = {k: oed.score_design(env, EPS, cost, k)["score"] for k in CRITERIA}
    scores.update(hunter_reiner=oed.hunter_reiner_score(means),
                  box_hill=oed.box_hill_score(means, variances, EPS**2, [1, 1, 1]),
                  bff83=oed.buzzi_ferraris_forzatti_score(means, variances, EPS**2))
    design = oed.score_design(env, EPS, cost, CRITERIA[0])
    # Widen the limiting-current prior toward the pole without recalibration.
    broad = propagate_envelope(voltage(j, {**boxes["M2"], "j_lim": Interval("2.01", 6)}), DELTA)
    bracket = Interval(y-EPS, y+EPS)
    return dict(u=j, o="mean_cell_voltage", epsilon_obs=EPS, cost=cost,
                observed_V=bracket, bare_V=bare, envelopes=env, subboxes=leaves,
                nominal_V=[outward_round(P(m), 10**9) for m in means], scores=scores,
                gaps_V={"-".join(k): v for k, v in design["gap_matrix"].items()},
                guaranteed_pairs=design["guaranteed_pairs"], max_margin_V=design["max_margin"],
                min_margin_V=design["min_margin"], calibration=j <= Q("0.5"),
                wider_j_lim_M2_disjoint=broad.is_disjoint(bracket))


def read_figure(number):
    with (OER / f"Figure_{number}.csv").open(encoding="cp1252", newline="") as stream:
        return list(csv.reader(stream, delimiter=";"))


def groups(rows):
    for col, label in enumerate(rows[0][4:], 4):
        if label:
            rep, material, _ = label.split()
            yield col, material, rep


def tafel_fit(window):
    thermal_V = Q("8.314462618")*Q("298.15")/Q("96485.33212")
    x = [log(P(s["steady_A"]))/log(P(10)) for s in window]
    _, b, _ = regression(x, [P(s["corrected_V"]) for s in window])
    return dict(slope_mV_dec=outward_round(1000*b, 10**9),
                alpha_app=outward_round(thermal_V*log(P(10))/b, 10**9))


def tafel():
    rows = read_figure(4)
    if rows[1][1] != "1 M KOH (pH 16.67)":
        raise ValueError("Review the Figure 4 header anomaly")
    results = {}
    for start, material, rep in groups(rows):
        steps = []
        for col in range(start, start+18, 2):
            potential = Q(rows[1][col].split()[2])
            trace = [(Q(row[col]), Q(row[col+1])) for row in rows[3:] if row[col]]
            current = sum(i for i, _ in trace[-25:])/25
            rs, = {r for _, r in trace}
            steps.append(dict(applied_V=potential, steady_A=current, Rs_ohm=rs,
                              corrected_V=potential-current*rs, samples=len(trace)))
        values = dict(steps=steps, all_nine=tafel_fit(steps), low_five=tafel_fit(steps[:5]),
                      high_four=tafel_fit(steps[5:]))
        if material == "NiFeB" and rep == "M2":
            values["identical_first_two_currents"] = sum(
                1 for row in rows[3:] if row[start] and row[start] == row[start+2])
            values["low_omit_0.500"] = tafel_fit(steps[1:5])
            values["low_omit_0.525"] = tafel_fit(steps[:1] + steps[2:5])
        results.setdefault(material, {})[rep] = values
    return results


def interpolate(trace, potential):
    for (v0, i0), (v1, i1) in zip(trace, trace[1:]):
        if v0 <= potential <= v1:
            return i0 + (potential-v0)*(i1-i0)/(v1-v0)
    raise ValueError("Potential outside the sweep")


def orders():
    rows = read_figure(5)
    ph = {Q(row[1]): Q(row[2]) for row in rows[2:7]}
    results = {}
    for start, material, rep in groups(rows):
        traces = {Q(rows[1][col].split()[0]): [(Q(r[col]), Q(r[col+1])) for r in rows[4:]]
                  for col in range(start, start+10, 2)}
        x = [P(ph[c]) for c in traces]
        values = {}
        for v in ("0.575", "0.650", "0.750"):
            currents = [interpolate(trace, Q(v)) for trace in traces.values()]
            _, rho, _ = regression(x, [log(P(i))/log(P(10)) for i in currents])
            values[v] = dict(currents_A=currents, reactionOrder=outward_round(rho, 10**9))
        results.setdefault(material, {})[rep] = values
    return [dict(KOH_M=c, pH=ph[c]) for c in sorted(ph)], results


def spread(samples, support):
    if len(samples) == 1:
        return dict(n=1, numerical_only=samples[0], replicate_spread=None,
                    empirical_bernstein=None, reason="No second trace in this figure.")
    left, right = sorted(samples, key=lambda iv: iv.lo)
    hull = left.hull(right)
    if not support.contains(hull):
        raise ValueError("Assumed population support excludes an observed value")
    # The farthest endpoints maximize the unbiased variance at n=2.
    eb = empirical_bernstein_halfwidth([hull.lo, hull.hi], support.width(), Q("0.05"))
    mean = (left + right)/2
    radius = eb["halfwidth"]
    return dict(n=2, replicate_spread=hull, half_range=hull.width()/2,
                empirical_bernstein=dict(assumed_support=support, mean=mean,
                    variance_upper=eb["variance"], alpha_eff=eb["alpha_eff"],
                    confidence=eb["confidence"], halfwidth_upper=radius,
                    unclipped=outward_round(mean + Interval(-radius, radius), 10**9),
                    clipped=support.intersect(mean + Interval(-radius, radius))))


def mechanism(name):
    pem = name in ("M1", "M2", "M3")
    return dict(schema="mechanism_ref@1", mechanism_ref_id=name,
                source_type="standalone_literature", graph_sha256=None, spec_sha256=None,
                equation_sha256=sha256_anchor(EQUATIONS[name].encode()),
                family="electrolysis_polarization" if pem else "oer_surface", name=name,
                module_prefix=None, required_theorems=[], sibling_repo_ref="doi:"+CHEN if pem else FORMAL,
                screen_status="not_applicable", cert_status="not_run")


def parameters(name, box):
    assumptions = {
        "E_rev": "Module 1 reference voltage at 60 C, +/-5 mV.",
        "R_ohm": "Five HFR extrema rounded out to 1e-4 plus Module 1 contact allowance +/-0.0005.",
        "c_mt": "10-30 mV prior around RT/(2F) at 333.15 K.",
        "j_lim": "Scenario of two to three times the highest setpoint, no measured limiting current.",
        "j_tr": "Fixed transition scale of 0.3 A/cm^2 in the calibration window.",
    }
    fit = "Low-current OLS at nominal nuisance parameters. Width reflects numerical rounding only."
    result = []
    for key, iv in box.items():
        unit = ("A/cm^2" if key in ("j0", "j_tr", "j_lim") else
                "ohm cm^2" if key == "R_ohm" else "V")
        result.append(dict(schema="parameter_interval@1", mechanism_ref_id=name, graph_sha256=None,
                           parameter=key, **bounds(iv, unit), basis="assumed" if key in assumptions
                           else "fitted", provenance=assumptions.get(key, fit)))
    return result


def observation(file, oid, quantity, conditions, bracket):
    pem = file["doi"] == CHEN
    note = ("Setpoint, mean cell voltage, assumed +/-1 mV, k=1." if pem else
            "NiFeC M1/M2 min-max, k=1 times half range, descriptive only, unknown coverage. "
            "Conditional 95% empirical Bernstein comparison in the audit.")
    return dict(schema="observable_observation@1", observation_id=oid, quantity=quantity,
                operating_conditions=conditions, value_lower=str(bracket.lo), value_upper=str(bracket.hi),
                unit="V" if pem else "1", uncertainty_type="assumed" if pem else "replicate_spread",
                bound_interpretation="standard_uncertainty" if pem else "expanded_uncertainty",
                coverage_factor="1", dataset_doi=file["doi"], dataset_license=file["license"],
                data_sha256=file["sha256"], source=file["path"] + " | " + note)


def certificate(mech, params, obs, env, delta, lean):
    name = mech["mechanism_ref_id"]
    digests = dict(mechanism_ref_sha256=sha256_anchor(mech),
                   parameter_intervals_sha256=sha256_anchor(params),
                   observations_sha256=sha256_anchor([obs]))
    cert = dict(schema="model_discrepancy_cert@1", cert_id=obs["observation_id"]+"-"+name,
                mechanism_ref_id=name, input_digests=digests, observation_ids=[obs["observation_id"]],
                domain=obs["operating_conditions"], delta_bound=str(delta),
                delta_semantics="observable_residual", delta_space="linear",
                envelope_L=str(env.lo), envelope_H=str(env.hi), initial_bound_d0=None,
                trajectory_bound_dX=None, input_bound_dU=None, lipschitz_Lx=None, lipschitz_Lu=None,
                checker_backend="lean4_rat" if lean else "python_interval",
                lean_certificate_path=str(LEAN.relative_to(ROOT)) if lean else None,
                proof_status="verified" if lean else "not_run",
                empirical_verdict=evaluate_empirical_verdict(env, [obs]))
    oed.validate_bundle(mech, params, [obs], cert)
    return cert


def evaluate(records, obs, envs, lean_ids):
    certs = [certificate(records["mechanisms"][k], records["parameters"][k], obs, v,
                         DELTA if obs["dataset_doi"] == CHEN else 0, k in lean_ids)
             for k, v in envs.items()]
    records["observations"][obs["observation_id"]] = obs
    records["certificates"].update({c["cert_id"]: c for c in certs})
    return dict(observation_id=obs["observation_id"], bound_interpretation=obs["bound_interpretation"],
                falsified_ref_ids=[c["mechanism_ref_id"] for c in certs
                                   if c["empirical_verdict"] != "consistent"],
                verdicts={c["cert_id"]: c["empirical_verdict"] for c in certs})


def comparison(records, summary, envs, domain, criterion):
    obs = records["observations"][summary["observation_id"]]
    shared = dict(candidate_ref_ids=list(envs), condition_domain=domain, criterion=criterion)
    task = dict(schema="discrimination_task@1", **shared)
    result = dict(schema="discrimination_result@1", **shared,
                  witness_conditions=obs["operating_conditions"],
                  falsified_ref_ids=summary["falsified_ref_ids"])
    oed.validate_discrimination_bundle(task, result, list(records["mechanisms"].values()))
    records["designs"][obs["observation_id"]+"-"+criterion] = dict(task=task, result=result)
    return dict(**summary, criterion=criterion)


def polarization(files, records, boxes, samples, asr):
    pool = [design_row(j, v, boxes) for j, v in samples]
    selected, comparisons = {}, {}
    witnesses = {k: oed.select_design(pool, k)["witness"][0] for k in CRITERIA}
    for i, row in enumerate(pool, 1):
        obs = observation(files["polarization"], f"pem60-{i}", row["o"],
                          pem_conditions(P(row["u"])), row["observed_V"])
        lean_ids = list(boxes) if row["u"] == witnesses[CRITERIA[0]] else []
        row["evaluation"] = evaluate(records, obs, row["envelopes"], lean_ids)
    for method in pool[0]["scores"]:
        if method in CRITERIA:
            row = next(r for r in pool if r["u"] == witnesses[method])
            comparisons[method] = comparison(records, row["evaluation"], row["envelopes"],
                                             pem_conditions(Interval("0.02", 2)), method)
        else:
            row = max(pool, key=lambda r: r["scores"][method])
        missed = row["evaluation"]["falsified_ref_ids"]
        selected[method] = dict(j=row["u"], score=row["scores"][method],
                                cumulative_cost=row["cost"], guaranteed_pairs=row["guaranteed_pairs"],
                                eliminated=missed, surviving=[k for k in boxes if k not in missed])
    audit = dict(boxes=boxes, ASR_ohm_cm2=asr, delta_V=DELTA, epsilon_V=EPS,
                 calibration="Ten setpoints <=0.5 A/cm^2, OLS with intercept, HFR midpoint, "
                             "nominal E_rev and nominal transport or transition parameters. "
                             "Nine higher setpoints excluded from calibration. Offline selection.",
                 priors="Fitted b and j0 have rounding widths only. E_rev, R_ohm and assumed 5 mV "
                        "discrepancy apply to all models. M2 j_lim in [4,6] is a scenario, "
                        "not identified by the dataset. Sensitivity uses [2.01,6] at fixed kinetics.",
                 cost="1 + (j / (1 A/cm^2))^2 in relative stress units",
                 baselines="Point predictions at box midpoints, variance proxy bare width^2/12, "
                           "noise variance (1 mV)^2, equal prior weights. Same interval verdicts.",
                 tie_break="Set count, maximum excess margin, minimum cost, source row order.",
                 bv_exclusion=bv_check(boxes["M1"], min(j for j, _ in samples)),
                 selections=selected, comparisons=comparisons, pool=pool,
                 missed_points={k: sum(k in p["evaluation"]["falsified_ref_ids"] for p in pool)
                                for k in boxes},
                 M2_wider_prior_missed_points=sum(p["wider_j_lim_M2_disjoint"] for p in pool))
    return audit, next(r for r in pool if r["u"] == selected[CRITERIA[0]]["j"])


def oer_channels(files, records):
    t = tafel()
    ph, rho = orders()
    alpha_stats = {mat: {window: spread([r[window]["alpha_app"] for r in reps.values()], Interval(0, 2))
                         for window in ("all_nine", "low_five", "high_four")} for mat, reps in t.items()}
    order_stats = {mat: {v: spread([r[v]["reactionOrder"] for r in reps.values()], Interval(-1, 3))
                         for v in ("0.575", "0.650", "0.750")} for mat, reps in rho.items()}
    channels = {}
    for key, stats, file, conditions in (
        ("alpha_app", alpha_stats["NiFeC"]["low_five"], "Figure_4",
         dict(applied=bounds(Interval("0.5", "0.6"), "V vs Ag/AgCl"), KOH=bounds(P(1), "M"))),
        ("reactionOrder", order_stats["NiFeC"]["0.650"], "Figure_5",
         dict(applied=bounds(P("0.650"), "V vs Ag/AgCl"), KOH=bounds(Interval("0.2", 1), "M"),
              pH=bounds(Interval("13.13", "13.68"), "1"))),
    ):
        envs = OER_RANGES[key]
        bracket = stats["replicate_spread"]
        obs = observation(files[file], "NiFeC-"+key, key, conditions, bracket)
        evaluation = evaluate(records, obs, envs, [VT, VH])
        summary = comparison(records, evaluation, envs, conditions, CRITERIA[0])
        score = oed.score_design(envs, bracket.width()/2, 1, CRITERIA[0])
        eb = stats["empirical_bernstein"]["clipped"]
        channels[key] = dict(**summary, observed=bracket, model_ranges=envs,
                             guaranteed_pairs=score["guaranteed_pairs"],
                             VT_VH_gap=oed.interval_gap(envs[VT], envs[VH]),
                             assumed_repeat_diameter=bracket.width(),
                             eb_guaranteed_pairs=oed.score_design(envs, eb.width()/2, 1,
                                                                  CRITERIA[0])["guaranteed_pairs"],
                             eb_disjoint=[k for k, iv in envs.items() if iv.is_disjoint(eb)])
    return dict(tafel=t, sweeps=rho, concentration_grid=ph, alpha_stats=alpha_stats,
                reaction_order_stats=order_stats, channels=channels,
                family_alpha_NiFeB=alpha_stats["NiFeB"]["low_five"]["replicate_spread"],
                method="Last 25 nonempty readings per step. OLS of V-I*Rs on log10(I). "
                       "Low 0.500-0.600 V, high 0.625-0.700 V and full nine-step fits. "
                       "alpha=ln(10)*RT/(F*b), assumed 298.15 K, R=8.314462618, F=96485.33212. "
                       "LSV current linearly interpolated at fixed Ag/AgCl potential, "
                       "OLS of log10(I) on measured pH. 0.650 V is the case comparison, "
                       "0.575 and 0.750 V are additional paper-potential diagnostics.",
                uncertainty="Numerical bounds enclose decimal processing. Replicate range is descriptive. "
                            "Maurer-Pontil fixed-n two-sided 95% requires iid draws and assumed finite "
                            "support. Neither premise is established. n=1 has no spread estimate.",
                bridge=dict(source=FORMAL, path="ChemPaperLib/Electrochemistry/TafelIdentifiability",
                    references=["exact_60_three_way_collision", "approx_60_ec_vs_temkinVT",
                                "reactionOrder_separates_temkinVH_from_ec_and_temkinVT",
                                "falsify_singleStepBVForward_of_alpha_ge_one", "falsify_ecIrrev2_of_alpha_ge_one"],
                    scope="Observable signatures only. VT and VH at symmetric half coverage, EC closed "
                          "outer bounds for positive rates. Zero model discrepancy is an idealization. "
                          "The VT/VH collision is structural. NiFeC alpha already excludes both points. "
                          "A finite OLS slope is a proxy for a local derivative, conditional on positive "
                          "differentiable current, constant regime, log10(activity)=pH+constant, and "
                          "matching potential coordinates. No identification of an OER pathway.",
                    sensitivity="NiFeB M2 currents at 0.500 and 0.525 V coincide for all 300 samples. "
                                "The alpha>=1 conclusion uses both columns as supplied. "
                                "Omitting 0.525 V removes the strict family exclusion."))


def lean_interval(name, iv):
    return f"def {name} : RatInterval := ⟨{iv.lo}, {iv.hi}, by norm_num⟩"


def render(w, oer):
    alpha, order = (oer["channels"][key]["observed"] for key in ("alpha_app", "reactionOrder"))
    definitions = dict(voltageObs=w["observed_V"], M1=w["envelopes"]["M1"],
                       transport=w["envelopes"]["M2"], M3=w["envelopes"]["M3"],
                       alphaObs=alpha, orderObs=order, borateAlpha=oer["family_alpha_NiFeB"],
                       alphaVT=OER_RANGES["alpha_app"][VT], alphaVH=OER_RANGES["alpha_app"][VH],
                       orderVT=OER_RANGES["reactionOrder"][VT], orderVH=OER_RANGES["reactionOrder"][VH],
                       orderEC=OER_RANGES["reactionOrder"][EC])
    defs = "\n".join(lean_interval(k, v) for k, v in definitions.items())
    source = f"""module
public import FormalChemLab.Uncertainty.CertFoundations
import all FormalChemLab.Uncertainty.CertFoundations
public import FormalChemLab.Falsification.DiscriminationFoundations
import all FormalChemLab.Falsification.DiscriminationFoundations
public import Mathlib.Tactic.NormNum
public import Mathlib.Tactic.Linarith

public section
namespace FormalChemLab.M2.CaseB
open FormalChemLab.M1 FormalChemLab.M2

set_option autoImplicit false

-- Python supplies the enclosures. The kernel checks consequences of these endpoints.
-- PEMWE at {w['u']} A/cm^2, 60 C. Units are V per cell.
{defs}

theorem pemGap : 2 * ({EPS} : ℚ) < intervalGap M1 M3 := by
  norm_num [intervalGap, M1, M3, max_def]

theorem pemSeparation :
    ∀ y : ℝ, (∀ z : ℝ, |z - y| ≤ {EPS} → ¬ M1.mem z) ∨
      (∀ z : ℝ, |z - y| ≤ {EPS} → ¬ M3.mem z) := by
  simpa using guaranteed_single_experiment_falsification (by norm_num) pemGap

theorem pemBracket : voltageObs.disjoint M1 ∨ voltageObs.disjoint M3 :=
  guaranteed_bracket_falsification (by norm_num [voltageObs]) pemGap

"""
    for name in ("M1", "M2"):
        bare = w["bare_V"][name]
        model = "transport" if name == "M2" else name
        source += f"""theorem refute{name} (m y : ℝ) (hy : voltageObs.mem y) :
    ¬ ({bare.lo} ≤ m ∧ m ≤ {bare.hi} ∧ |y - m| ≤ {DELTA}) := by
  apply linear_discrepancy_falsification (env := {model}) hy
  · norm_num [RatInterval.disjoint, voltageObs, {model}]
  · norm_num [{model}]
  · norm_num [{model}]

"""
    m = w["bare_V"]["M3"]
    source += f"""theorem consistentM3 :
    ¬ voltageObs.disjoint M3 ∧
    ∃ m y : ℝ, voltageObs.mem y ∧ {m.lo} ≤ m ∧ m ≤ {m.hi} ∧ |y-m| ≤ {DELTA} := by
  constructor
  · norm_num [RatInterval.disjoint, voltageObs, M3]
  · refine ⟨{w['observed_V'].midpoint()}, {w['observed_V'].midpoint()}, ?_⟩
    norm_num [RatInterval.mem, voltageObs]

-- The two symmetric half-coverage signatures coincide on the first channel.
theorem tafelCollision : intervalGap alphaVT alphaVH = 0 := by
  norm_num [intervalGap, alphaVT, alphaVH, max_def]

theorem noTafelWitness : ¬ (2 * ({alpha.width()/2} : ℚ) < intervalGap alphaVT alphaVH) := by
  rw [tafelCollision]
  norm_num

theorem orderGap : 2 * ({order.width()/2} : ℚ) < intervalGap orderVT orderVH := by
  norm_num [intervalGap, orderVT, orderVH, max_def]

theorem orderSeparation :
    ∀ _a r : ℝ, (∀ z : ℝ, |z - r| ≤ {order.width()/2} → ¬ orderVT.mem z) ∨
      (∀ z : ℝ, |z - r| ≤ {order.width()/2} → ¬ orderVH.mem z) := by
  simpa using multi_observable_separates_pair (by norm_num) orderGap

theorem orderECSeparation :
    2 * ({order.width()/2} : ℚ) < intervalGap orderEC orderVH := by
  norm_num [intervalGap, orderEC, orderVH, max_def]

-- Conditional on the low five-step NiFeB bracket, including the duplicate trace.
theorem borateFamily {{P : Type*}} (alpha : P → ℝ) (h : ∀ p, alpha p < 1) :
    ∀ p y, borateAlpha.mem y → y ≠ alpha p :=
  family_falsify_of_strict_upper_bound h (by norm_num [borateAlpha])

theorem singleStepBVForward (beta y : ℝ) (hb : 0 < beta) (hu : beta < 1)
    (hy : borateAlpha.mem y) : y ≠ beta :=
  borateFamily (fun b : {{b : ℝ // 0 < b ∧ b < 1}} => b.val)
    (fun b => b.property.2) ⟨beta, hb, hu⟩ y hy

-- a = c*k1p and b = k1m in the irreversible EC expression.
theorem irreversibleEC (a b kc beta y : ℝ) (ha : 0 < a) (hb : 0 < b)
    (hk : 0 < kc) (hu : beta < 1) (hy : borateAlpha.mem y) :
    y ≠ (b + kc * beta) / (a + b + kc) := by
  have h : (b + kc * beta) / (a + b + kc) < 1 := by
    apply (div_lt_one (by linarith : 0 < a + b + kc)).2
    linarith [mul_lt_mul_of_pos_left hu hk]
  exact borateFamily (fun x : {{x : ℝ // x < 1}} => x.val)
    (fun x => x.property) ⟨_, h⟩ y hy

"""
    for obs, model in (("alphaObs", "alphaVT"), ("alphaObs", "alphaVH"),
                       ("orderObs", "orderVT"), ("orderObs", "orderVH")):
        source += f"""theorem exclude_{model} {{P : Type*}} (f : P → ℝ) (h : ∀ p, {model}.mem (f p)) :
    ∀ p y, {obs}.mem y → y ≠ f p :=
  family_falsify_of_range_disjoint h (by norm_num [RatInterval.disjoint, {obs}, {model}])

"""
    names = re.findall(r"^theorem (\w+)", source, re.M)
    return source + "".join(f"#print axioms {name}\n" for name in names) + "\nend FormalChemLab.M2.CaseB\n"


def rejected_lean(source, target):
    with tempfile.TemporaryDirectory(dir=OUT) as directory:
        path = Path(directory)/LEAN.name
        path.write_text(source)
        check = lake(str(path))
        line = source[:source.index(target)].count("\n") + 1
        stop = source.find("\n\n", source.index(target))
        last = source[:stop].count("\n") + 1
        errors = re.findall(r"GeneratedDiscCertB\.lean:(\d+):\d+: error:", check.stdout + check.stderr)
        if check.returncode != 1 or not any(line <= int(n) <= last for n in errors):
            raise RuntimeError(check.stdout + check.stderr)
        return dict(exit_code=check.returncode, rejected=True, theorem=target.split()[1])


def verify(source, witness, records):
    version = lake("--version")
    if version.returncode or "version 4.36.0," not in version.stdout:
        raise RuntimeError(version.stdout + version.stderr)
    lines = verify_certificate(LEAN, source, REPORTS / "m2_case_b_axioms.txt", 18)
    info = dict(version="4.36.0", exit_code=0, axiom_checks=len(lines),
                axioms="reports/m2_case_b_axioms.txt", command="lake env lean ../" + str(LEAN.relative_to(ROOT.parents[1])),
                scope="Rational endpoint implications. CSV reduction and logarithm evaluation in Python.")
    alpha = OER_RANGES["alpha_app"]
    score = oed.score_design(alpha, Q(0), 1, CRITERIA[0])
    if score["guaranteed_pairs"]:
        raise ValueError("Colliding signatures admitted as a witness")
    invalid = source + "\ntheorem invalidSplit : (0 : ℚ) < FormalChemLab.M2.intervalGap " \
        "FormalChemLab.M2.CaseB.alphaVT FormalChemLab.M2.CaseB.alphaVH := by\n" \
        "  rw [FormalChemLab.M2.CaseB.tafelCollision]\n  norm_num\n\n"
    overlap = rejected_lean(invalid, "theorem invalidSplit")
    cert = records["certificates"][witness["evaluation"]["observation_id"]+"-M1"]
    name = cert["mechanism_ref_id"]
    wrong = records["observations"]["pem60-1"]
    try:
        oed.validate_bundle(records["mechanisms"][name], records["parameters"][name], [wrong], cert)
    except ValueError as exc:
        if "observation IDs" not in str(exc):
            raise
        swapped = dict(rejected=True, expected=cert["observation_ids"], supplied=wrong["observation_id"],
                       error=str(exc))
    else:
        raise ValueError("Swapped observation accepted")
    env = witness["envelopes"]
    changed = Interval(env["M1"].lo, env["M3"].lo)
    tampered = source.replace(lean_interval("M1", env["M1"]), lean_interval("M1", changed), 1)
    fault = rejected_lean(tampered, "theorem pemGap")
    return info, dict(overlapping_witness=dict(python_rejected=True, pair=[VT, VH], gap="0", **overlap),
                      swapped_observation=swapped,
                      tampered_endpoint=dict(old=env["M1"].hi, new=changed.hi, **fault))


def main():
    files = provenance()
    samples, asr, resistance = load_pem()
    boxes = calibration(samples, resistance)
    records = dict(mechanisms={k: mechanism(k) for k in EQUATIONS},
                   parameters={k: parameters(k, boxes.get(k, {})) for k in EQUATIONS},
                   observations={}, certificates={}, designs={})
    pem, witness = polarization(files["files"], records, boxes, samples, asr)
    oer = oer_channels(files["files"], records)
    counts = Counter()
    for record in [*records["mechanisms"].values(), *records["observations"].values(),
                   *records["certificates"].values(),
                   *(p for params in records["parameters"].values() for p in params),
                   *(item for pair in records["designs"].values() for item in pair.values())]:
        oed.validate_m2_contract(record)
        counts[record["schema"]] += 1
    OUT.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    lean, faults = verify(render(witness, oer), witness, records)
    save(OUT/"contracts.json", records)

    audit = dict(case="2B", evidence="wet_lab", manifest="data/manifest_2b_electrochem.json",
                 equations=EQUATIONS, contracts=counts, lean=lean,
                 fault_injection=faults, **{"2B-1": pem, "2B-2": oer})
    save(REPORTS/"m2_case_b_audit.json", audit)
    print(json.dumps(dict(contracts=counts, witness_j=witness["u"], missed=pem["missed_points"],
                          lean=lean, faults=faults), default=encode))


if __name__ == "__main__":
    main()
