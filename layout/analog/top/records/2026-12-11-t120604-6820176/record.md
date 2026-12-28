# Routed analog top after merging main (#409 TX pad) into PR #268, 2026-12-11

`layout/analog/top/regen.sh` assembled `serdes_analog_top.gds` (SHA-256
`fa16e0fb87797f743fd50c58593a928d2b84f07edcf1795b96f94cf55d43445d`) from the RX
record [`2026-12-11-t113630-a832d64`](../../../rx/records/2026-12-11-t113630-a832d64/record.md)
and main's schematic-derived TX pad
[`2026-12-11-t114105-f595801`](../../../pads/records/2026-12-11-t114105-f595801/record.md).
It supersedes `2026-12-11-t113715-a832d64` and main's `2026-12-11-t114122-f595801`,
both unchanged. [Assembly sources and connectivity](summary.json)

`check_resistors.py --scope assembled-pad` on this GDS gives all four pad
resistors within ±0.10 % (Rtp/Rtn 50.0049 Ω, Rsp/Rsn 4.00094 Ω). `klt drc --deck
sg13g2` (klayout-tools 0.9.0) reports the same 13 markers (8 `topmetal1.width.1`,
4 `metal2.space.1`, 1 `metal3.space.1`), so analog item 3 stays unmet.
[DRC report](drc.json) · [LVS request](../../lvs/top.request.json)
