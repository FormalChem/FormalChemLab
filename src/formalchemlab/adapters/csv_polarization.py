"""Electrochemical polarization observations in mean cell volts."""

from typing import Literal

from formalchemlab.core import parse_rat

from .csv_kinetics import _observation, _point, _table


def load_polarization_csv(path, *, voltage_column, conditions,
                          uncertainty_mode: Literal["measured", "assumed"],
                          stack_cell_count: int = 1, uncertainty_column=None,
                          assumed_half_width=None, bound_interpretation="hard_bound",
                          coverage_factor=None, delimiter=",", skip_rows=0,
                          fieldnames=None, encoding="utf-8-sig", **metadata):
    """Supply voltage and half-widths in stack volts, conditions as column to unit.

    Measured widths require a native column. Assumed widths must be explicit.
    See load_kinetics_csv for required provenance keywords.
    """
    if type(stack_cell_count) is not int or stack_cell_count < 1:
        raise ValueError("expected a positive integer stack cell count")
    if uncertainty_mode == "measured":
        if not uncertainty_column or assumed_half_width is not None:
            raise ValueError("measured uncertainty requires only a native column")
        kind = "reported_error_bar"
    elif uncertainty_mode == "assumed":
        if assumed_half_width is None or uncertainty_column is not None:
            raise ValueError("assumed uncertainty requires only a half-width")
        kind = "assumed"
    else:
        raise ValueError("unsupported uncertainty mode")
    info, rows = _table(path, metadata, delimiter=delimiter, skip_rows=skip_rows,
                        fieldnames=fieldnames, encoding=encoding)
    result = []
    for i, row in enumerate(rows):
        v = parse_rat(row[voltage_column]) / stack_cell_count
        width = parse_rat(row[uncertainty_column] if uncertainty_column else
                          assumed_half_width) / stack_cell_count
        if width < 0:
            raise ValueError("negative voltage uncertainty")
        points = {k: _point(row[k], unit) for k, unit in conditions.items()}
        result.append(_observation(info, f"{i}:{voltage_column}", "cell_voltage", "V",
                                   points, v - width, v + width, kind,
                                   bound_interpretation, coverage_factor))
    return result
