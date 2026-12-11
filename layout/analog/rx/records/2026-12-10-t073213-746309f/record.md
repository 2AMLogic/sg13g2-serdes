# RX core record, 2026-12-10 (source commit 746309f, directory `t073213`)

Append-only. Re-run with `layout/analog/rx/regen.sh` into a new dated directory,
then `scripts/analog-lvs-regen.sh rx` and `scripts/analog-foundry-drc.sh rx` for
the per-cell evidence. Supersedes `2026-12-10-t062418-3d7836c` as the newest RX
record. New here, and all that changed: the substrate-tie strap draws its pSD
0.03 um outside its Activ on every side (issue #359), the enclosure the foundry
rule deck requires and the curated deck does not check. Route plans, placement,
legs, tie counts and cell bounding boxes are the superseded record's. Read back
shape by shape and instance by instance, the only cell of any GDS that differs
from the superseded record's is each routed cell's own `TIE_VSS` strap, and in
it only the pSD box:

| Cell | Strap Activ, um | Strap pSD, um |
|---|---|---|
| `lvl_cml2cmos` | `(0.5,-6.5;2.0,-4.0)` | `(0.47,-6.53;2.03,-3.97)` |
| `latch_cml` | `(57.75,-12.42;59.25,-9.92)` | `(57.72,-12.45;59.28,-9.89)` |
| `clk_buf_quad` | `(20.05,-12.42;21.55,-9.92)` | `(20.02,-12.45;21.58,-9.89)` |

`ctle.gds` carries no tie strap and is byte-identical to the superseded
record's file.

## Body-tie strap (issue #359)

The strap as every earlier RX record drew it, pSD coincident with its Activ,
passes `klt drc --deck sg13g2` -- the curated deck derives the tie from pSD on
Activ and transcribes none of the foundry's implant-enclosure rules -- and
fails the PDK's own deck (IHP-Open-PDK v0.3.0 `run_drc.py`, main table) on
`pSD.c1` (min. pSD enclosure of P+Activ in PWell, 0.03 um; 4 markers, one per
Activ edge) and `Cnt.g2` (min. pSD overlap of Cont on pSD-Activ, 0.09 um; 2
markers, one per end contact). Control, re-measured 2026-12-10 with the run
named below on the superseded record's GDS: 4 + 2 on each of `lvl_cml2cmos`,
`latch_cml` and `clk_buf_quad`; here 0 + 0 on each, and on a bare strap drawn
by the same code.

The pSD is now the Activ box enlarged by 0.03 um, the foundry `ptap` cell's
own value (`sg13g2_pr.gds`: Activ `(0,0;0.78,0.78)`, pSD
`(-0.03,-0.03;0.81,0.81)`), so each end contact keeps 0.11 um of pSD. The well
tie is unchanged: the same foundry run reports nothing on a bare one. The
curated reports are unchanged too: every cell's `drc.report.json` and
`lvs.report.json` equal the superseded record's modulo the input hashes, so the
tie derivation reads the strap as before and `psd.space.1` (0.31 um) is clear:
the nearest other implant, gate, diffusion or well is 5.47 um (`clk_buf_quad`)
to 9.89 um (`latch_cml`) from a strap's pSD.

## Evidence

`scripts/analog-lvs-regen.sh rx` writes the curated-deck reports;
`scripts/analog-foundry-drc.sh rx` the foundry deck's,
`run_drc.py --run_mode=flat --no_density --mp=1` (its main table and the
`sg13g2_maximal` runset) under KLayout 0.30.12, each `foundry-drc.report.json`
naming the rule decks by content hash and its GDS by sha256.

| Item | `lvl_cml2cmos` | `latch_cml` | `clk_buf_quad` |
|---|---|---|---|
| `klt drc --deck sg13g2` | `clean`, 0 violations | `clean`, 0 violations | `clean`, 0 violations |
| `klt lvs` | `match`, 9/9 devices, 9/9 nets, body verification `verified` | `mismatch`, informational | `mismatch`, informational |
| Foundry main table: `pSD.c1` / `Cnt.g2` | 0 / 0 | 0 / 0 | 0 / 0 |
| Foundry main table, every marker | `LU.b` x2 | none | none |
| Foundry `sg13g2_maximal` | `Act.c` 9, `Gat.c` 11, `NW.d` 20, `NW.e` 20 | `Rsil.a` 4, `Rsil.e` 8, `Rsil.f` 4 | `Rsil.a` 12, `Rsil.e` 24, `Rsil.f` 12 |

The curated `clean` is a statement about the curated deck alone. On
`latch_cml` and `clk_buf_quad` the foundry main table now reports nothing; its
`sg13g2_maximal` markers are the stricter runset's, on the resistor bodies
(the superseded record traces them to `klt gen res_array`'s default bodies).
On `lvl_cml2cmos` the main table's one marker, `LU.b` (7.2 latch-up: every
N+Activ in PWell within 20 um of a substrate tie; the flagged nfet source/drain
sits at x = 27-35 um, the cell's one strap at x = 0.5-2 um), predates this
record and is tracked in #363.

| Cell | GDS sha256 |
|---|---|
| `lvl_cml2cmos.gds` | `a061f6353b4d161916a5252647968b39e055eadebb3f612e1f38b284f2d9fd34` |
| `latch_cml.gds` | `0e15b42d3c0325fbd89900b41cbc83a4bb16e5b9c6b60626a5ae86a977362fc4` |
| `clk_buf_quad.gds` | `d271ea4468f950492b6d4fedf724473f8100d43cba4db7f1ac39b69e278fc21a` |

## What stands in for an LVS match

As in `2026-12-10-t062418-3d7836c`: no engine at the klt 0.9.0 pin extracts
`npn13G2`, so `latch_cml/lvs.report.json` and `clk_buf_quad/lvs.report.json`
are written for information only and gate nothing (`ANALOG_DRC_CELLS` lists
both; `analog_drc_verify` is their gate). Stand-ins, in `compose_routed_cell`,
re-run on this record: `assert_plan_is_netlist` (`latch_cml`: 10 devices, 26
terminals, 12 nets, 8 ports; `clk_buf_quad`: 20 devices, 48 terminals, 18
nets, 10 ports), `assert_plan_followed` (every planned leg drawn as planned),
`assert_blocks_disjoint` (11 and 21 blocks, 0 overlaps) and
`assert_nets_connected` (`latch_cml`: 12 nets, 29 pins on 12 components;
`clk_buf_quad`: 18 nets, 53 pins on 18 components: no open, no short).

## Not claimed

No foundry-deck `clean` for `lvl_cml2cmos`: see `LU.b` above. The plain `R`
devices of `rx_top.spice` are drawn as default `res_array` bodies, their SPICE
values not drawn. No extraction, capacitance, or 5 GHz claim (#94); no T1 item
4 (analog) claim: partition-level LVS is #128. `ctle` stays with #127. The
item-2 attestations are not regenerated in this record.

Provenance: klt 0.9.0 (the repo pin) with KLayout 0.30.14 for the curated
reports, against the tested 0.30.12 (`klayout_version_mismatch: true`;
verdicts unaffected); KLayout 0.30.12 for the foundry deck.

**Erratum (2026-12-11, commit 3e290fe).** This record pins `design/rx/netlists/lvl_cml2cmos.spice` at SHA-256 `802fe8bcc7f3bb904d6b716b04c920826d3ad6d0f53f5d9a2e7f9d8612226175`. The revised converter at `3e290fe` has SHA-256 `bf35af1ab41c1963d609a56333486401e582b6fdbfc6b15d0d7bd05072ebed35`. The LVS report compares the archived layout with the original MOS reference. The HBT pair, collector loads and CMOS inverter need a new layout and physical verification.
