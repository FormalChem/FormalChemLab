"""Simplex supervisor with an absorbing fallback and exact hysteresis."""

from copy import deepcopy
from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction

from . import dot_q, to_rat as q
from .safety_filter import KKTWitness, compute_robust_margin, solve_1d_box_cbf, solve_md_weighted_box_cbf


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
        from .contracts_m5 import validate_spec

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
                barrier_id = "thermal_runaway_365K" if self._cbf["state_unit"] == "K" else "voltage_ceiling"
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
