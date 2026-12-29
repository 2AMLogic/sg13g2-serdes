# Analog partition ERC supply record, 2026-12-25 (source commit edb8d3a)

Append-only. T1 item 11, Analog column (`11.analog`), re-run on the new routed
top of issue #456. Structural check only; the spec is PROPOSED (#2).

| Item | Value |
|---|---|
| Layout | `layout/analog/top/records/2026-12-25-t101217-edb8d3a/serdes_analog_top.gds`, sha256 `c4ad1650…`, the GDS the analog LVS request names |
| Spec | `erc.spec.json`, verbatim copy of `layout/erc/analog.erc.json` |
| Run | `scripts/erc-regen.sh analog`, `klayout-tools==0.10.0`, deck `sha256:9ba87a3f…` |
| `erc_status` | `clean`: 0 findings |
| Supplies | `vdd` 1 island, `vss` 1 island (1 declared each) |
| Checks | 50 (44 `erc.floating_gate`), 0 skipped, 0 inapplicable; both ties checked |
| Undeclared layers | `51/0`, `63/0`, `67/1`, `126/1` (same list as the previous record) |

`klt erc` exited 4, the coverage-disclosure code, with `erc_status: clean`.
`scripts/check-erc-fresh.sh analog` passes.

The spec, its tie conventions and its coverage limits are explained in the
[2026-12-22 record](../2026-12-22-t060436-d0f4e3b/record.md). Its negative
controls were run on the earlier GDS and were not repeated on this one.
