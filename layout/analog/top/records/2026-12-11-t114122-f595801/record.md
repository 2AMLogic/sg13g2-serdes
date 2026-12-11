# Analog top assembled with the schematic-derived TX pad, 2026-12-11

`layout/analog/top/regen.sh` at `f595801` assembled the TX pad as
`tx_top.Xpad`. The `pad_esd` entry in `summary.json` matches the
regenerated pad stream by repository path and SHA-256. [Assembly sources and connectivity](summary.json)

| Stream | SHA-256 |
| --- | --- |
| [TX pad input](../../../pads/records/2026-12-11-t114105-f595801/pad_esd.gds) | `1389576a8fda5eeba6de4628cb6c7127d3cb434e15133e6c2514f174196c8590` |
| [Analog top output](serdes_analog_top.gds) | `7e1387a1c75f6661b494b0c94b0d453fb49d627fa5138b823c52c78c2b1978d3` |

The pad extraction matched the baseline on both TX signal-net pairs.
The top connectivity check found 37 components for 37 nets, and the
layout attestation passed all three checks. [Pad dimensions](../../../pads/records/2026-12-11-t114105-f595801/record.md) · [Layout attestation](../../../../../manifests/evidence/item2.analog-top.json)

Curated DRC reported the same 13 markers as the preceding assembly.
Strict foundry LVS again paired 243 of 251 devices, 163 of 169 nets and
35 of 37 pins, with verdict `mismatch`. [DRC report](drc.json) · [LVS report](../../../../../manifests/evidence/item4.analog.json)
