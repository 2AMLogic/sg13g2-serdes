# RX core resistor sizing, 2026-12-11

Generated with `layout/analog/rx/regen.sh` at `ead173a`. The SHA-256 of
`rx_core.gds` is `ccdd4613d59524e2fb5e5162ffa1697764b11c92530babf93907725c5a06d46b`.

Foundry extraction and ngspice verified all 30 schematic resistor definitions
(14 CTLE, 12 clock-buffer and 4 latch). Each signal pair, substrate, model,
drawn length and width matched the design-side translation. The largest
absolute resistance error was 0.193237%, within the 0.25% nominal tolerance.
The source was `rx_core.gds`. A 1 mV operating point at 27 °C used the
extracted L/W in the IHP-Open-PDK v0.3.0 `res_typ` model under ngspice 47.
[Design-side rule and reproduction command](../../resistor-sizing.md) ·
[All 30 measurements](resistors.csv)

| Instance | A / B / substrate | Model | Target (Ω) | Drawn L × W (µm) | Measured V/I (Ω) | Error |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| clk_buf_quad.Rti1 | ti1 / vss / vss | rsil | 85 | 4.975 × 0.50 | 84.971154 | −0.033937% |
| clk_buf_quad.RLi1a | vdd / min / vss | rsil | 100 | 6.090 × 0.50 | 99.980769 | −0.019231% |
| clk_buf_quad.RLi2a | vdd / b180 / vss | rppd | 225 | 0.605 × 1.00 | 225.434783 | +0.193237% |
| ctle.Rfa | efa / vss / vss | rsil | 62.86 | 3.330 × 0.50 | 62.826923 | −0.052620% |
| ctle.Rca | hpp / vcm / vss | rppd | 2000 | 7.510 × 1.00 | 1999.446643 | −0.027668% |
| latch_cml.Rts | ets / vss / vss | rsil | 40 | 1.635 × 0.50 | 40.009615 | +0.024039% |

As a negative control, the same checker rejected the preceding RX core
(`2026-12-11-t042836-0854904`) at `ctle.Rt1a`. It extracted a 2.00 ×
0.42 µm rsil for the 220 Ω target.

## Routing and rule checks

The drawn-metal check found one component per net in all four leaves.
There were 31 in the CTLE, 12 in the latch, 18 in the clock buffer and
7 in the level shifter. Each leaf had zero placed-block overlaps.
See the [route summary](summary.json).

`scripts/analog-lvs-regen.sh rx` reported clean curated DRC on every leaf.
The level shifter matched LVS. The three HBT leaves retain informational
LVS mismatches under the curated engine, which omits the HBT device.
`scripts/analog-foundry-drc.sh rx` reported zero main-table markers on all
four leaves and zero maximal-deck markers on all three resistor-bearing
leaves. The level shifter retained its prior maximal-deck counts of 9
Act.c, 11 Gat.c, 20 NW.d and 20 NW.e. Each leaf directory contains both
foundry and curated reports. Generation and curated checks used klt 0.9.0
and KLayout 0.30.14. The foundry decks ran with KLayout 0.30.12.

The [routed top record](../../../top/records/2026-12-11-t055719-ead173a/record.md)
identifies this core as an assembly input.
