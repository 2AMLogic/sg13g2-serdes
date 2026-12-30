# Analog partition ERC supply record, 2026-12-25 (source commit 68a3579b)

Append-only. `scripts/erc-regen.sh analog` on
`layout/analog/top/records/2026-12-25-t121015-68a3579b/serdes_analog_top.gds`
(sha256 `e80eb017...`), the GDS `layout/analog/top/lvs/top.request.json` names.
Spec: `erc.spec.json`, a verbatim copy of `layout/erc/analog.erc.json` (sha256
`3e05d222...`, unchanged). Tool: `klayout-tools==0.10.0`, KLayout 0.30.14.

`erc_status` is `clean`: 0 findings, `vdd` and `vss` one island each, both
declared ties checked, four undeclared layers. `klt erc` exited 4, its
coverage-disclosure code. Antenna rules are not graded (`--findings-only`).

The spec, coverage limits and drawn supply ports are those described in the
[2026-12-22 record](../2026-12-22-t060436-d0f4e3b/record.md). Its negative
controls were not rerun on this assembly.
