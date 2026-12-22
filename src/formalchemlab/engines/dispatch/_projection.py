"""Exact projection between compiler parameters and bench primitives."""

from formalchemlab.contracts.compatibility import convert_unit
from formalchemlab.core import canonical_rat as rat, parse_rat as q

from .capability import PRIMITIVES

_ALIASES = {
    "temperature_K": ("temperature_C", "temperature", "bed_temp_K"),
    "pressure_bar": ("pressure_Pa", "pressure", "reactor_pressure_bar"),
    "duration_s": ("duration", "duration_min"),
    "volume_mL": ("volume",),
    "current_density_A_cm2": ("current_mA", "current", "current_density"),
    "cell_voltage_V": ("potential_mV", "potential_V", "voltage_mV", "cell_voltage_mV", "voltage"),
    "operating_voltage_V": ("operating_voltage_mV",),
    "regeneration_voltage_V": ("regeneration_voltage_mV",),
}
_SWEEPS = {"cell_voltage_V": ("start_V", "stop_V"), "frequency_Hz": ("low_Hz", "high_Hz")}
_UNITS = {"°C": "C", "A/cm²": "A/cm^2", "A/cm2": "A/cm^2"}


class _MissingArea(ValueError):
    """An absolute current cannot be established from a density."""


def _convert(value, source, target, area):
    source, target = (_UNITS.get(u, u) for u in (source, target))
    if area is None and {source, target} == {"mA", "A/cm^2"}:
        raise _MissingArea
    if source == "mA" and target == "A/cm^2":
        return q(value) / (q(area) * 1000)
    return convert_unit(value, source, target, electrode_area_cm2=area)


def _names(name):
    return (name, *_ALIASES.get(name, ()))


def _global_names(name):
    if name in ("operating_voltage_V", "regeneration_voltage_V"):
        return (*_names(name), *_names("cell_voltage_V"))
    if name in ("operating_duration_s", "regeneration_duration_s"):
        return (name, *_names("duration_s"))
    return _names(name)


class Projection:
    def __init__(self, bench, inputs, report):
        self.bench = bench
        self.report = report
        self.area = bench.get("domain_profile", {}).get("electrode_area_cm2")
        self.limits = {row["quantity"]: row for row in bench["global_safety_limits"]}
        self.current_channels = [
            row for row in bench["measurement_channels"] if row["quantity"] in _names("current_density_A_cm2")
        ]
        self.fills = dict(inputs.get("manual_parameters_filled", {}))
        self.pending = set(inputs.get("manual_parameters_required", [])) - self.fills.keys()
        self.steps = []
        self.actual = []
        self.conversions = []
        self.checks = []
        self.changed = False

    def _check(self, path, name, value, unit, limit, index=None):
        current = name == "current_density_A_cm2"
        try:
            converted = _convert(value, unit, limit["unit"], self.area)
        except (TypeError, ValueError) as exc:
            self.report(8 if isinstance(exc, _MissingArea) else 6, "Cannot convert " + path, index)
            return
        lower, upper = q(limit["min"]), q(limit["max"])
        ok = lower <= converted <= upper
        self.checks.append(dict(check_id=path, kind=name, required_bound=rat(converted),
                                bench_limit=rat(lower if converted < lower else upper),
                                status="satisfied" if ok else "violated"))
        if not ok:
            self.report(8 if current else 7, "Outside declared limits for " + path, index)

    def _globals(self, path, name, value, unit, index=None):
        for key in _global_names(name):
            if key in self.limits:
                self._check(path + "." + key, name, value, unit, self.limits[key], index)

    def envelope(self, ag):
        current = ag["operating_setpoints"].get("current_density_A_cm2")
        if current is not None:
            for row in self.current_channels:
                limit = dict(unit=row["unit"], min=row["range"]["lower"], max=row["range"]["upper"])
                self._check("channel." + row["channel_id"], "current_density_A_cm2", current, "A/cm^2", limit)
        env = ag["operating_envelope"]
        bounds = list(env.get("bounds", []))
        if "cell_voltage_V" in env:
            bounds.append(dict(env["cell_voltage_V"], channel="cell_voltage_V"))
        for bound in bounds:
            channel = bound["channel"]
            name = {"bed_temp_K": "temperature_K", "reactor_pressure_bar": "pressure_bar"}.get(channel, channel)
            for end in ("lo", "hi"):
                self._globals("envelope." + channel + "." + end, name, bound[end], bound["unit"])
        for key, unit in (("temperature_K", "K"), ("pressure_bar", "bar"),
                          ("space_velocity_per_h", "1/h"), ("current_density_A_cm2", "A/cm^2"),
                          ("jacket_setpoint_K", "K")):
            if key in ag["operating_setpoints"]:
                self._globals("setpoint." + key, key, ag["operating_setpoints"][key], unit)

    def _point(self, index, param, source_value, target, limit, projected):
        name, unit = param["name"], param["unit"]
        path = f"step_{index:02d}.{target}"
        dest = limit["unit"]
        filled = path in self.fills
        if filled:
            # Manual values are in the declared bench unit, never compiler units.
            value = q(self.fills.pop(path))
            actual = _convert(value, dest, unit, self.area)
        else:
            value = _convert(source_value, unit, dest, self.area)
            actual = q(source_value)
        converted = unit != dest or name != target
        self.changed |= converted or actual != q(source_value)
        if unit != dest:
            self.conversions.append(dict(path=path, from_unit=unit, to_unit=dest,
                                         rule="density_times_area" if dest == "mA" else "affine"))
        projected.append(dict(name=target, unit=dest, value=rat(value),
                              source="converted" if converted else "direct"))
        self._check(path, name, actual, unit, limit, index)
        self._globals(path, name, actual, unit, index)
        return rat(actual)

    def _parameter(self, index, param, limits, used, projected):
        name = param["name"]
        target = next((k for k in _names(name) if k in limits), None)
        if target is None:
            target = next((k for k in _names(name) if k in self.limits), None)
        limit = limits.get(target, self.limits.get(target))
        if param["lo"] != param["hi"]:
            # Both endpoints must survive. Never collapse a sweep to one setpoint.
            start, stop = _SWEEPS[name]
            if not all(k in limits or limit for k in (start, stop)):
                raise ValueError("missing sweep limits")
            used.update((start, stop, target))
            lo = self._point(index, param, param["lo"], start, limits.get(start, limit), projected)
            hi = self._point(index, param, param["hi"], stop, limits.get(stop, limit), projected)
            if limit:
                for endpoint, value in ((start, lo), (stop, hi)):
                    if endpoint in limits:
                        self._check(f"step_{index:02d}.{endpoint}.range", name, value, param["unit"], limit, index)
        else:
            if limit is None:
                raise ValueError("missing parameter limits")
            used.add(target)
            lo = hi = self._point(index, param, param["lo"], target, limit, projected)
        return dict(param, lo=lo, hi=hi)

    def project(self, source):
        supported = self.bench["supported_step_types"]
        if len(source) > self.bench["max_steps"]:
            self.report(5, "Step count exceeds capacity")
        for index, step in enumerate(source):
            op = step["operation"]
            primitive = op if op in supported else PRIMITIVES.get(op)
            if primitive not in supported:
                self.report(5, "No supported step primitive", index)
                self.changed = True
                continue
            self.changed |= primitive != op
            manual = primitive in self.bench["manual_only_steps"]
            if manual:
                self.report(15, "Operator step required", index)
            limits = {row["parameter"]: row for row in self.bench["step_parameter_limits"].get(primitive, [])}
            projected, actual, used = [], [], set()
            for param in step["parameters"]:
                try:
                    actual.append(self._parameter(index, param, limits, used, projected))
                except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
                    self.report(8 if isinstance(exc, _MissingArea) else 6,
                                "Unmappable parameter " + param["name"], index)
                    self.changed = True
            for name in sorted(limits.keys() - used):
                path = f"step_{index:02d}.{name}"
                if path not in self.fills:
                    self.pending.add(path)
                    continue
                # Extra bench parameters cannot silently bypass domain validation.
                value = rat(self.fills.pop(path))
                unit = limits[name]["unit"]
                self._check(path, name, value, unit, limits[name], index)
                projected.append(dict(name=name, value=value, unit=unit, source="direct"))
                actual.append(dict(name=name, lo=value, hi=value, unit=unit))
                self.changed = True
            self.steps.append(dict(step_index=len(self.steps), source_step_index=index,
                                   source_operation=op, bench_step_type=primitive,
                                   parameters=projected, manual_required=manual))
            self.actual.append(dict(operation=op, parameters=actual))
        if self.fills:
            self.report(6, "Unbound manual parameter")
        if self.pending:
            self.report(16, "Manual parameter completion required")
        self._conditions()

    def _conditions(self):
        operations = [step["source_operation"] for step in self.steps]
        active = [i for i, op in enumerate(operations) if op in (
            "fixed_bed_catalysis", "lsv_polarization", "chronopotentiometry",
            "pulsed_chronoamperometry", "eis_sweep")]
        for kind in ("pre", "post"):
            candidates = [] if not active else (
                self.steps[:active[0]] if kind == "pre" else self.steps[active[-1] + 1:])
            for condition in self.bench[f"required_{kind}conditions"]:
                for step in candidates:
                    params = {p["name"]: p["value"] for p in step["parameters"]}
                    if (step["bench_step_type"] == condition["operation"]
                            and condition["params"].items() <= params.items()):
                        break
                else:
                    self.report(12, "Missing " + kind + "condition")
