# Routed analog top, merged TX core, 2026-12-25

`layout/analog/top/regen.sh` assembled `serdes_analog_top.gds` (SHA-256
`e80eb0176698577922e4faaaa5c8c8948ced3a4ddb2bf3ed1566a5c4ce86eea8`) at `68a3579b`, the
merge of `origin/main` into PR #426, with the TX record
[`2026-12-25-t120710-68a3579b`](../../../tx/records/2026-12-25-t120710-68a3579b/record.md).
It supersedes `2026-12-15-t175910-86c0256`. [Assembly sources and connectivity](summary.json)

`klt drc --deck sg13g2` at the repo pin, `klayout-tools==0.10.0`, reports
**violations**, 21 markers: 8 `topmetal1.width.1` (mux coupling capacitors), 4
`metal2.space.1` (`lvl_cml2cmos`), 1 `metal3.space.1` (`tx_lvl_cml2cmos`) and
8 `cont.ongrid.1` (`pad_esd` resistors `Rsp` and `Rsn`). [DRC report](drc.json)
The same GDS replayed at 0.9.0, the version of the earlier analog top reports,
gives 13 markers: the first three groups only. The 0.10.0 deck adds the
`cont.ongrid.1` check, and the `pad_esd` cells were generated at 0.9.0 (see the
#425 entry in `layout/toolchain.json`). Analog item 3 stays unmet.

The foundry LVS runset at `klayout-tools==0.10.9`, strict port names, reports
**match**: 261 devices, 177 nets and 37 pins, zero errors, nine `cap_cmim` on
each side. `klt lvs --check` and `--check --rerun` exit 0. Removing the `CCvlm`
card from a scratch copy of the reference gives `mismatch` (exit 3), 259
reference devices against 261 layout devices, five errors.
[Production LVS report](../../../../../manifests/evidence/item4.analog.json)
