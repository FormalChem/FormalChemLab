"""Preserve selected telemetry channels in source order without filtering."""

from formalchemlab.core import parse_rat

from .csv_kinetics import _observation, _point, _table


def _time(text):
    if ":" not in text:
        return parse_rat(text)
    h, m, s = map(parse_rat, text.split(":"))
    if h.denominator != 1 or m.denominator != 1 or not (
            0 <= h < 24 and 0 <= m < 60 and 0 <= s < 60):
        raise ValueError("invalid wall clock timestamp")
    return 3600 * h + 60 * m + s


def load_timeseries_csv(path, *, time_column, traces, time_unit, time_scale=1,
                        delimiter=",", **metadata):
    """Map each selected column to (output unit, exact multiplier).

    Clock timestamps represent seconds since midnight before scaling. Values
    are point observations, including outliers. See load_kinetics_csv for metadata.
    """
    scale = parse_rat(time_scale)
    channels = {k: (unit, parse_rat(factor)) for k, (unit, factor) in traces.items()}
    if not channels or scale <= 0 or any(f <= 0 for _, f in channels.values()):
        raise ValueError("select channels and positive scaling factors")
    info, rows = _table(path, metadata, delimiter=delimiter)
    result = []
    for i, row in enumerate(rows):
        time = _point(_time(row[time_column]) * scale, time_unit)
        for name, (unit, factor) in channels.items():
            value = parse_rat(row[name]) * factor
            result.append(_observation(info, i, name, unit, {"time": time}, value, value))
    return result


load_durability_timeseries = load_timeseries_csv
