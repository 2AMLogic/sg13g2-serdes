# RX load-return layout, 2026-12-11

`layout/analog/rx/regen.sh` generated this core from commit `437fd65` for
PR #268. In the latch, `Rsl` feeds `vl` from `vdd`, and both 180 Ω loads
connect to `vl`. In the clock buffer, each I/Q stage has a separate 5 Ω
series resistor between `vdd` and its two collector loads.

| Cell | Devices | Device terminals | Ports | Nets / drawn metal components | Overlapping block pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| `latch_cml` | 11 | 28 | 8 | 13 / 13 | 0 |
| `clk_buf_quad` | 24 | 56 | 10 | 22 / 22 | 0 |

Every planned leg was drawn. The connectivity check found all 31 latch pins
and all 61 clock-buffer pins on their assigned metal components.
[Route and placement checks](summary.json)

The foundry extractor read the signal terminals, substrate, model and
dimensions back from `rx_core.gds`. Using those dimensions, ngspice 47 at
27 °C and 1 mV in `res_typ` gave 95.000000 Ω for `Rsl`, 180.009616 Ω for
each latch load and 5.004967 Ω for each clock return. All 35 RX resistor
definitions passed the 0.25% nominal tolerance. The largest absolute error
was 0.193237% on the 225 Ω clock loads.
[Per-resistor results](resistors.csv) · [Sizing rule and reproduction command](../../resistor-sizing.md)

The verification host's `/tmp` volume was full. The ngspice run used
workspace storage for its anonymous C temporary files. The extraction,
model, bias and temperature came from `check_resistors.py`.

Both revised cells passed curated DRC under klt 0.9.0 with KLayout 0.30.14.
The IHP-Open-PDK v0.3.0 foundry main and maximal rule tables each reported
zero markers for both cells under KLayout 0.30.12 in flat mode with density
checks disabled. The curated LVS engine omits `npn13G2` and reports an
informational mismatch for both HBT cells. The level shifter matched LVS.
[Latch foundry report](latch_cml/foundry-drc.report.json) · [Clock-buffer foundry report](clk_buf_quad/foundry-drc.report.json)

The scope is the RX core. The assembled top has its own dated GDS and LVS
comparison. Post-layout collector stress and connected-receiver sensitivity
and jitter tolerance require separate simulations.
[Top-level comparison](../../../top/lvs/record.md) · [DR-018](../../../../../spec/decisions/DR-018-rx-collector-ceiling-at-plus-10pct-supply.md)
