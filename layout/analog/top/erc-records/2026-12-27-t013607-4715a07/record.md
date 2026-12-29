# Analog partition ERC supply record, 2026-12-27 (source commit 4715a07)

Append-only. T1 item 11, Analog column (`11.analog`), re-run on the routed top
with the re-sized CTLE (#475). Structural check only; the spec is PROPOSED (#2).

| Item | Value |
|---|---|
| Layout | `layout/analog/top/records/2026-12-27-t013529-4715a07/serdes_analog_top.gds`, sha256 `17d8fba4…` |
| Spec | `erc.spec.json`, verbatim copy of `layout/erc/analog.erc.json` |
| Run | `scripts/erc-regen.sh analog`, `klayout-tools==0.10.0` |
| `erc_status` | `clean`: 0 findings |
| Supplies | `vdd` 1 island, `vss` 1 island; both ties checked, 0 skipped, 0 inapplicable |
| Undeclared layers | 4 |

`klt erc` exited 4, the coverage-disclosure code, with `erc_status: clean`.
The spec and its coverage limits are explained in the
[2026-12-22 record](../2026-12-22-t060436-d0f4e3b/record.md). Its negative
controls were not repeated on this GDS.
