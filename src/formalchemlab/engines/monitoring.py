"""Exact sampled-data filtering, sequential monitoring and fallback supervision."""

from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction
from functools import partial
from math import floor
from typing import NamedTuple

from formalchemlab.contracts import validate_contract
from formalchemlab.core.gronwall import gronwall_bound
from formalchemlab.core.rational_linalg import dot_q
from formalchemlab.core.rationals import parse_rat as q
import formalchemlab.engines._lean as _lean
from formalchemlab.engines._lean import ALLOWED_AXIOMS, format_axioms_audit_txt, lean_env

TARGETS = ("SafetyFilterFoundations", "GeneratedFilterCertA", "GeneratedFilterCertB", "GeneratedFilterCertC")
public_theorems = partial(_lean.public_theorems, targets=TARGETS)
scan_forbidden_lean_tokens = partial(_lean.scan_forbidden_lean_tokens, targets=TARGETS)
collect_module_axioms = partial(_lean.collect_module_axioms, targets=TARGETS)


def run_lake_build(lean_dir, targets=TARGETS):
    return _lean.run_lake_build(lean_dir, targets)


class KKTWitness(NamedTuple):
    u_star: tuple[Fraction, ...]
    lam: Fraction
    mu_lo: tuple[Fraction, ...]
    mu_hi: tuple[Fraction, ...]
    qp_weights: tuple[Fraction, ...]


def _clip(x, lo, hi):
    return min(hi, max(lo, x))


def _farkas(barrier_id, phi, b):
    if not isinstance(barrier_id, str) or not barrier_id.strip():
        raise ValueError("infeasible barrier must be named")
    return dict(barrier_id=barrier_id, phi_max=phi, b_rob=b, deficit=b - phi)


def solve_1d_box_cbf(u_nom, u_min, u_max, a, b_rob, *, barrier_id):
    """Return the minimizing Fraction or a named Farkas witness."""
    u, lo, hi, a, b = map(q, (u_nom, u_min, u_max, a, b_rob))
    if lo > hi:
        raise ValueError("inverted certified box")
    phi = max(a * lo, a * hi)
    if phi < b:
        return _farkas(barrier_id, phi, b)
    if a > 0:
        lo = max(lo, b / a)
    elif a < 0:
        hi = min(hi, b / a)
    return _clip(u, lo, hi)


def _vectors(*vectors):
    result = [tuple(map(q, v)) for v in vectors]
    if not result[0] or any(len(v) != len(result[0]) for v in result):
        raise ValueError("expected equal nonempty vector dimensions")
    return result


def support(a_vec, u_min, u_max):
    a, lo, hi = _vectors(a_vec, u_min, u_max)
    if any(l > h for l, h in zip(lo, hi)):
        raise ValueError("inverted certified box")
    return sum(max(c*l, c*h) for c, l, h in zip(a, lo, hi))


def verify_kkt(u_nom, u_min, u_max, a_vec, b_rob, witness):
    """Check the supplied primal and dual solution independently of the sweep."""
    x, lo, hi, a, u, ml, mh, w = _vectors(
        u_nom, u_min, u_max, a_vec, witness.u_star, witness.mu_lo, witness.mu_hi,
        witness.qp_weights)
    lam = q(witness.lam)
    slack = dot_q(a, u) - q(b_rob)
    if lam < 0 or slack < 0 or lam * slack:
        raise ValueError("KKT half-space feasibility or complementarity")
    for v, l, h, c, y, p, r, weight in zip(x, lo, hi, a, u, ml, mh, w):
        if weight <= 0 or not l <= y <= h or min(p, r) < 0:
            raise ValueError("KKT weight, box or dual feasibility")
        if weight * (y - v) - lam * c - p + r or p * (y - l) or r * (h - y):
            raise ValueError("KKT stationarity or box complementarity")


def _multiplier(rows, b):
    # Each coordinate contributes slope a^2/w only between its two breakpoints.
    # Sum simultaneous slope changes before advancing to the next interval.
    changes = defaultdict(Fraction)
    psi = Fraction()
    for x, l, h, c, w in rows:
        psi += c * _clip(x, l, h)
        if c:
            start, end = sorted((w * (l - x) / c, w * (h - x) / c))
            if end > 0:
                changes[max(Fraction(), start)] += c*c / w
                changes[end] -= c*c / w
    if psi >= b:
        return Fraction()
    last = slope = Fraction()
    for point in sorted(changes):
        value = psi + slope * (point - last)
        if value >= b:
            return last + (b - psi) / slope
        last, psi = point, value
        slope += changes[point]
    raise ArithmeticError("feasible barrier not reached by breakpoint sweep")


def solve_md_weighted_box_cbf(u_nom, u_min, u_max, a_vec, b_rob, qp_weights, *, barrier_id):
    """Return KKTWitness or a named Farkas witness in O(m log m) operations."""
    x, lo, hi, a, w = _vectors(u_nom, u_min, u_max, a_vec, qp_weights)
    if min(w) <= 0:
        raise ValueError("nonpositive QP weight")
    phi, b = support(a, lo, hi), q(b_rob)
    if phi < b:
        return _farkas(barrier_id, phi, b)
    rows = tuple(zip(x, lo, hi, a, w))
    lam = _multiplier(rows, b)
    u = tuple(_clip(v + lam*c/weight, l, h) for v, l, h, c, weight in rows)
    gradient = tuple(weight*(y-v) - lam*c for y, v, c, weight in zip(u, x, a, w))
    result = KKTWitness(u, lam, tuple(max(Fraction(), g) for g in gradient),
                        tuple(max(Fraction(), -g) for g in gradient), w)
    verify_kkt(x, lo, hi, a, b, result)
    return result


def hold_horizon(timing):
    tau, delay, age, horizon = (q(timing[k]) for k in
        ("tau_min", "delay_max_min", "max_age_min", "tau_eff_max_min"))
    n = timing["max_consecutive_dropouts"]
    if (type(n) is not int or n < 0 or tau <= 0 or not 0 <= delay <= tau
            or age != (n + 1) * tau or horizon != age + delay):
        raise ValueError("inconsistent pre-committed hold horizon")
    return horizon


def compute_robust_margin(spec):
    """Consume the interval budgets for the pre-committed horizon only."""
    cbf, channels = spec["cbf_parameters"], spec["input_channels"]
    if cbf is None or not channels or len(channels) != spec["input_dimension"]:
        raise ValueError("expected an actuated filter")
    timing = spec["sampling_and_timing"]
    extended = hold_horizon(timing) > q(timing["tau_min"])
    lx, dx, loss, delta = (q(cbf[k]) for k in (
        "lipschitz_Lx", "d_x_eff", "nominal_residual_loss_tau_eff_max", "delta_cert"))
    if min(lx, dx, loss, delta) < 0:
        raise ValueError("negative robustness budget")
    for key, effective in (("d_x_m1", dx), ("nominal_residual_loss_m1", loss)):
        if cbf[key] is not None:
            base = q(cbf[key])
            if not 0 <= base <= effective or (base < effective) != extended:
                raise ValueError(f"{key} inconsistent with effective horizon")
    margin = lx * dx + loss + delta
    for ch in channels:
        lu, du = q(ch["lipschitz_Lu"]), q(ch["actuator_bound"])
        if min(lu, du) < 0:
            raise ValueError("negative actuator budget")
        margin += lu * du
    return margin


def check_issf_clearance(cbf):
    gamma, eta, excess = (q(cbf[k]) for k in
        ("gamma", "degraded_margin_eta", "issf_delta_excess_max"))
    if gamma <= 0 or eta <= 0 or not 0 <= excess <= eta:
        raise ValueError("invalid ISSf reserve")
    ceiling = cbf["certified_box_ceiling"]
    if ceiling is not None and q(ceiling) + excess / gamma > q(cbf["safety_envelope_ceiling"]):
        raise ValueError("insufficient ISSf clearance")


def layer1_bound(spec, step_index, *, discretization_error=0):
    """For transient holds evaluate M1's ODE tube at k*tau, never at a reset state."""
    if type(step_index) is not int or step_index < 0:
        raise ValueError("invalid sample index")
    config = spec["residual_monitor_config"]
    mode = config["layer1_bound_mode"]
    delta, noise = q(config["layer1_delta_cert"]), q(config["layer1_noise_margin"])
    error = q(discretization_error)
    if mode == "time_indexed_gronwall":
        cbf = spec["cbf_parameters"]
        t = step_index * q(spec["sampling_and_timing"]["tau_min"])
        ode = gronwall_bound(q(cbf["d0"]), q(cbf["delta_cert"]), q(cbf["field_lipschitz_Lf"]), t)
        sensor = q(cbf["sensor_bound"])
        if ode > delta or error < 0 or sensor + error > noise:
            raise ValueError("sample exceeds declared Gronwall horizon or noise budget")
        return ode + sensor + error
    if mode not in ("time_uniform_iss", "empirical_burnin_constant") or error:
        raise ValueError("expected an ISS or empirical constant bound")
    return delta + noise


def layer1_breach(residual, bound):
    if q(bound) < 0:
        raise ValueError("negative layer-1 bound")
    return abs(q(residual)) > q(bound)


def betting_score(residual, bound, deadband):
    d, band = q(bound), q(deadband)
    if not 0 <= band < d:
        raise ValueError("deadband must be below the current layer-1 bound")
    return min(Fraction(1), max(Fraction(), abs(q(residual)) - band) / (d - band))


def betting_parameters(config):
    mu, grid = q(config["betting_mu0"]), config["betting_rounding_grid_den"]
    if not 0 < mu < 1 or type(grid) is not int or grid < 1:
        raise ValueError("invalid null mean or rounding grid")
    stakes = tuple(q(row["lambda_rat"]) for row in config["betting_grid"])
    weights = tuple(q(row["weight_rat"]) for row in config["betting_grid"])
    if (any(not 0 <= s < 1 / mu for s in stakes)
            or sum(weights) != 1 or min(weights) <= 0):
        raise ValueError("invalid betting mixture")
    return mu, grid, stakes, weights


def betting_step(previous, score, config):
    """Round each component down before mixing, including at the first sample."""
    mu, grid, stakes, weights = betting_parameters(config)
    z, previous = q(score), tuple(map(q, previous))
    if not 0 <= z <= 1 or len(previous) != len(stakes) or min(previous) < 0:
        raise ValueError("invalid score or component wealth")
    current = tuple(Fraction(floor(grid * old * (1 + stake * (z - mu))), grid)
                    for old, stake in zip(previous, stakes))
    return current, dot_q(current, weights)


def cusum_step(previous, residual, kappa):
    old, slack = q(previous), q(kappa)
    if min(old, slack) < 0:
        raise ValueError("negative CUSUM state or slack")
    return max(Fraction(), old + abs(q(residual)) - slack)


@dataclass(frozen=True)
class MonitorSample:
    step_index: int
    residual: Fraction | None
    bound: Fraction | None
    score: Fraction | None
    components: tuple[Fraction, ...]
    wealth: Fraction
    cusum: Fraction
    consecutive_dropouts: int
    stuck_channels: tuple[str, ...]
    triggers: tuple[str, ...]


class ResidualMonitor:
    """One step per sampling instant. The case supplies its open-loop prediction."""

    def __init__(self, spec):
        validate_spec(spec)
        self.spec = deepcopy(spec)
        self.config = self.spec["residual_monitor_config"]
        self.components = (Fraction(1),) * len(self.config["betting_grid"])
        self.wealth, self.cusum = Fraction(1), Fraction()
        self.step_index = self.dropouts = 0
        self._runs = {}

    def step(self, *, readings=None, residual=None, measurement=None, prediction=None,
             discretization_error=0, dropped=False, age_min=None, active=True):
        """A missing packet advances time only. Supply actual age for stale deliveries."""
        timing, cfg = self.spec["sampling_and_timing"], self.config
        count = self.dropouts + 1 if dropped else 0
        age = count * q(timing["tau_min"]) if age_min is None else q(age_min)
        if age < 0:
            raise ValueError("negative telemetry age")
        runs, stuck, triggers = {}, [], []
        bound = score = None
        if dropped:
            if any(v is not None for v in (residual, measurement, prediction, readings)):
                raise ValueError("dropped packet cannot supply a measurement")
        else:
            if residual is None:
                residual = q(measurement) - q(prediction)
            elif measurement is not None or prediction is not None:
                raise ValueError("supply either residual or measurement and prediction")
            residual = q(residual)
            bound = layer1_bound(self.spec, self.step_index, discretization_error=discretization_error)
            if layer1_breach(residual, bound):
                triggers.append("layer1_discrepancy_breach")
            if active:
                for key in cfg["stuck_sensor_active_channels"]:
                    if readings is None or key not in readings:
                        raise ValueError(f"missing active sensor {key}")
                    value = q(readings[key])
                    last, length = self._runs.get(key, (None, 0))
                    length = length + 1 if last == value else 1
                    runs[key] = value, length
                    if length >= cfg["stuck_sensor_window_k"]:
                        stuck.append(key)
            score = betting_score(residual, bound, cfg["betting_deadband"])
            self.components, self.wealth = betting_step(self.components, score, cfg)
            self.cusum = cusum_step(self.cusum, residual, cfg["cusum_slack_kappa"])
        self.dropouts, self._runs = count, runs
        if count > timing["max_consecutive_dropouts"] or age > q(timing["max_age_min"]):
            triggers.append("dropout_or_staleness_exceeded")
        if stuck:
            triggers.append("stuck_sensor_fault")
        if self.wealth >= 1 / q(cfg["betting_alpha_alarm"]):
            triggers.append("layer2_betting_alarm")
        if self.cusum >= q(cfg["cusum_h_alarm"]):
            triggers.append("layer2_cusum_alarm")
        if (1 / q(cfg["betting_alpha_warn"]) <= self.wealth < 1 / q(cfg["betting_alpha_alarm"])
                or q(cfg["cusum_h_warn"]) <= self.cusum < q(cfg["cusum_h_alarm"])):
            triggers.append("layer2_drift_warning")
        sample = MonitorSample(self.step_index, residual, bound, score, self.components,
                               self.wealth, self.cusum, count, tuple(stuck), tuple(triggers))
        self.step_index += 1
        return sample


class Mode(StrEnum):
    Nominal = "Nominal"
    Filtered = "Filtered"
    Degraded = "Degraded"
    Fallback = "Fallback"


PRECEDENCE = (
    "safety_envelope_breach", "domain_box_exit", "layer1_discrepancy_breach",
    "filter_box_infeasible", "dropout_or_staleness_exceeded", "stuck_sensor_fault",
    "layer2_betting_alarm", "layer2_cusum_alarm", "layer2_drift_warning",
    "cbf_filter_intervention",
)
REJECTIONS = frozenset(("safety_envelope_breach", "layer1_discrepancy_breach"))


def hard_trigger(trigger, config):
    return trigger in PRECEDENCE[:7] or (
        trigger == "layer2_cusum_alarm" and config["cusum_triggers_hard_fallback"])


@dataclass(frozen=True)
class Decision:
    previous_mode: Mode
    mode: Mode
    clean_dwell_count: int
    active_triggers: tuple[str, ...]
    u_applied: tuple[Fraction, ...] | None
    fallback_action: str | None
    b_active: Fraction | None = None
    witness: KKTWitness | dict | None = None

    @property
    def primary_trigger(self):
        return self.active_triggers[0] if self.active_triggers else None

    @property
    def latch_engaged(self):
        return self.mode == Mode.Fallback and self.previous_mode != Mode.Fallback


class RTAAutomaton:
    """Use vectors even in 1-D. Supply a pre-tightened b_rob or the nominal RHS."""

    def __init__(self, spec):
        validate_spec(spec)
        self._policy = deepcopy(spec["rta_policy"])
        self._config = deepcopy(spec["residual_monitor_config"])
        self._cbf = deepcopy(spec["cbf_parameters"])
        channels = spec["input_channels"]
        self._lo, self._hi, self._weights = (
            tuple(q(ch[k]) for ch in channels)
            for k in ("certified_u_min", "certified_u_max", "qp_weight"))
        self.margin = compute_robust_margin(spec) if channels else None
        self._mode = Mode.Nominal
        self._dwell = 0
        self._held = None

    @property
    def mode(self):
        return self._mode

    @property
    def latched(self):
        return self.mode == Mode.Fallback

    @property
    def clean_dwell_count(self):
        return self._dwell

    def _solve(self, x, a, b, barrier):
        if len(x) == 1:
            result = solve_1d_box_cbf(x[0], self._lo[0], self._hi[0], a[0], b, barrier_id=barrier)
            if not isinstance(result, dict):
                return (result,), None
        else:
            result = solve_md_weighted_box_cbf(x, self._lo, self._hi, a, b, self._weights,
                                               barrier_id=barrier)
            if isinstance(result, KKTWitness):
                return result.u_star, result
        return None, dict(result, a_vec=a)

    def _fallback(self, triggers=(), b=None, witness=None):
        previous = self.mode
        self._mode, self._dwell, self._held = Mode.Fallback, 0, None
        return Decision(previous, self.mode, 0, triggers, None, self._policy["fallback_action"],
                        b, witness)

    def step(self, u_nom=(), a_vec=(), b_rob=None, *, b_nom=None, barrier_id=None,
             monitor=None, triggers=(), state_value=None, domain_box_exit=False):
        """Pass other state/tube guards via domain_box_exit, including concentration.
        A tolerated dropout holds the previous certified command without advancing dwell.
        """
        if self.latched:
            return self._fallback()
        active = set(triggers)
        if monitor is not None:
            active.update(monitor.triggers)
        if active.difference(PRECEDENCE) or active.intersection(
                {"filter_box_infeasible", "cbf_filter_intervention"}):
            raise ValueError("unknown trigger or externally supplied filter result")
        if domain_box_exit:
            active.add("domain_box_exit")
        if state_value is not None:
            if not self._cbf:
                raise ValueError("monitor-only ceiling is an external safety_envelope_breach guard")
            value = q(state_value)
            if value >= q(self._cbf["safety_envelope_ceiling"]):
                active.add("safety_envelope_breach")
            low, high = self._cbf["certified_box_floor"], self._cbf["certified_box_ceiling"]
            if (low is not None and value < q(low)) or (high is not None and value > q(high)):
                active.add("domain_box_exit")

        previous = self.mode
        ordered = tuple(sorted(active, key=PRECEDENCE.index))
        hard = any(hard_trigger(t, self._config) for t in ordered)
        if monitor is not None and monitor.consecutive_dropouts:
            if hard:
                return self._fallback(ordered)
            if self._cbf and self._held is None:
                raise ValueError("no certified command to hold")
            self._dwell = 0
            return Decision(previous, previous, 0, ordered, self._held, None)
        if hard and b_rob is None and b_nom is None:
            return self._fallback(ordered)

        warning = "layer2_drift_warning" in active or (
            "layer2_cusum_alarm" in active and not self._config["cusum_triggers_hard_fallback"])
        command = witness = b = None
        interior = True
        if self._cbf:
            x, a = tuple(map(q, u_nom)), tuple(map(q, a_vec))
            if len(x) != len(self._lo) or len(a) != len(x) or (b_rob is None) == (b_nom is None):
                raise ValueError("expected one RHS and matching control and barrier dimensions")
            standard = q(b_rob) if b_rob is not None else q(b_nom) + self.margin
            slack = dot_q(a, x) - standard
            interior = slack >= q(self._policy["hysteresis_margin_eta"])
            # Check the active reserve before any transition out of Degraded.
            b = standard
            if warning or previous == Mode.Degraded:
                b += q(self._cbf["degraded_margin_eta"])
            if barrier_id is None:
                barrier_id = "safety_envelope"
            command, witness = self._solve(x, a, b, barrier_id)
            if command is None:
                active.add("filter_box_infeasible")
            elif command != x:
                active.add("cbf_filter_intervention")
                if previous == Mode.Degraded and not warning and not hard:
                    # The new Filtered command uses the standard barrier.
                    b = standard
                    command, witness = self._solve(x, a, b, barrier_id)
        elif u_nom or a_vec or b_rob is not None or b_nom is not None:
            raise ValueError("monitor-only specs do not accept a control problem")

        ordered = tuple(sorted(active, key=PRECEDENCE.index))
        if hard or "filter_box_infeasible" in active:
            return self._fallback(ordered, b, witness)
        dwell = self._dwell + 1 if not active and interior and previous != Mode.Nominal else 0
        if warning:
            mode = Mode.Degraded
        elif "cbf_filter_intervention" in active:
            mode = Mode.Filtered
        elif dwell >= self._policy["dwell_steps_k"]:
            mode = Mode.Nominal
        else:
            mode = previous
        self._mode, self._dwell, self._held = mode, dwell, command
        return Decision(previous, mode, dwell, ordered, command, None, b, witness)


def validate_spec(spec):
    """Check the exact monitor and filter budgets independent of data provenance."""
    if spec.get("schema") != "safety_filter_spec@1":
        raise ValueError("expected safety_filter_spec@1")
    validate_contract(spec)
    channels, cbf = spec["input_channels"], spec["cbf_parameters"]
    if (len(channels) != spec["input_dimension"] or len({ch["channel_id"] for ch in channels}) != len(channels)
            or (not channels) != (cbf is None)):
        raise ValueError("invalid channel dimension, identity or CBF presence")
    for ch in channels:
        if (not q(ch["u_min"]) <= q(ch["certified_u_min"]) <= q(ch["certified_u_max"]) <= q(ch["u_max"])
                or q(ch["qp_weight"]) <= 0):
            raise ValueError("invalid certified actuator box or weight")
    cfg = spec["residual_monitor_config"]
    unit = cfg["layer1_unit"]
    horizon = hold_horizon(spec["sampling_and_timing"])
    if cbf is not None:
        compute_robust_margin(spec)
        check_issf_clearance(cbf)
        if (q(cbf["gamma"]) * horizon > 1 or min(q(cbf["sensor_bound"]), q(cbf["d0"])) < 0
                or cbf["delta_unit"] not in (unit, unit + "/min")
                or cbf["state_unit"] != unit or cbf["ceiling_unit"] != unit):
            raise ValueError("invalid CBF rate, uncertainty or unit")
        lo, hi = cbf["certified_box_floor"], cbf["certified_box_ceiling"]
        if lo is not None and hi is not None and q(lo) > q(hi):
            raise ValueError("inverted domain box")
    mode, basis = cfg["layer1_bound_mode"], cfg["layer1_bound_basis"]
    delta, noise, band = (q(cfg[k]) for k in ("layer1_delta_cert", "layer1_noise_margin", "betting_deadband"))
    if min(delta, noise) < 0 or not 0 <= band < delta + noise:
        raise ValueError("invalid layer-1 tolerance or deadband")
    if mode in ("time_indexed_gronwall", "time_uniform_iss"):
        if not cbf:
            raise ValueError("missing dynamics budget")
        expected = "m1_hard_bound" if mode == "time_indexed_gronwall" else "iss_lyapunov_hard_bound"
        if basis != expected:
            raise ValueError("inconsistent bound basis")
        sensor = q(cbf["sensor_bound"])
        if noise < sensor or (mode == "time_uniform_iss" and delta <= 0):
            raise ValueError("invalid CSTR sensor or ISS budget")
        if mode == "time_indexed_gronwall" and (delta < q(cbf["d0"]) or band >= q(cbf["d0"]) + sensor):
            raise ValueError("inconsistent initial Gronwall bound")
    elif ((mode, basis) != ("empirical_burnin_constant", "empirical_burnin_baseline")
          or cbf and delta != q(cbf["delta_cert"])):
        raise ValueError("inconsistent empirical baseline")
    betting_parameters(cfg)
    if (not 0 < q(cfg["betting_alpha_alarm"]) < q(cfg["betting_alpha_warn"]) < 1
            or q(cfg["cusum_slack_kappa"]) < 0
            or not 0 < q(cfg["cusum_h_warn"]) < q(cfg["cusum_h_alarm"])):
        raise ValueError("inconsistent betting or CUSUM thresholds")
    if q(spec["rta_policy"]["hysteresis_margin_eta"]) <= 0:
        raise ValueError("nonpositive hysteresis")


def run_safety_monitor(spec, samples):
    """Replay ordered (measurement kwargs, control kwargs) pairs without actuation."""
    monitor, supervisor = ResidualMonitor(spec), RTAAutomaton(spec)
    for measurement, control in samples:
        if supervisor.latched:
            yield None, supervisor.step()
        else:
            sample = monitor.step(**measurement)
            yield sample, supervisor.step(monitor=sample, **control)
