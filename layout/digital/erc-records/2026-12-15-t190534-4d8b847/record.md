# Digital partition ERC supply record, 2026-12-15 (source commit 4d8b847)

Append-only. Do not edit; a new run goes in a new dated directory
(`scripts/erc-regen.sh`). T1 item 11, Digital column (`11.digital`). Structural
check only: no number here is a measurement. Re-run of
`../2026-12-07-5ff7b9d/` on the same routed GDS for the `klt_install` pin bump
of issue #425 (`klayout-tools==0.9.0` -> `0.10.0`, the version the batch fleet
runner reports); the earlier record was run at 0.9.0 and its deck hash and
`klt_version` no longer match the pin.

| Item | Value |
|---|---|
| Layout | `layout/digital/records/2026-12-07-be57ca9/serdes_digital_top.gds`, sha256 `b7073cf1…` (unchanged) |
| Spec | `erc.spec.json`, unchanged copy of `layout/erc/digital.erc.json` (sha256 `d3698abc…`) |
| Run | `scripts/erc-regen.sh` (`klt erc <gds> erc.spec.json --top serdes_digital_top --deck sg13g2 --findings-only --omit-antenna-tables`), `klayout-tools==0.10.0` (`9152898a2cde`, tag `v0.10.0`), KLayout 0.30.14 |
| `erc_status` | `clean`, 0 `erc_findings` |
| Supplies | `VDD` 1 island, `VSS` 1 island |
| Ties | both declared ties checked, none skipped; 15 996 checks, 0 skipped, 0 undeclared layers |

Delta against the 2026-12-07 record (0.9.0 deck `sha256:1c95db40…`, 15 994
checks): the 0.10.0 deck is `sha256:9ba87a3f…` and two checks move from
`inapplicable` to `checked` -- `erc.supply_short` and
`erc.supply_short.substrate`, which 0.9.0 skipped with
`substrate_continuity_not_modelled`. Both pass; the verdict, the island counts,
the spec hash and the layout hash are unchanged. `klt erc` exited 4 on this
run, as on 2026-12-07 (the tool's coverage-disclosure code, with
`erc_status: clean`).

The spec-coverage disclosure, tapless explanation and negative controls of the
2026-11-20 record (`../2026-11-20-9f98e1e/`) apply unchanged to this run's spec
and rule set; they were not re-run on the new GDS. The antenna half is skipped
on purpose (findings-only), as in every record here.
