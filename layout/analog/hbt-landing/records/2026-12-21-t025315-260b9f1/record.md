# HBT terminal-landing record, 2026-12-21 (source commit 260b9f1)

Append-only. Re-run of `layout/analog/hbt-landing/probe_hbt_landing.py`
(`regen.sh`) at the pinned klt 0.10.0 (`9152898a2cde`, since #425), for
issue #194: what the pin's `gen-compose` via-crowding rejection (upstream
`2AMLogic/klayout-tools#5398`, PR #5399) does to the one leg the klt 0.9.0
record of 2026-12-05 drew into the foundry cell's via array. Same probe, same
modes, same leg shapes as `records/2026-12-05-f99fd49`; that record is
unchanged and stays the klt 0.9.0 reading.

## Result (`summary.json`)

| Mode | C leg | E leg | B leg | `klt drc --deck sg13g2` |
|---|---|---|---|---|
| `plain` | rejected: within 0.15 um of block `Q`'s own geometry on (10, 0), `metal2.space.1` | **rejected**: draws a via cut on (19, 0) at (3.35, 3.325) within 0.018 um of block `Q`'s own via cuts, `via1.space.1` | rejected: within 0.055 um and within 0.145 um on (10, 0), `metal2.space.1` | `clean`, 0 violations |
| `stubs` | drawn | drawn | drawn | `clean`, 0 violations |

`plain` unrouted nets: `n_C`, `n_E`, `n_B` (klt 0.9.0: `n_C`, `n_B`). No
`plain` leg is drawn, so `probe.gds` carries the block's 8 Via1 cuts and
nothing outside them (klt 0.9.0: 10, the extra two being the E drop at
(3255, 3230, 3445, 3420) nm inside the array and the `RE` landing at
(40115, 8405, 40305, 8595) nm). `stubs` is unchanged from klt 0.9.0.

Provenance: klt 0.10.0 (`9152898a2cde84ba0ec2d95b1053ba3274053108`) from the
repo `.venv`; KLayout 0.30.14 against the tested 0.30.13
(`klayout_version_mismatch: true`); deck content hash
`sha256:9ba87a3f12dbc2349064c47b6805ba9166b0cec1d09e807789f754f81222e3d1`.
The `plain` block `q.gds` is byte-identical to the 2026-12-05 record's
(sha256 `d5722118fa99b948d3f8d5f2817e692687c1796164fa11fa3793b06e6989a56d`);
the compose request differs only in the generator report's provenance.

## Reading

1. Reading 2 of the 2026-12-05 record no longer holds at the pin: the E leg
   is not drawn. `gen-compose` refuses the via drop at the `Q1_E` port
   because the cut would sit 18 nm from the foundry cell's own Via1 cuts, and
   names the block's own via array in the reason. The via drop into
   `npn13G2`'s via array that `layout/README.md` records from the 2026-11-11
   analog top is now refused at generation rather than left for `klt drc` to
   attribute to the foundry cell. The full account, including upstream's
   1 x 2 case at both klt versions:
   `layout/pin-records/2026-12-21-t025050-260b9f1/record.md`.
2. Readings 1 and 3 stand: a planned metal2 leg cannot land on an `npn13G2`
   C or B pad (unchanged `metal2.space.1` rejections), and with
   generator-drawn Metal1 extensions and a port on the emitter's Metal2 bar
   all three legs draw and the deck is clean -- the `stubs` landing the
   recipe's `hbt_terminal_bridges` step uses, unaffected by the new check.

## What this record does not claim

As the 2026-12-05 record: not a cell, no LVS, no extraction, `clean` within
the curated deck's scope only, 1 x 1 block only. It re-routes no cell and
changes no generator record.
