# RX resistor sizing

## Core leaves

The design input is the resistance in ohms on each plain `R` line of
`ctle`, `latch_cml`, and `clk_buf_quad` in `design/rx/netlists/rx_top.spice`.
`physical_resistor` in `layout/analog/rx_resistors.py` produces the model, ordered nodes and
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

## Core terminals and reference cards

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

## RX pad terminations and series resistors

Read the four ideal resistor cards in `design/rx/netlists/rx_term_pad.spice`
(or the same subcircuit in `rx_top.spice`). Use the rsil parameters above
for all four. Keep the drawn width at 1 µm for each termination and 8 µm
for each series resistor. At 8 µm the two ends contribute 1.125 Ω, leaving
2.875 Ω of the 4 Ω target for the stripe.

For schematic resistance R in ohms and drawn width W in µm, compute
`L = round(200 × (R − 9/W) × (W + 0.020) / 7) / 200` in µm.
The 5 nm length grid contributes at most half a step of rounding error,
`7 × 0.0025 / (W + 0.020)` ohms. This is at most 0.035% of the 50 Ω
target and 0.055% of the 4 Ω target. The generation and nominal V/I
checks both enforce **±0.10%** for the pad at `res_typ`, 27 °C.
Process, mismatch and return loss have separate acceptance criteria.

For the foundry LVS reference, keep the two schematic signal nodes,
append the common VSS substrate, and use one straight stripe (`b=0 m=1`).
These cards follow from the schematic before generating or reading GDS.

```spice
Rtp padp vcm vss rsil l=5.975u w=1u b=0 m=1
Rtn padn vcm vss rsil l=5.975u w=1u b=0 m=1
Rsp padp inp vss rsil l=3.295u w=8u b=0 m=1
Rsn padn inn vss rsil l=3.295u w=8u b=0 m=1
```

For ngspice, use the same terminals and dimensions with an X-prefixed
subcircuit call. The standalone pad has a common substrate that the foundry
extractor can name anonymously. Verify its connection to `vss` on the full
flat assembly, where the substrate taps are present.

## Checking a stream

With the repository environment and the compiled `r3_cmc.osdi` installed,
run the checker from the repository root with a dated `rx_core.gds` or
`serdes_analog_top.gds`. This example checks the assembled RX leaves.

```sh
source scripts/env.sh
.venv/bin/python -I layout/analog/rx/check_resistors.py \
  layout/analog/top/records/2026-12-11-t100504-fc4b089/serdes_analog_top.gds
```

For an assembly, the checker writes each resistor-bearing leaf and its
descendants to a temporary GDS with their local metal labels restored to
the foundry LVS text datatype. This preserves the signal names and substrate
ties for leaf extraction. The checker runs the pinned foundry
`run_lvs.py --net_only --no_simplify` on each leaf. It pairs the extracted
devices with the design by signal nets, checks substrate, model, L, W,
bend count and multiplicity, and measures V/I at 1 mV using ngspice on
the extracted dimensions. The CSV reports one row per schematic definition.

For the pad, run the two checks below against the regenerated streams. Each
pairs the four devices by signal nets and runs ngspice on their extracted
dimensions. The assembled check selects resistors connected to the external
`rx_padp` or `rx_padn` net and verifies all four VSS terminals.

```sh
.venv/bin/python -I layout/analog/rx/check_resistors.py --scope pad path/to/rx_term_pad.gds
.venv/bin/python -I layout/analog/rx/check_resistors.py --scope assembled-pad path/to/serdes_analog_top.gds
```
