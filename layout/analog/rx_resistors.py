"""Schematic-derived SG13G2 resistor cards for the RX core and pad."""

import math

RESISTOR_REL_TOL = 0.0025
PAD_REL_TOL = 0.001
PAD_WIDTH_UM = {"Rtp": 1.0, "Rtn": 1.0, "Rsp": 8.0, "Rsn": 8.0}


def physical_resistor(t, *, pad=False):
    """Translate an RX ideal R to one SG13G2 three-terminal straight stripe.

    In res_typ at 27 C the ends contribute 2*Rz/W. Both the SPICE
    wrapper and r3_cmc apply the width correction (see resistor-sizing.md).
    """
    name, a, b, value, *options = t
    try:
        target = float(value)
    except ValueError as e:
        raise ValueError(f"{name}: expected numeric ohms, got {value!r}") from e
    if not math.isfinite(target) or target <= 0 or options not in ([], ["m=1"]):
        raise ValueError(f"{name}: expected a positive finite resistance and m=1: {t}")
    tolerance = PAD_REL_TOL if pad else RESISTOR_REL_TOL
    if pad or target < 200:
        model, sheet, delta_w, rz = "rsil", 7.0, 0.020, 4.5
        width = PAD_WIDTH_UM.get(name) if pad else 0.50
        if width is None:
            raise ValueError(f"{name}: no RX pad stripe width defined")
        # A 0.5 um stripe's two ends alone exceed the clock return's 5 ohms.
        if not pad and target < sheet * 0.5 / (width + delta_w) + 2 * rz / width:
            width = 3.0
    else:
        model, width, sheet, delta_w, rz = "rppd", 1.00, 260.0, 0.012, 35.0
    ends = 2 * rz / width
    ticks = round((target - ends) / sheet * (width + delta_w) * 200)
    length = ticks / 200
    realized = sheet * length / (width + delta_w) + ends
    if not 0.5 <= length <= 40 or abs(realized - target) > tolerance * target:
        raise ValueError(
            f"{name}: {target} ohms outside single-stripe sizing range "
            f"or {tolerance:.2%} tolerance ({model}, L={length}, W={width}, R={realized})"
        )
    return {"name": name, "model": model, "nodes": [a, b, "vss"], "kv": {"l": f"{length}u", "w": f"{width}u"}}
