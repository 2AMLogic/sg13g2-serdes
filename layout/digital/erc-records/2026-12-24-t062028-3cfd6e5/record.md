# Digital partition ERC supply record, 2026-12-24 (source commit 3cfd6e5)

Append-only. Do not edit; a new run goes in a new dated directory
(`scripts/erc-regen.sh`). T1 item 11, Digital column (`11.digital`). Structural
check only: no number here is a measurement. Run on the new routed GDS of
issue #451 (`../2026-12-07-5ff7b9d/` and `../2026-12-15-t190534-4d8b847/` graded
the 2026-12-07 route). Tool, spec and deck are those of the 2026-12-15 record.

| Item | Value |
|---|---|
| Layout | `layout/digital/records/2026-12-24-t060842-d30eb10/serdes_digital_top.gds`, sha256 `0b08ef4c…` (was `b7073cf1…`) |
| Spec | `erc.spec.json`, unchanged copy of `layout/erc/digital.erc.json` (sha256 `d3698abc…`) |
| Run | `scripts/erc-regen.sh` (`klt erc <gds> erc.spec.json --top serdes_digital_top --deck sg13g2 --findings-only --omit-antenna-tables`), `klayout-tools==0.10.0` (`9152898a2cde`, tag `v0.10.0`), KLayout 0.30.14 |
| `erc_status` | `clean`, 0 `erc_findings` |
| Supplies | `VDD` 1 island, `VSS` 1 island |
| Ties | both declared ties checked, none skipped; 16 129 checks, 0 skipped, 0 inapplicable, 1 undeclared layer |

Delta against the 2026-12-15 record (same spec `sha256:d3698abc…`, same 0.10.0
deck `sha256:9ba87a3f…`, 15 996 checks): the layout is the new route, so the
check count is 16 129 and `layers_in_stream_without_declaration` is `["63/0"]`
again (the 2026-12-15 and 2026-12-07 runs listed none). 63/0 is the PDK's TEXT
purpose. Read directly on this GDS, it carries exactly two text objects,
`dant` and `dpant`, the pin names of `sg13g2_antennanp`, and no conductor
geometry. The router's antenna repair placed one instance of that cell in this
route; the 2026-12-07 route had none (LVS record
`../../lvs-records/2026-12-24-t061723-d6081a0/`). It is the disclosure of
`../2026-11-20-9f98e1e/`, and that record's reading applies unchanged: no
routing level is undeclared. `klt erc` exited 4 on this run, as before (the
tool's coverage-disclosure code, with `erc_status: clean`).

The spec-coverage disclosure, tapless explanation and negative controls of the
2026-11-20 record (`../2026-11-20-9f98e1e/`) apply unchanged to this run's spec
and rule set; they were not re-run on the new GDS. The antenna half is skipped
on purpose (findings-only), as in every record here.

## Erratum (2026-12-25, issue #462)

`11.digital` no longer cites this record. Issue #462 re-routed the partition
(`layout/digital/records/2026-12-25-t233012-b990901/`), and the key moved to
the ERC report of `layout/digital/erc-records/2026-12-25-t234323-05e1e11/`
(commit `ece0059`), with that route's place-and-route report and
`manifests/evidence/item4.json`. This record's `clean` stands for the GDS it
graded, `2026-12-24-t060842-d30eb10`.
