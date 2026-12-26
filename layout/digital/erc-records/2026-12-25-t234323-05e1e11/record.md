# Digital partition ERC supply record, 2026-12-25 (source commit 05e1e11)

Append-only. Do not edit; a new run goes in a new dated directory
(`scripts/erc-regen.sh`). T1 item 11, Digital column (`11.digital`). Structural
check only: no number here is a measurement. Run on the new routed GDS of
issue #462 (`../2026-12-24-t062028-3cfd6e5/` graded the 2026-12-24 route). Tool,
spec and deck are those of the 2026-12-24 record.

| Item | Value |
|---|---|
| Layout | `layout/digital/records/2026-12-25-t233012-b990901/serdes_digital_top.gds`, sha256 `c3ab6769…` (was `0b08ef4c…`) |
| Spec | `erc.spec.json`, unchanged copy of `layout/erc/digital.erc.json` (sha256 `d3698abc…`) |
| Run | `scripts/erc-regen.sh` (`klt erc <gds> erc.spec.json --top serdes_digital_top --deck sg13g2 --findings-only --omit-antenna-tables`), `klayout-tools==0.10.0` (`9152898a2cde`, tag `v0.10.0`), KLayout 0.30.14 |
| `erc_status` | `clean`, 0 `erc_findings` |
| Supplies | `VDD` 1 island, `VSS` 1 island |
| Ties | both declared ties checked, none skipped; 16 261 checks, 0 skipped, 0 inapplicable, 0 undeclared layers |

Delta against the 2026-12-24 record (same spec `sha256:d3698abc…`, same
0.10.0 deck `sha256:9ba87a3f…`, 16 129 checks): the layout is the new route,
so the check count is 16 261 and `layers_in_stream_without_declaration` is
empty, where the 2026-12-24 run listed `["63/0"]`, the PDK's TEXT purpose. That
route carried one `sg13g2_antennanp` cell from the router's antenna repair,
whose two pin texts were its only text objects; this route placed no diode and
carries none of those texts, so the disclosure no longer arises. `klt erc`
exited 4 on this run, as before (the tool's coverage-disclosure code, with
`erc_status: clean`).

The spec-coverage disclosure, tapless explanation and negative controls of the
2026-11-20 record (`../2026-11-20-9f98e1e/`) apply unchanged to this run's spec
and rule set; they were not re-run on the new GDS. The antenna half is skipped
on purpose (findings-only), as in every record here.
