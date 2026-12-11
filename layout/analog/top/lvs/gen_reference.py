#!/usr/bin/env python3
"""Write the assembly's SG13G2 LVS reference to stdout from the TX/RX SPICE."""

import sys
from pathlib import Path

ANALOG = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ANALOG))
from layout_common import call_nodes, gen_params
from rx.gen_rx_cells import physical_resistor

# PDK primitive X calls in the simulation netlists use the same terminal order
# as these runset cards. Keep the instance name after the element prefix so
# devices with other names (e.g. XSp... bipolars) remain identifiable.
ELEMENT = {
    "npn13g2": "Q",
    "sg13_lv_nmos": "M",
    "sg13_lv_pmos": "M",
    "rsil": "R",
    "rppd": "R",
    "cap_cmim": "C",
    "diodevdd_2kv": "D",
    "diodevss_2kv": "D",
}


def spice_cards(path):
    """Join SPICE continuation lines and discard schematic-editor comments."""
    cards = []
    for lineno, line in enumerate(path.read_text().splitlines(), start=1):
        line = line.strip()
        if line.startswith("+"):
            if not cards:
                raise ValueError(f"{path}:{lineno}: continuation without a SPICE card")
            cards[-1] += " " + line[1:].strip()
        elif line and not line.startswith("*"):
            cards.append(line)
    return cards


def runset_card(circuit, fields):
    name = fields[0]
    if circuit == "rx_term_pad" and name in ("Cpad_p", "Cpad_n"):
        # rx_term_pad.sch identifies only these two shunts as model parasitics.
        expected = ["pad" + name[-1], "vss", "50f", "m=1"]
        if fields[1:] != expected:
            raise ValueError(f"review pad model before projecting {' '.join(fields)}")
        return "* Model-only pad capacitance: " + " ".join(fields)
    if name[0].upper() == "R":
        if circuit in ("ctle", "latch_cml", "clk_buf_quad"):
            # The RX core's sizing rule takes only the schematic card as input.
            device = physical_resistor(fields)
            size = device["kv"]
            return " ".join((name, *device["nodes"], device["model"],
                             f"l={size['l']}", f"w={size['w']}", "b=0", "m=1"))
        # klt's census requires a named class. The runset reads the resistance
        # of a generic two-terminal resistor from its R parameter.
        if any("=" not in param for param in fields[4:]):
            raise ValueError(f"expected a value-only resistor: {' '.join(fields)}")
        fields = [*fields, "MODEL=ideal_resistor", f"R={fields[3]}"]
    elif name[0].upper() == "X":
        device = call_nodes(fields)
        model = device["model"].lower()
        if model in ELEMENT:
            fields = [ELEMENT[model] + name[1:], *fields[1:]]
            if model == "npn13g2":
                # The PDK's npn13G2.sym writes Nx in SPICE and m in LVS.
                params = {k.lower(): v for k, v in device["kv"].items()}
                if len(device["nodes"]) != 4 or params.keys() - {"nx"}:
                    raise ValueError(f"unsupported npn13G2 call: {' '.join(fields)}")
                fields = [fields[0], *device["nodes"], device["model"],
                          "we=0.07u", "le=0.90u", f"m={params.get('nx', '1')}"]
            elif model in ("rsil", "rppd") and (
                circuit == "ffe_en" or (circuit == "mux2to1_cml" and name == "XRSm")
            ):
                # #363 rounds each stripe up to the 5 nm grid. The runset
                # combines series stripes before comparing the total length.
                _, stripe = gen_params(device, snap_resistor_length=True)
                length = stripe["num"] * stripe["length_um"]
                fields = [f"l={length:.12g}u" if param.startswith("l=") else param
                          for param in fields]
    return " ".join(fields)


def reference():
    lines = ["* Generated from design/{tx,rx}/netlists/{tx,rx}_top.spice"]
    pins = {}
    for side in ("tx", "rx"):
        top = f"{side}_top"
        path = ANALOG.parents[1] / "design" / side / "netlists" / f"{top}.spice"
        circuit = None
        for card in spice_cards(path):
            fields = card.split()
            if fields[0].lower() == ".subckt":
                circuit = fields[1]
                if circuit == top:
                    pins[side] = [
                        p if p in ("vdd", "vss") else f"{side}_{p}" for p in fields[2:]
                    ]
            lines.append(runset_card(circuit, fields))
            if fields[0].lower() == ".ends":
                circuit = None
        lines.append("")

    # The PDK defines this one-pin placeholder with no electrical elements
    # in both sg13g2_bondpad.lib and the foundry LVS SRAM example SP01.spi.
    lines.extend((".subckt bondpad PAD size=80u shape=0 padtype=0", ".ends", ""))
    ports = dict.fromkeys(pins["tx"] + pins["rx"])
    lines.append(".subckt serdes_analog_top " + " ".join(ports))
    for side, nets in pins.items():
        lines.append(" ".join((f"X{side}", *nets, f"{side}_top")))
    lines.append(".ends")
    return "\n".join(lines)


if __name__ == "__main__":
    print(reference())
