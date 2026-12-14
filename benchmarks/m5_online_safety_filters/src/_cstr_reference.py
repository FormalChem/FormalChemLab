"""Local CSTR kinetics constants and ReactorReference loader for Case 5A (data-only upstream links)."""

import json
import math
from fractions import Fraction as Q
from functools import cache
from pathlib import Path

from formalchemlab.core.intervals import Interval as I, outward_round
from formalchemlab.core.transcendentals import exp_interval
from formalchemlab.engines.protocols import reactor_thermal as ag

REPO = Path(__file__).resolve().parents[3]
M1_MANIFEST_PATH = REPO / "benchmarks/m1_uncertainty/data/manifest_c.json"
AUDIT_PATH = "benchmarks/m1_uncertainty/reports/target_c_audit.json"
HENSON = "exothermic_cstr_henson_seborg"
FORMAL = "cstr_example_formalcontrol"

MANIFEST = json.loads(M1_MANIFEST_PATH.read_text())
SPEC = MANIFEST["benchmark_assumptions"]
NOM = {key: Q(value) for key, value in MANIFEST["nominal"].items()}
WIDTH = {key: Q(value) for key, value in MANIFEST["assumed_relative_half_widths"].items()}
D, CIN, TIN = (NOM[key] for key in ("D", "c_in", "T_in"))
A, E, H, U = (NOM[key] for key in ("A0", "Ea_over_R", "H_coeff", "U_cool"))
SENSOR = Q(SPEC["sensor_bound_K"])
TAU, GAMMA, TMAX = Q(SPEC["sampling_period_min"]), Q(SPEC["gamma_per_min"]), Q(365)
LOCAL = tuple(I(*iv) for iv in SPEC["single_hold_box"])
POINT = I.point
GRID = 10**8


def reactor_reference():
    """Return the CSTR ReactorReference; drift is guarded at runtime by target_c_budget() and check_ag_payload()."""
    return ag.ReactorReference(
        (REPO / AUDIT_PATH).read_bytes(), AUDIT_PATH, HENSON, 365, FORMAL,
        ag.RatBox2(("1/10", 1), (300, 360)), (285, 295), 290,
    )


def upper(value):
    return Q(math.ceil(value * GRID), GRID)


@cache
def exponential(arg):
    return outward_round(exp_interval(arg)[0], 10**26)


def parameters(scale):
    return {key: value * (1 + I(-1, 1) * WIDTH.get(key, 0) * scale)
            for key, value in NOM.items()}


def field(c, t, u, p):
    rate = p["A0"] * exponential(-p["Ea_over_R"] / t) * c
    return (D * (CIN - c) - rate,
            D * (TIN - t) + p["H_coeff"] * rate - p["U_cool"] * (t - u))


def jacobian_rows(c, t):
    if not 0 < t.lo <= t.hi < E / 2:
        raise ValueError("outside the monotone derivative range")
    k = A * exponential(-E / t)
    dk = I(k.lo * E / t.lo**2, k.hi * E / t.hi**2)
    return ((-D - k, -H * c * dk), (k, H * c * dk - D - U))


def residual(c, t, u, p):
    return GAMMA * (TMAX - t) - field(c, t, u, p)[1]


def rk4_step(z, dt, u, kinetics):
    a, e, h, cooling = kinetics

    def rhs(state):
        c, t = state
        rate = a * math.exp(-e / t) * c
        return (float(D) * (float(CIN) - c) - rate,
                float(D) * (float(TIN) - t) + h * rate - cooling * (t - u))

    def step(k, fraction):
        return tuple(x + dt * fraction * v for x, v in zip(z, k))

    k1 = rhs(z)
    k2 = rhs(step(k1, 0.5))
    k3 = rhs(step(k2, 0.5))
    k4 = rhs(step(k3, 1))
    return tuple(x + dt * (a1 + 2 * a2 + 2 * a3 + a4) / 6
                 for x, a1, a2, a3, a4 in zip(z, k1, k2, k3, k4))
