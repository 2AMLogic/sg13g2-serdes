# RX core resistor sizing

The design input is the resistance in ohms on each plain `R` line of
`ctle`, `latch_cml`, and `clk_buf_quad` in `design/rx/netlists/rx_top.spice`.
`physical_resistor` in `gen_rx_cells.py` produces the model, ordered nodes and
drawn dimensions for a physical reference using the netlist alone.

| Target | SG13G2 model | klt `res_array` flavor | W (µm) | Sheet resistance (Ω/□) | Total width correction ΔW (µm) | Each end, Rz (Ω·µm) |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Below the minimum realizable with a 0.50 µm wide stripe (24.73 Ω) | rsil | generic | 3.00 | 7 | 0.020 | 4.5 |
| From that minimum to below 200 Ω | rsil | generic | 0.50 | 7 | 0.020 | 4.5 |
| 200 Ω and above | rppd | rppd | 1.00 | 260 | 0.012 | 35 |

The 200 Ω transition puts the shortest rppd stripe just above its 0.50 µm
minimum length and keeps the 2 kΩ common-mode returns compact. Each resistor
has one straight stripe, no bends, no dummies, and unit multiplicity.
The four 5 Ω clock-buffer returns use the wider stripe. Its two ends
contribute 3 Ω in total, and a 0.865 µm body supplies the remaining 2 Ω.

1. For target R, compute the ideal length in µm as
   `(R − 2 Rz / W) × (W + ΔW) / Rsheet`.
2. Round to the nearest 0.005 µm drawing grid (`round(200 × L) / 200`,
   ties to even). Require 0.50 ≤ L ≤ 40 µm. The lower bound is the PDK
   minimum. The upper bound is the layout generator's single-stripe limit.
3. Compute the nominal resistance as `Rsheet × L / (W + ΔW) + 2 Rz / W`.
   Generation raises an error with the instance name if the relative error
   exceeds **0.25%**, the geometry is outside those bounds, or the source
   specifies unsupported parameters.

The nominal condition is the pinned IHP-Open-PDK v0.3.0 `res_typ` corner
at 27 °C and low bias, with `postsim=0` and self-heating disabled. The
sheet resistances come from `libs.tech/ngspice/models/cornerRES.lib`.
In `resistors_mod.lib`, each end contributes `rzspec/W` and the wrapper
adds 0.010 µm (rsil) or 0.006 µm (rppd) to its width argument. The
`xw` parameter in `libs.tech/verilog-a/r3_cmc/r3_cmc.va` then applies
the same correction again. The tolerance describes nominal sizing error.
Temperature, process spread and mismatch require separate analysis.

## Terminals and reference cards

Connect the first two schematic nodes to `R0_A` and `R0_B` respectively.
The third terminal is the common substrate connected through the leaf's
`vss` strap. For example, `RLi2a vi2 b180 225 m=1` gives the following
foundry LVS reader card and ngspice subcircuit call, respectively.
Node `vi2` is downstream of the 5 Ω return `Rsi2`.

```spice
RLi2a vi2 b180 vss rppd l=0.605u w=1u b=0 m=1
XLi2a vi2 b180 vss rppd l=0.605u w=1u b=0 m=1
```

The klt stripe supplies the PolyRes body and the Metal1 end pads. Both
models enclose the poly and its heads in EXTBlock. For rppd, pSD encloses
the heads by 0.18 µm, SalBlock extends 0.20 µm past each side of the body,
and the row of three contacts in each head is 0.20 µm from SalBlock.

## Checking a stream

With the repository environment and the compiled `r3_cmc.osdi` installed,
run the following from the repository root. Supply the dated RX core or
assembled top GDS as the last argument.

```sh
source scripts/env.sh
.venv/bin/python -I layout/analog/rx/check_resistors.py path/to/rx_core.gds
```

The checker selects each resistor-bearing leaf from the GDS and runs the
pinned foundry `run_lvs.py --net_only --no_simplify`. It pairs the extracted
devices with the design by signal nets, checks substrate, model, L, W,
bend count and multiplicity, and measures V/I at 1 mV using ngspice on
the extracted dimensions. The CSV reports one row per schematic definition.
