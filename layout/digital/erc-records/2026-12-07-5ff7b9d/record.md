# Digital partition ERC supply record, 2026-12-07 (source commit 5ff7b9d)

Append-only. Do not edit; a new run goes in a new dated directory
(`scripts/erc-regen.sh`). T1 item 11, Digital column (`11.digital`). Structural
check only: no number here is a measurement. Supersedes `../2026-11-23-51dde9f/`
for freshness: that record was run on the 2026-11-21 GDS; issue #134's CDR
loop filter change re-routed the partition
(`layout/digital/records/2026-12-07-be57ca9/` is the newest routed GDS).

| Item | Value |
|---|---|
| Layout | `layout/digital/records/2026-12-07-be57ca9/serdes_digital_top.gds`, sha256 `b7073cf1…` |
| Spec | `erc.spec.json`, unchanged copy of `layout/erc/digital.erc.json` (sha256 `d3698abc…`) |
| Run | `scripts/erc-regen.sh` (`klt erc <gds> erc.spec.json --top serdes_digital_top --deck sg13g2 --findings-only --omit-antenna-tables`), `klayout-tools==0.9.0` (`5dbbad0`), KLayout 0.30.14 |
| `erc_status` | `clean`, 0 `erc_findings` |
| Supplies | `VDD` 1 island, `VSS` 1 island |
| Ties | both declared ties checked, none skipped; 15 994 checks, 0 skipped, 0 undeclared layers |

The spec-coverage disclosure, tapless explanation and negative controls of the
2026-11-20 record (`../2026-11-20-9f98e1e/`) apply unchanged to this run's spec
and rule set; they were not re-run on the new GDS. `klt erc` exited 4 on this
run, as on 2026-11-23 (the tool's coverage-disclosure code, with
`erc_status: clean`). The antenna half is skipped on purpose (findings-only),
as in every record here.
