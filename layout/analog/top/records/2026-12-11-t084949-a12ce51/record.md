# Routed analog partition after merging main into PR #268, 2026-12-11

This is the record the committed signoff evidence binds to.
[top.request.json](../../lvs/top.request.json) (SHA-256
`7b3ee994edc34d74200c323f2c7a19529203e0d1c3db2312e5359733992ed3bc`) names
`serdes_analog_top.gds` here, and
[item4.analog.json](../../../../../manifests/evidence/item4.analog.json)
records its `layout_sha256`. It supersedes the
[PR #387 merge record](../2026-12-11-t071750-69fc7eb/record.md).

Saved GDS SHA-256: `9dc9ca75b348f299373f14750ce8d139403d8198a1102e654c27d18a7f39a2f1`.
The RX stream is the [regenerated RX record](../../../rx/records/2026-12-11-t084914-a12ce51/record.md);
the TX and pad streams are unchanged.

## LVS

The foundry runset reports **mismatch** (exit 3); analog item 4 stays unmet
(#128). After simplification the layout holds 30 `sg13_lv_pmos`, 43
`sg13_lv_nmos`, 81 `npn13G2`, 73 `rsil`, 17 `rppd`, 7 `cap_cmim` and 4 + 4 ESD
diodes. The reference holds 54 ideal resistors, 5 `RPPD` and 31 `RSIL`. The
report counts 951 errors: 332 unmatched devices, 335 unmatched nets, 204
unmatched pins and 80 device-property differences.

## DRC

The [DRC report](drc.json) records the same 13 unwaived markers as the previous
record: eight `topmetal1.width.1`, four `metal2.space.1` and one
`metal3.space.1`. `3.analog` grades `unmet`.
