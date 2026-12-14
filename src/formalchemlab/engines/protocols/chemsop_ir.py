"""Pure exact-rational small-step semantics for ChemSOP-IR."""

from copy import deepcopy
from dataclasses import dataclass, field, fields
from fractions import Fraction
from typing import get_args

from formalchemlab.engines.guardrails import check_stoichiometry_charge
from formalchemlab.core.rationals import canonical_rat as rat_to_obj, parse_rat as to_rat
from .reactor_thermal import PRECEDENCE, phase_violations
from .rulebase import Rulebase

P_atm = Fraction(4053, 40)
R_gas_mL = Fraction(415723, 50)


class _Typed:
    def __post_init__(self):
        for f in fields(self):
            val = getattr(self, f.name)
            if f.type is Fraction:
                object.__setattr__(self, f.name, to_rat(val))
            if f.type is bool and type(val) is not bool:
                raise ValueError(f"expected Boolean {f.name}")
            if f.type is str and (not isinstance(val, str) or not val):
                raise ValueError(f"expected nonempty {f.name}")


@dataclass(frozen=True)
class VesselCap(_Typed):
    max_volume_mL: Fraction
    t_min_K: Fraction
    t_max_K: Fraction
    p_max_kPa: Fraction
    u_min_K: Fraction
    u_max_K: Fraction
    has_vent: bool
    has_jacket: bool
    has_inert_purge: bool

    def __post_init__(self):
        super().__post_init__()
        if (min(self.max_volume_mL, self.p_max_kPa) <= 0 or not 0 < self.t_min_K <= self.t_max_K
                or self.has_jacket and not 0 < self.u_min_K <= self.u_max_K):
            raise ValueError("invalid vessel capability")


@dataclass
class VesselState(_Typed):
    vol_mL: Fraction = Fraction()
    temp_K: Fraction = Fraction(5963, 20)
    pressure_kPa: Fraction = P_atm
    n_gas_mol: Fraction = Fraction()
    atm: str = "Air"
    vented: bool = False
    jacket_on: bool = False
    tc_K: Fraction | None = None
    contents: dict[str, Fraction] = field(default_factory=dict)
    taint: set = field(default_factory=set)
    phase_id: str | None = None
    vented_gas_mol: Fraction = Fraction()
    vented_moles: dict[str, Fraction] = field(default_factory=dict)
    elapsed_min: Fraction = Fraction()
    phase_index: int = -1

    def __post_init__(self):
        super().__post_init__()
        if self.tc_K is not None:
            self.tc_K = to_rat(self.tc_K)
        self.contents = {key: to_rat(value) for key, value in self.contents.items() if value != 0}
        self.vented_moles = {key: to_rat(value) for key, value in self.vented_moles.items()}
        self.taint = set(self.taint)


@dataclass(frozen=True)
class Environment:
    caps: dict[str, VesselCap]
    rules: Rulebase
    max_quench_rate_mL_per_min: Fraction | None = None
    plan: dict | None = None
    wash_reagent: str | None = None

    def __post_init__(self):
        if self.max_quench_rate_mL_per_min is not None:
            object.__setattr__(self, "max_quench_rate_mL_per_min", to_rat(self.max_quench_rate_mL_per_min))


@dataclass(frozen=True)
class Purge(_Typed):
    v: str
    atm: str


@dataclass(frozen=True)
class SetVent(_Typed):
    v: str
    open: bool


@dataclass(frozen=True)
class EnableJacket(_Typed):
    v: str
    Tc_K: Fraction


@dataclass(frozen=True)
class Add(_Typed):
    v: str
    r: str
    vol_mL: Fraction
    rate: Fraction


@dataclass(frozen=True)
class ControlledQuench(Add):
    T_ceil_K: Fraction
    delta_T_rise_K: Fraction
    evolves_gas: bool
    delta_n_gas_mol: Fraction
    order: str | None = None
    phase_id: str | None = None


@dataclass(frozen=True)
class Transfer(_Typed):
    src: str
    dst: str
    vol_mL: Fraction


@dataclass(frozen=True)
class HeatChill(_Typed):
    v: str
    target_T_K: Fraction
    dur_min: Fraction


@dataclass(frozen=True)
class Stir(_Typed):
    v: str
    dur_min: Fraction


@dataclass(frozen=True)
class Evaporate(_Typed):
    v: str
    removed_vol_mL: Fraction
    target_T_K: Fraction


@dataclass(frozen=True)
class Separate(_Typed):
    src: str
    dst_org: str
    dst_aq: str
    split_vol_mL: Fraction


@dataclass(frozen=True)
class Filter(_Typed):
    src: str
    dst_filtrate: str
    dst_cake: str
    wash_vol_mL: Fraction
    wash_r: str | None = None


@dataclass(frozen=True)
class CleanVessel(_Typed):
    v: str
    wash_r: str
    vol_mL: Fraction


@dataclass(frozen=True)
class React(_Typed):
    v: str
    stoich_nu: dict[str, int]
    extent_mol: Fraction
    heat_release_K_per_mol: Fraction
    evolves_gas: bool
    delta_n_gas_mol: Fraction


@dataclass(frozen=True)
class EnterControlPhase(_Typed):
    v: str
    phase_spec: dict | str


Operation = (Purge | SetVent | EnableJacket | Add | ControlledQuench | Transfer | HeatChill |
             Stir | Evaporate | Separate | Filter | CleanVessel | React | EnterControlPhase)


@dataclass(frozen=True)
class StepFailure:
    violated_invariants: list[str]
    counterexample_witness: dict

    @property
    def invariant_code(self):
        return self.violated_invariants[0]


@dataclass(frozen=True)
class TraceResult:
    verdict: str
    first_failing_step: int | None
    violated_invariants: list[str]
    counterexample_witness: dict | None
    trace: list[dict[str, VesselState]]

    @property
    def final_state(self):
        return self.trace[-1]


def initial_state(env, temp_K=Fraction(5963, 20), *, vented=False):
    result = {}
    for name, cap in env.caps.items():
        s = VesselState(temp_K=temp_K, vented=vented and cap.has_vent)
        s.n_gas_mol = P_atm * cap.max_volume_mL / (R_gas_mL * s.temp_K)
        if env.plan:
            s.phase_id = env.plan["phases"][0]["phase_id"]
        result[name] = s
    return result


def _accumulate(inventory, key, amount):
    inventory[key] = inventory.get(key, Fraction()) + amount
    if not inventory[key]:
        del inventory[key]


def _totals(states):
    volume, inventory = Fraction(), {}
    for s in states.values():
        volume += s.vol_mL
        for r, n in s.contents.items():
            _accumulate(inventory, r, n)
    return volume, inventory


def _groups(rules, inventory):
    return {g for r, n in inventory.items() if n > 0 for g in rules.reagent(r).rg}


def _boiling(rules, s):
    return any(r.bp_K is None or s.temp_K >= r.bp_K
               for key, n in s.contents.items() if n > 0 for r in (rules.reagent(key),))


def _validate_initial(env, states):
    if not states or states.keys() != env.caps.keys():
        raise ValueError("initial hardware mismatch")
    for v, s in states.items():
        cap = env.caps[v]
        head = cap.max_volume_mL - s.vol_mL
        if (s.atm == "Inert" and not cap.has_inert_purge
                or s.atm != "Inert" and any(env.rules.reagent(k).air_sens for k in s.contents)
                or not 0 <= s.vol_mL <= cap.max_volume_mL or not cap.t_min_K <= s.temp_K <= cap.t_max_K
                or not 0 < s.pressure_kPa <= cap.p_max_kPa or s.atm not in ("Air", "Inert")
                or s.vented and (not cap.has_vent or s.pressure_kPa != P_atm)
                or not s.vented and (head <= 0 or _boiling(env.rules, s))
                or s.n_gas_mol * R_gas_mL * s.temp_K != s.pressure_kPa * head
                or s.jacket_on and (not cap.has_jacket or s.tc_K is None or not cap.u_min_K <= s.tc_K <= cap.u_max_K)
                or any(to_rat(n) < 0 for n in s.contents.values())
                or not _groups(env.rules, s.contents) <= s.taint):
            raise ValueError(f"invalid initial state for {v}")


class _Step:
    """A private candidate state. Only a successful check publishes the update."""

    def __init__(self, env, states, op):
        self.env, self.before, self.op = env, states, op
        self.rules = env.rules
        self.states = deepcopy(states)
        self.v = op.src if isinstance(op, (Transfer, Separate, Filter)) else op.v
        self.s = self.states[self.v]
        self.cap = env.caps[self.v]
        self.errors = {}
        self.evolved = Fraction()
        self.boundary = {}
        self.boundary_volume = Fraction()
        self.phase = None

    def fail(self, code, vessel=None, **facts):
        self.errors.setdefault(code, (vessel or self.v, facts))

    def result(self, index):
        if not self.errors:
            return self.states
        codes = [c for c in PRECEDENCE if c in self.errors]
        first = codes[0]
        v, facts = self.errors[first]
        phase = None
        if first in PRECEDENCE[14:]:
            phase = self.phase or self.states[v].phase_id
        nums, symbols = {}, {}
        for key, value in facts.items():
            if isinstance(value, Fraction) or type(value) is int:
                nums[key] = rat_to_obj(value)
            else:
                symbols[key] = str(value)
        witness = dict(step_index=index, op_kind=type(self.op).__name__, vessel_id=v, phase_id=phase,
                       invariant_code=first, summary=first.replace("_", " "),
                       rational_witnesses=nums, symbolic_witnesses=symbols)
        return StepFailure(codes, witness)

    def guard(self, v, key, *, wash=False, quench=False):
        s, r = self.states[v], self.rules.reagent(key)
        resident = _groups(self.rules, s.contents)
        if r.air_sens and s.atm != "Inert":
            self.fail("atmosphere_not_inert", v, reagent=key, atm=s.atm)
        if not wash and (r.protic or r.phase_tag == "aq") and any(
            self.rules.reagent(k).water_sens for k in s.contents
        ):
            self.fail("moisture_contamination", v, reagent=key, contents=sorted(s.contents))
        if r.water_sens and (self.rules.protic_groups & s.taint or any(
            self.rules.reagent(k).protic or self.rules.reagent(k).phase_tag == "aq" for k in s.contents
        )):
            self.fail("moisture_contamination", v, reagent=key, taint=sorted(s.taint, key=str))
        permitted = False
        for a in sorted(r.rg, key=str):
            for b in sorted(resident | s.taint, key=str):
                pair = dict(incoming=a, resident=b, reagent=key)
                if not s.vented and self.rules.gas_evolving_pair(a, b):
                    self.fail("unvented_gas_evolution", v, **pair)
                if not self.rules.incompatible_pair(a, b):
                    continue
                direction = self.rules.quench_rule(a, b)
                if quench and (direction or self.rules.quench_rule(b, a)):
                    if direction and self.op.order in (None, direction):
                        permitted = True
                    else:
                        self.fail("unsafe_quench_guard", v, **pair)
                elif wash:
                    self.fail("incompatible_wash_solvent", v, **pair)
                elif b in resident:
                    self.fail("pairwise_incompatibility", v, **pair)
                else:
                    self.fail("transitive_taint_incompatibility", v, **pair)
        if quench and not permitted:
            self.fail("unsafe_quench_guard", v, reagent=key, reason="undeclared quench direction")

    def receive(self, v, inventory, volume):
        s = self.states[v]
        for key in sorted(inventory):
            if inventory[key] > 0:
                self.guard(v, key)
        s.vol_mL += volume
        for key, n in inventory.items():
            _accumulate(s.contents, key, n)
        s.taint.update(_groups(self.rules, inventory))

    def gas(self):
        op = self.op
        if op.delta_n_gas_mol < 0:
            self.fail("mass_transfer_mismatch", gas=op.delta_n_gas_mol)
        if (op.evolves_gas or op.delta_n_gas_mol > 0) and not self.s.vented:
            self.fail("unvented_gas_evolution", gas=op.delta_n_gas_mol)
        self.evolved = op.delta_n_gas_mol

    def add(self):
        op, s = self.op, self.s
        mediated = isinstance(op, ControlledQuench)
        self.guard(self.v, op.r, quench=mediated)
        if op.vol_mL <= 0 or op.rate <= 0:
            self.fail("negative_inventory", volume=op.vol_mL, rate=op.rate)
        else:
            s.elapsed_min += op.vol_mL / op.rate
        if mediated:
            self.gas()
            s.temp_K += op.delta_T_rise_K
            limit = self.env.max_quench_rate_mL_per_min
            if op.delta_T_rise_K < 0:
                self.fail("mass_transfer_mismatch", rise=op.delta_T_rise_K)
            if (not s.vented or not s.jacket_on or limit is None or op.rate > limit
                    or op.delta_T_rise_K < 0 or s.temp_K > op.T_ceil_K):
                self.fail("unsafe_quench_guard", rate=op.rate, limit=limit, temp=s.temp_K,
                          ceiling=op.T_ceil_K, jacket=s.jacket_on, vented=s.vented)
            self.enter_quench()
        r = self.rules.reagent(op.r)
        s.vol_mL += op.vol_mL
        _accumulate(s.contents, op.r, r.moles(op.vol_mL))
        s.taint.update(r.rg)

    def react(self):
        op, s = self.op, self.s
        self.gas()
        nu = op.stoich_nu
        reagents = [self.rules.reagent(k) for k in nu]
        if (not nu or any(type(n) is not int for n in nu.values())
                or not any(nu.values()) or any(not r.elements for r in reagents)):
            self.fail("stoichiometry_imbalance", reason="missing composition or invalid coefficients")
            return
        labels = sorted(set().union(*(r.elements for r in reagents)))
        matrix = [[r.elements.get(el, 0) for r in reagents] for el in labels]
        matrix.append([r.charge for r in reagents])
        result = check_stoichiometry_charge(matrix, list(nu.values()), labels + ["charge"])
        if result["violation_witness"]:
            _, el, residual = result["violation_witness"]
            self.fail("stoichiometry_imbalance", component=el, residual=residual)
        if op.heat_release_K_per_mol < 0:
            self.fail("mass_transfer_mismatch", heat=op.heat_release_K_per_mol)
        if op.extent_mol <= 0:
            self.fail("negative_inventory", extent=op.extent_mol, heat=op.heat_release_K_per_mol)
        for key, coeff in nu.items():
            _accumulate(s.contents, key, coeff * op.extent_mol)
        s.taint.update(_groups(self.rules, s.contents))
        s.temp_K += op.extent_mol * op.heat_release_K_per_mol

    def transfer(self):
        op, s = self.op, self.s
        if op.src == op.dst:
            self.fail("mass_transfer_mismatch", destination=op.dst)
            return
        if not 0 < op.vol_mL <= s.vol_mL:
            self.fail("negative_inventory", available=s.vol_mL, requested=op.vol_mL)
            if self.states[op.dst].vol_mL + op.vol_mL > self.env.caps[op.dst].max_volume_mL:
                self.fail("vessel_overfill", op.dst, requested=op.vol_mL)
            return
        moved = {k: n * op.vol_mL / s.vol_mL for k, n in s.contents.items()}
        for k, n in moved.items():
            _accumulate(s.contents, k, -n)
        s.vol_mL -= op.vol_mL
        self.receive(op.dst, moved, op.vol_mL)

    def partition(self):
        op, s = self.op, self.s
        separate = isinstance(op, Separate)
        tag = "aq" if separate else "solid"
        left, right = (op.dst_org, op.dst_aq) if separate else (op.dst_filtrate, op.dst_cake)
        a, b = {}, {}
        for key, n in s.contents.items():
            phase = self.rules.reagent(key).phase_tag
            if separate and phase == "solid" and n:
                self.fail("mass_transfer_mismatch", solid=key)
            (b if phase == tag else a)[key] = n
        volume = sum((self.rules.reagent(k).volume(n) for k, n in b.items()), Fraction())
        if len({op.src, left, right}) != 3 or volume > s.vol_mL or (separate and (
            not 0 < volume < s.vol_mL or volume != op.split_vol_mL
        )):
            self.fail("mass_transfer_mismatch", partition=volume, available=s.vol_mL)
            return
        if not separate and op.wash_vol_mL < 0:
            self.fail("negative_inventory", wash_volume=op.wash_vol_mL)
            return
        if not separate and op.wash_vol_mL:
            wash = op.wash_r or self.env.wash_reagent
            if not wash or self.rules.reagent(wash).phase_tag == "solid":
                self.fail("mass_transfer_mismatch", wash_volume=op.wash_vol_mL)
                return
            self.guard(op.src, wash, wash=True)
            self.boundary_volume = op.wash_vol_mL
            self.boundary[wash] = self.rules.reagent(wash).moles(self.boundary_volume)
            _accumulate(a, wash, self.boundary[wash])
        rest = s.vol_mL - volume
        s.vol_mL, s.contents = Fraction(), {}
        self.receive(left, a, rest + self.boundary_volume)
        self.receive(right, b, volume)

    def evaporate(self):
        op, s = self.op, self.s
        s.temp_K = op.target_T_K
        if not s.vented:
            self.fail("unvented_gas_evolution", vented=s.vented)
        volatile = {k: n for k, n in s.contents.items() if self.rules.reagent(k).phase_tag == "volatile"}
        available = sum((self.rules.reagent(k).volume(n) for k, n in volatile.items()), Fraction())
        if not 0 < op.removed_vol_mL <= available:
            self.fail("mass_transfer_mismatch", requested=op.removed_vol_mL, volatile=available)
            return
        self.boundary_volume = -op.removed_vol_mL
        s.vol_mL -= op.removed_vol_mL
        for k, n in volatile.items():
            escaped = n * op.removed_vol_mL / available
            self.boundary[k] = -escaped
            _accumulate(s.vented_moles, k, escaped)
            _accumulate(s.contents, k, -escaped)

    def clean(self):
        s, op = self.s, self.op
        if op.vol_mL <= 0:
            self.fail("negative_inventory", wash_volume=op.vol_mL)
        if op.vol_mL > self.cap.max_volume_mL:
            self.fail("vessel_overfill", wash_volume=op.vol_mL, capacity=self.cap.max_volume_mL)
        if s.vol_mL or s.contents:
            self.fail("mass_transfer_mismatch", undrained_volume=s.vol_mL)
        self.guard(self.v, op.wash_r, wash=True)
        if not self.errors:
            s.taint = set(self.rules.reagent(op.wash_r).rg)

    def enter_quench(self):
        if self.env.plan:
            index = self.s.phase_index + 1
            phases = self.env.plan["phases"]
            if index < len(phases) and phases[index]["phase_kind"] == "controlled_quench":
                self.enter(self.op.phase_id or phases[index])
                return
        if self.op.phase_id is not None and self.op.phase_id != self.s.phase_id:
            self.phase = self.op.phase_id
            self.fail("phase_box_chaining_violation", received=self.phase)

    def enter(self, requested):
        plan, s = self.env.plan, self.s
        self.phase = requested["phase_id"] if isinstance(requested, dict) else requested
        i = s.phase_index + 1
        if not plan or i >= len(plan["phases"]):
            self.fail("phase_box_chaining_violation", reason="missing schedule or extra transition")
            return
        p = plan["phases"][i]
        previous_id = plan["phases"][max(0, i - 1)]["phase_id"]
        if (s.phase_id != previous_id or self.phase != p["phase_id"]
                or isinstance(requested, dict) and requested != p):
            self.fail("phase_box_chaining_violation", expected=p["phase_id"], received=self.phase)
            return
        for code in phase_violations(plan, i):
            facts = dict(phase=p["phase_id"], start=to_rat(p["t_start_min"]), end=to_rat(p["t_end_min"]))
            if code == "cbf_ag_margin_violation":
                facts.update({k: to_rat(val) for k, val in plan["cbf_budget"].items()})
            elif code == "stoessel_criticality_violation":
                facts.update({k: to_rat(val) for k, val in plan["stoessel"].items() if isinstance(val, dict)})
            else:
                facts["phase_spec"] = p
            self.fail(code, **facts)
        if p["vented_required"] and not s.vented:
            self.fail("unvented_gas_evolution", phase=self.phase)
        if p["jacket_setpoint_K"] is not None:
            tc = to_rat(p["jacket_setpoint_K"])
            if not self.cap.has_jacket or not self.cap.u_min_K <= tc <= self.cap.u_max_K:
                self.fail("actuator_saturation_violation", tc=tc)
            if s.jacket_on:
                s.tc_K = tc
        s.phase_index, s.phase_id = i, self.phase

    def apply(self):
        op, s = self.op, self.s
        if isinstance(op, Purge):
            if op.atm not in ("Air", "Inert") or op.atm == "Inert" and not self.cap.has_inert_purge:
                self.fail("atmosphere_not_inert", requested=op.atm)
            s.atm = op.atm
        elif isinstance(op, SetVent):
            if op.open and not self.cap.has_vent:
                self.fail("pressure_limit_violation", reason="no vent")
            s.vented = op.open
        elif isinstance(op, EnableJacket):
            if not self.cap.has_jacket or not self.cap.u_min_K <= op.Tc_K <= self.cap.u_max_K:
                self.fail("actuator_saturation_violation", tc=op.Tc_K, lo=self.cap.u_min_K, hi=self.cap.u_max_K)
            s.jacket_on, s.tc_K = True, op.Tc_K
        elif isinstance(op, Add):
            self.add()
        elif isinstance(op, React):
            self.react()
        elif isinstance(op, Transfer):
            self.transfer()
        elif isinstance(op, (Separate, Filter)):
            self.partition()
        elif isinstance(op, Evaporate):
            self.evaporate()
        elif isinstance(op, CleanVessel):
            self.clean()
        elif isinstance(op, (HeatChill, Stir)):
            if op.dur_min <= 0:
                self.fail("mass_transfer_mismatch", duration=op.dur_min)
            if isinstance(op, HeatChill):
                s.temp_K = op.target_T_K
            s.elapsed_min += op.dur_min
        elif isinstance(op, EnterControlPhase):
            self.enter(op.phase_spec)
        else:
            raise ValueError("unsupported operation")

    def finish(self):
        if isinstance(self.op, (Transfer, Separate, Filter, Evaporate)):
            vol, inventory = _totals(self.before)
            for key, n in self.boundary.items():
                _accumulate(inventory, key, n)
            if _totals(self.states) != (vol + self.boundary_volume, inventory):
                self.fail("mass_transfer_mismatch", original_volume=vol)
        for v in sorted(self.states):
            s, old, cap = self.states[v], self.before[v], self.env.caps[v]
            head = cap.max_volume_mL - s.vol_mL
            if head < 0:
                self.fail("vessel_overfill", v, volume=s.vol_mL, capacity=cap.max_volume_mL)
            if s.vol_mL < 0 or any(n < 0 for n in s.contents.values()):
                self.fail("negative_inventory", v, volume=s.vol_mL, contents=s.contents)
            if s.atm != "Inert" and any(self.rules.reagent(k).air_sens for k in s.contents):
                self.fail("atmosphere_not_inert", v, atm=s.atm)
            if not cap.t_min_K <= s.temp_K <= cap.t_max_K:
                self.fail("temperature_out_of_bounds", v, temp=s.temp_K, lo=cap.t_min_K, hi=cap.t_max_K)
            if s.vented and s.temp_K > 0:
                s.pressure_kPa = P_atm
                s.n_gas_mol = P_atm * head / (R_gas_mL * s.temp_K)
                produced = self.evolved if v == self.v else Fraction()
                s.vented_gas_mol += old.n_gas_mol + produced - s.n_gas_mol
            elif not s.vented:
                if head <= 0:
                    self.fail("pressure_limit_violation", v, headspace=head)
                else:
                    # Closing an open vent traps the equilibrated gas. Re-closing
                    # a sealed vessel cannot release previously compressed gas.
                    s.pressure_kPa = s.n_gas_mol * R_gas_mL * s.temp_K / head
                if _boiling(self.rules, s):
                    self.fail("sealed_boiling_violation", v, temp=s.temp_K, contents=sorted(s.contents))
            if not 0 < s.pressure_kPa <= cap.p_max_kPa or s.n_gas_mol < 0:
                self.fail("pressure_limit_violation", v, pressure=s.pressure_kPa, maximum=cap.p_max_kPa)


def check_step(env, states, op: Operation, index=0):
    for name in ("v", "src", "dst", "dst_org", "dst_aq", "dst_filtrate", "dst_cake"):
        vessel_id = getattr(op, name, None)
        if vessel_id is not None and vessel_id not in states:
            return StepFailure(["negative_inventory"], dict(
                step_index=index, op_kind=type(op).__name__, vessel_id=vessel_id, phase_id=None,
                invariant_code="negative_inventory", summary="Unknown vessel",
                rational_witnesses={}, symbolic_witnesses={"missing_vessel": vessel_id},
            ))
    step = _Step(env, states, op)
    step.apply()
    step.finish()
    return step.result(index)


def check_trace(env, ops, initial=None):
    states = initial_state(env) if initial is None else deepcopy(initial)
    _validate_initial(env, states)
    trace = [states]
    for i, op in enumerate(ops):
        result = check_step(env, states, op, i)
        if isinstance(result, StepFailure):
            return TraceResult("rejected_compile_error", i, result.violated_invariants,
                               result.counterexample_witness, trace)
        states = result
        trace.append(states)
    return TraceResult("compiled_safe", None, [], None, trace)


def operation_from_obj(record):
    """Decode source SOP identifiers and exact decimal or fraction strings."""
    kinds = {cls.__name__: cls for cls in get_args(Operation)}
    aliases = {"vessel_id": "v", "reagent_id": "r", "rate_mL_per_min": "rate", "tc_K": "Tc_K"}
    cls = kinds.get(record.get("op"))
    if cls is None:
        raise ValueError("unknown instruction")
    if cls is EnterControlPhase:
        aliases["phase_id"] = "phase_spec"
    ignored = {"op", "step_index"}
    if cls is React:
        ignored.add("reaction_id")
    args = {}
    for key, val in record.items():
        if key in ignored:
            continue
        name = aliases.get(key, key)
        if name in args:
            raise ValueError(f"duplicate {name}")
        args[name] = val
    return cls(**args)
