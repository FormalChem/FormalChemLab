"""Exact open-loop residual checks, sequential detectors and telemetry watchdogs."""

from copy import deepcopy
from dataclasses import dataclass
from fractions import Fraction
from math import floor

from . import dot_q, gronwall_bound, to_rat as q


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
        from .contracts_m5 import validate_spec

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
