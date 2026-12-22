"""Receipt-bound empirical decisions and finite-grid experimental design."""

import json
from copy import deepcopy
from itertools import combinations

from formalchemlab.contracts import canonical_bytes, sha256_anchor, validate_contract
from formalchemlab.contracts.compatibility import effective_separation, to_v2_provenance
from formalchemlab.core import RatInterval, canonical_rat, parse_rat
from formalchemlab.engines.falsification import build_falsification_oed, interval_gap
from formalchemlab.engines.uncertainty import evaluate_empirical_verdict, propagate_envelope


def _replicates(observations, receipt, group_id, channel_id, quantity, min_replicates, simulation):
    if type(min_replicates) is not int or min_replicates < 1:
        raise ValueError("invalid_min_replicates")
    if not isinstance(receipt, dict) or receipt.get("schema") != "wetlab_intake_receipt@1":
        raise ValueError("expected wetlab_intake_receipt@1")
    fixture = (str(receipt.get("receipt_id")).startswith("fixture:") and
               str(receipt.get("bundle_id")).startswith("fixture:"))
    validate_contract(receipt, allow_test_fixtures=fixture)
    if simulation is True and not fixture:
        raise ValueError("fixture_simulation_only")
    if receipt["custody_gate_status"] != "private_custody_attested" and simulation is not True:
        raise ValueError("private_custody_required")
    if fixture and simulation is not True:
        raise ValueError("fixture_simulation_required")

    index = {}
    for obs in observations:
        validate_contract(obs, system_id=receipt["system_id"])
        if obs["schema"] != "experiment_observation@2":
            raise ValueError("expected experiment_observation@2")
        oid = obs["observation_id"]
        if oid in index or receipt["observation_digests"].get(oid) != sha256_anchor(obs):
            raise ValueError("observation_digest_mismatch")
        meta = receipt["observation_metadata"][oid]
        if (obs["quantity"] != meta["quantity"] or obs["anomaly_preserved"] is not True
                or obs["provenance_tier"] != to_v2_provenance(obs["source"])
                or obs["dataset_doi"] != "internal:wetlab/" + receipt["bundle_id"]):
            raise ValueError("observation_binding_mismatch")
        index[oid] = obs
    if index.keys() != receipt["observation_metadata"].keys():
        raise ValueError("incomplete_observation_set")

    rows, indices = [], set()
    first_context = None
    for oid, meta in receipt["observation_metadata"].items():
        group = meta["replicate_group"]
        if (group["group_id"], meta["channel_id"], meta["quantity"]) != (group_id, channel_id, quantity):
            continue
        if meta["blank_control"]["blank_verified"] is not True:
            raise ValueError("verified_blank_required")
        if group["kind"] != "replicate" or group["index"] in indices:
            raise ValueError("invalid_replicate")
        obs = index[oid]
        context = (group["count"], meta["order_binding"], meta["lineage"]["recipe_id"],
                   meta["condition_tokens"], obs["operating_conditions"], obs["unit"])
        if first_context is None:
            first_context = context
        elif context != first_context:
            raise ValueError("inconsistent_replicates")
        indices.add(group["index"])
        rows.append(obs)
    if len(rows) < min_replicates:
        raise ValueError("insufficient_replicates")
    return sorted(rows, key=lambda row: row["observation_id"])


def _check_domain(conditions, domain):
    if conditions.keys() != domain.keys():
        raise ValueError("condition_axes_mismatch")
    for name, value in conditions.items():
        bounds = domain[name]
        if (value["unit"] != bounds["unit"] or not
                parse_rat(bounds["lower"]) <= parse_rat(value["lower"])
                <= parse_rat(value["upper"]) <= parse_rat(bounds["upper"])):
            raise ValueError("outside_condition_domain")


def _components(edges):
    neighbors = {}
    for a, b in edges:
        neighbors.setdefault(a, set()).add(b)
        neighbors.setdefault(b, set()).add(a)
    groups = []
    while neighbors:
        pending, group = {min(neighbors)}, set()
        while pending:
            node = pending.pop()
            group.add(node)
            pending.update(neighbors.pop(node) - group)
        groups.append(sorted(group))
    return groups


def rank_wetlab_designs(surviving_ids, designs, observable_scales, condition_domain):
    """Rank pre-screened designs in input order, keeping the first on ties.

    Each design supplies conditions, errors by measured observable, and
    discrepancy-inclusive envelopes[mechanism][observable] as RatIntervals.
    Only keys with declared scales enter the score. An absent grid provides
    no evidence of non-identifiability.
    """
    survivors = sorted(surviving_ids)
    if len(set(survivors)) != len(survivors):
        raise ValueError("duplicate_survivor")
    pairs = list(combinations(survivors, 2))
    separable, scores = set(), []
    best, best_score = None, None
    if pairs:
        for i, design in enumerate(designs):
            _check_domain(design["conditions"], condition_domain)
            envelopes = design["envelopes"]
            if not set(survivors) <= envelopes.keys():
                raise ValueError("incomplete_design")
            margins = {}
            for pair in pairs:
                a, b = pair
                margins[pair] = effective_separation(
                    [envelopes[a], envelopes[b]], design["errors"], observable_scales)
                if margins[pair] > 0:
                    separable.add(pair)
            score = min(margins.values())
            scores.append(canonical_rat(score))
            if best_score is None or score > best_score:
                best, best_score = i, score
    edges = [pair for pair in pairs if pair not in separable] if scores else []
    return dict(scores=scores, best_index=best, indistinguishable_groups=_components(edges),
                indistinguishable_pairs=[list(pair) for pair in edges],
                separable_pairs=[list(pair) for pair in sorted(separable)])


def _certificate(mechanism, parameters, rows, domain, delta, model):
    if not isinstance(model, RatInterval):
        raise ValueError("expected a nominal RatInterval")
    envelope = propagate_envelope(model, delta["value"], delta_space=delta["delta_space"])
    cert = dict(
        schema="discrepancy_cert@2", system_id=rows[0]["system_id"],
        provenance_tier=rows[0]["provenance_tier"], mechanism_ref_id=mechanism["mechanism_ref_id"],
        input_digests=dict(mechanism_ref_sha256=sha256_anchor(mechanism),
                           parameter_intervals_sha256=sha256_anchor(parameters),
                           observations_sha256=sha256_anchor(rows)),
        observation_ids=[obs["observation_id"] for obs in rows], domain=domain,
        delta_bound=delta["value"], delta_space=delta["delta_space"],
        delta_semantics=delta["delta_semantics"], envelope_L=canonical_rat(envelope.lo),
        envelope_H=canonical_rat(envelope.hi), initial_bound_d0=None, trajectory_bound_dX=None,
        input_bound_dU=None, lipschitz_Lx=None, lipschitz_Lu=None, checker_backend="python_interval",
        lean_certificate_path=None, lean_status="not_run", proof_decl_ref=None, lean_file_sha256=None,
        empirical_verdict=evaluate_empirical_verdict(envelope, rows),
    )
    cert["cert_id"] = sha256_anchor(cert)
    validate_contract(cert)
    residuals = []
    for obs in rows:
        measured = RatInterval(obs["value_lower"], obs["value_upper"])
        residual = measured - model
        residuals.append(dict(mechanism_ref_id=mechanism["mechanism_ref_id"],
                              observation_id=obs["observation_id"], unit=obs["unit"],
                              lower=canonical_rat(residual.lo), upper=canonical_rat(residual.hi),
                              envelope_gap=canonical_rat(interval_gap(measured, envelope)),
                              verdict=evaluate_empirical_verdict(envelope, [obs])))
    return cert, residuals


def _pair_evidence(claims, rejected, anchor, numeric, tokens):
    # Material incompatibility needs an explicit attribution by the caller.
    # A rejected mechanism alone does not identify a material pair.
    evidence = []
    for claim in claims:
        if claim["mechanism_ref_id"] not in rejected:
            raise ValueError("hard_refutation_required_for_pair")
        conditions = claim["conditions"]
        if not conditions.keys() - {"notes"}:
            raise ValueError("missing_pair_conditions")
        for key, value in conditions.items():
            if key in ("pressure_bar", "temperature_K"):
                point = numeric.get(key)
                unit = "bar" if key == "pressure_bar" else "K"
                if not point or point != dict(lower=value, upper=value, unit=unit):
                    raise ValueError("pair_condition_mismatch")
            elif key != "notes" and tokens.get(key) != value:
                raise ValueError("pair_condition_mismatch")
        materials = sorted(claim["materials"])
        if len(materials) != 2:
            raise ValueError("expected_material_pair")
        evidence.append(dict(materials=materials, pair_id="::".join(materials),
                             status="falsified_at_conditions", conditions=conditions,
                             evidence_ref=anchor))
    return evidence


def falsify_wetlab_observations(observations, receipt, *, ledger, candidate_id, candidate_revision,
                                 group_id, channel_id, quantity, condition_tokens, models,
                                 min_replicates=2, allow_unattested_fixture_simulation=False,
                                 designs=(), observable_scales=None, collision_witness=None,
                                 incompatibility_claims=()):
    """Evaluate one comparable replicate group against a ledger's mechanisms.

    models maps each reference to a nominal RatInterval under 'prediction'
    and a declared 'upstream_theorem'. Predictions must enclose the model
    over the ledger windows and specified tokens. Apply the ledger's common
    linear observable discrepancy here, before comparing closed intervals.

    For a grid with unresolved groups supply collision_witness containing
    upstream_theorem and recommended_oed_observable. Optional material claims
    explicitly bind mechanism_ref_id, materials and conditions.
    """
    rows = _replicates(observations, receipt, group_id, channel_id, quantity, min_replicates,
                       allow_unattested_fixture_simulation)
    system = receipt["system_id"]
    validate_contract(ledger, system_id=system)
    candidate = dict(candidate_id=candidate_id, candidate_revision=candidate_revision)
    if ledger["schema"] != "assumption_ledger@2" or candidate not in ledger["candidates"]:
        raise ValueError("unrecognized_candidate_revision")
    mechanisms = {m["mechanism_ref_id"]: m for m in ledger["mechanisms"]}
    if len(mechanisms) != len(ledger["mechanisms"]) or len(models) < 2 or models.keys() != mechanisms.keys():
        raise ValueError("invalid_mechanism_set")
    domain = {w["channel"]: dict(lower=w["lo"], upper=w["hi"], unit=w["unit"])
              for w in ledger["operating_windows"]}
    if len(domain) != len(ledger["operating_windows"]):
        raise ValueError("duplicate_condition_axis")
    _check_domain(rows[0]["operating_conditions"], domain)
    tokens = receipt["observation_metadata"][rows[0]["observation_id"]]["condition_tokens"]
    if canonical_bytes(tokens) != canonical_bytes(condition_tokens):
        raise ValueError("condition_tokens_mismatch")
    delta = ledger.get("delta_bound")
    if (not delta or delta["delta_semantics"] != "observable_residual"
            or delta["delta_space"] != "linear" or delta["unit"] != rows[0]["unit"]):
        raise ValueError("applicable_linear_discrepancy_required")

    certs, residuals, rejected, conflicts, falsified = [], [], [], [], []
    for ref in sorted(models):
        mechanism = mechanisms[ref]
        theorem = models[ref]["upstream_theorem"]
        if theorem not in mechanism["required_theorems"] or not theorem.strip():
            raise ValueError("unbound_upstream_theorem")
        parameters = [p for p in ledger["parameters"] if p["mechanism_ref_id"] == ref]
        cert, details = _certificate(mechanism, parameters, rows, domain, delta, models[ref]["prediction"])
        certs.append(cert)
        residuals.extend(details)
        if cert["empirical_verdict"] == "falsified_hard_bound":
            rejected.append(ref)
            witness = next(obs for obs, item in zip(rows, details)
                           if item["verdict"] == "falsified_hard_bound")
            falsified.append(dict(mechanism_class=mechanism["name"], upstream_theorem=theorem,
                                  evidence_strength=witness["evidence_strength"], lean_status="not_run",
                                  proof_instance_ref=dict(proof_decl_ref=None, lean_file_sha256=None)))
        elif cert["empirical_verdict"] == "inconsistent_at_coverage":
            conflicts.append(ref)

    survivors = sorted(models.keys() - set(rejected))
    designs = list(designs)
    ranking = rank_wetlab_designs(survivors, designs, observable_scales, domain)
    witnesses = []
    for group in ranking["indistinguishable_groups"]:
        if not collision_witness:
            raise ValueError("collision_witness_required")
        witnesses.append(dict(collision_regime=json.dumps(group, separators=(",", ":")),
                              upstream_theorem=collision_witness["upstream_theorem"],
                              recommended_oed_observable=collision_witness["recommended_oed_observable"]))
    best = ranking["best_index"]
    conditions = None
    error = None
    if best is not None and parse_rat(ranking["scores"][best]) > 0:
        conditions = designs[best]["conditions"]
        errors = designs[best]["errors"]
        if len(errors) == 1:
            error = next(iter(errors.values()))
    tier = to_v2_provenance(rows[0]["source"])
    oed = build_falsification_oed(
        system_id=system, provenance_tier=tier, candidate_ref_ids=sorted(models),
        condition_domain=domain, criterion="max_interval_separation", falsified_ref_ids=rejected,
        witness_conditions=conditions, error_bound=error,
        non_identifiability_witnesses=[w["collision_regime"] for w in witnesses])
    anchor = dict(doi="internal:wetlab-receipt/" + receipt["receipt_id"],
                  manifest_sha256=sha256_anchor(canonical_bytes(receipt)))
    feedback = dict(
        schema="discovery_feedback@2", target_consumer="FormalChemGen", system_id=system,
        provenance_tier=tier, **candidate, evidence_ref=anchor, delta_bound=delta,
        assumption_ledger_ref=dict(id=ledger["ledger_id"], sha256=sha256_anchor(ledger)),
        falsified_mechanisms=falsified, non_identifiability_witnesses=witnesses,
        incompatibility_evidence=_pair_evidence(incompatibility_claims, rejected, anchor,
                                                rows[0]["operating_conditions"], condition_tokens),
        runtime_breach_events=[],
    )
    feedback["feedback_id"] = sha256_anchor(feedback)
    validate_contract(feedback)
    return deepcopy(dict(discrepancy_certs=certs, residuals=residuals, falsification_oed=oed,
                         discovery_feedback=feedback, falsified_ref_ids=rejected,
                         inconsistent_at_coverage=conflicts, design_ranking=ranking))
