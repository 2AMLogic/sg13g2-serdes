# Routed analog top after merging main into PR #268, 2026-12-11

`layout/analog/top/regen.sh` assembled `serdes_analog_top.gds` (SHA-256
`b8c149279325ecc366325fdea2a89a70f1ebcfea3a19c0eac3602cee28203abd`) from the RX
record [`2026-12-11-t113630-a832d64`](../../../rx/records/2026-12-11-t113630-a832d64/record.md)
and main's RX pad assembly. It supersedes `2026-12-11-t103501-2988822` and
`2026-12-11-t103428-d3594ce`, both unchanged. [Assembly sources and connectivity](summary.json)

`check_resistors.py --scope assembled-pad` on this GDS gives all four pad
resistors within ±0.10 % (Rtp/Rtn 50.0049 Ω, Rsp/Rsn 4.00094 Ω). `klt drc --deck
sg13g2` (klayout-tools 0.9.0) reports the same 13 markers (8 `topmetal1.width.1`,
4 `metal2.space.1`, 1 `metal3.space.1`), so analog item 3 stays unmet.
[DRC report](drc.json) · [LVS request](../../lvs/top.request.json)
