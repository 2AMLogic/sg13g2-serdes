# Routed analog top with sized RX resistors, 2026-12-11

Generated with `layout/analog/top/regen.sh` at `ead173a`. The [assembly
summary](summary.json) identifies the [new RX core](../../../rx/records/2026-12-11-t055644-ead173a/record.md)
as an input with SHA-256
`ccdd4613d59524e2fb5e5162ffa1697764b11c92530babf93907725c5a06d46b`.
The assembled `serdes_analog_top.gds` has SHA-256
`b82c5c2391cd8c047555835c0bb6165306ece2c04ff706341b618a2cc0805a7b`.

The resistor checker read the three RX leaves back from the assembled GDS
using the IHP-Open-PDK v0.3.0 runset. All 30 rows, including substrate and
ngspice V/I, reproduced the [RX core measurements](../../../rx/records/2026-12-11-t055644-ead173a/resistors.csv)
byte for byte. A flat `run_lvs.py --net_only --no_simplify --topcell=rx_top`
extraction from the same stream found the expected 42 core instances
(30 rsil, 12 rppd), including four instantiated latches, plus the four
pad rsil devices. All 46 substrate terminals resolved to vss. The flat
extraction also reproduced the output labels sharing the VDD net in the
preceding top record, as tracked in #382.

`gen_analog_top.py --check` reloaded the GDS and verified the following
drawn-metal connections. Full analog LVS is tracked in #128.

| Scope | Checked nets | Distinct metal components |
| --- | ---: | ---: |
| tx_top | 34 | 34 |
| rx_top | 35 | 35 |
| serdes_analog_top | 37 | 37 |

## DRC addendum (#389)

`drc.json` beside this file is `klt drc --deck sg13g2` (klayout-tools 0.9.0,
curated engine) on the GDS above: `status: violations`, 8 markers, all
`topmetal1.width.1` on `serdes_analog_top`, the same count and rule as the
2026-12-11-t043017-847bf4a record. The 2026-11-12 clean result described the
pre-routing assembly and does not carry over. `3.analog` in
`manifests/sg13g2-serdes.json` cites this report, so it grades unmet. Fixing the
violations is out of scope here (#363, #380). `scripts/check-ci.sh fresh` axis 11
binds the report to this record's GDS hash.
