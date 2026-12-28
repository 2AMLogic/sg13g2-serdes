# HBT terminal-landing record, 2026-12-05 (source commit f99fd49)

Append-only. Re-run with `layout/analog/hbt-landing/regen.sh` into a new
dated directory. Question behind #127 (route the placed analog cells): at the
pinned klt 0.9.0, can `klt gen-compose` draw a planned leg onto an `npn13G2`
terminal? Seven of the nine cells #127 still has to route have HBT terminals,
and the RX generator leaves every net with an HBT terminal unrouted for the
reason the `plain` run reproduces.

## Probe

One `klt gen bjt_array` block (npn13G2, 1 row x 1 col, `add_collector_ring:
false`, 6.7 x 7.11 um) and three `klt gen res_array` blocks east of it; three
nets, one planned leg each (C, E and B to a resistor's A pad), all on
`metal2`, 0.2 um, fanned out east without mutual crossings. Two modes, same
leg shapes:

- `plain`: each leg starts at the block's own Metal1 port (`Q1_C`, `Q1_E`,
  `Q1_B`).
- `stubs`: before composition the generator extends the C and B pads east with
  Metal1 (`[4.0, 4.26, 6.3, 4.66]` and `[4.0, 2.0, 6.3, 2.38]` um; ports
  `C_X` (6.0, 4.46) and `B_X` (6.0, 2.19) at their far ends) and declares
  `E_M2` (3.35, 3.325) on the emitter's own Metal2 bar.

## Block terminal geometry (`block_geometry.json`, read back from `q.gds`)

| Terminal | Metal1 pad (um) | Port (x, y) |
|---|---|---|
| C | `[2.425, 4.34, 4.275, 4.58]` | `Q1_C` (3.355, 4.46) |
| E | `[3.0, 2.545, 3.7, 4.1]`, carrying 8 via1 and the block's only Metal2 bar `[2.425, 2.545, 4.275, 4.1]` | `Q1_E` (3.35, 3.325) |
| B | `[2.375, 2.07, 4.325, 2.31]` | `Q1_B` (3.355, 2.19) |

The emitter's Metal2 bar ends 0.24 um below the C pad and begins 0.235 um
above the B pad.

## Result (`summary.json`)

| Mode | C leg | E leg | B leg | `klt drc --deck sg13g2` |
|---|---|---|---|---|
| `plain` | rejected: drawn metal comes within 0.15 um of block `Q`'s own geometry on (10, 0), `metal2.space.1` | drawn | rejected: within 0.055 um and within 0.145 um of block `Q`'s own geometry on (10, 0), `metal2.space.1` | `violations`: 8 x `via1.space.1`, all in `npn13G2_base_CDNS_675179387640` |
| `stubs` | drawn | drawn | drawn | `clean`, 0 violations |

Each rejected leg is listed twice in `compose.response.json` (the router's
two attempts). Unrouted nets: `plain` `n_C`, `n_B`; `stubs` none. The
`plain` markers sit in the foundry cell's own via array (source path
`Q__probe_Q / npn13G2 / npn13G2_base_CDNS_675179387640`, x 3.05-3.445 um,
y 3.21-3.23 um).

Provenance: klt 0.9.0 (`5dbbad05ff42`, the repo pin) from the repo `.venv`;
KLayout 0.30.14 against the tested 0.30.12 (`klayout_version_mismatch:
true`, the same engine note as the 2026-11-23 per-cell records); deck content
hash `sha256:1c95db40596afc5412e216009bcf0b775d1d74895b32738447eccbc76336dd15`.
Each DRC report's `provenance.input.content_hash` is the sha256 of that
mode's `probe.gds` (`plain` `cdcf0693c3baef16...`, `stubs`
`27ae47bd7db0f5e2...`).

## Reading

1. At the pin a planned leg cannot land on an `npn13G2` C or B pad from
   Metal2: the landing does not clear the emitter's Metal2 bar, and the router
   rejects the leg whatever its waypoints (the rejection names the block's own
   geometry, not another net). A hand-pinned plane does not change this, so it
   is independent of the automatic layer-assignment search
   (`2AMLogic/klayout-tools#1962`, closed 2026-12-05).
2. The one `plain` leg the router draws, onto E, is the via drop into the
   foundry cell's own via array that `layout/README.md` records from the
   2026-11-11 analog top (826 markers there, 8 here): the same defect by plan
   as by search.
3. With generator-drawn Metal1 terminal extensions and a port on the emitter's
   Metal2 bar, all three legs are drawn and the deck is clean on the result:
   HBT-terminal nets are routable at the pin from an explicit plan. The stubs
   belong to the device-to-`klt gen` mapping of each generator.

## What this record does not claim

Not a cell: one transistor and three resistors, no tie straps, no LVS, no
extraction, no matching or parasitic claim. `clean` is within the curated
deck's scope only (`coverage` in each report). It routes no cell of #127 and
changes no generator record; it is the landing step of the per-cell recipe in
`layout/README.md`. Only a 1 x 1 block is probed: whether a multi-column
(`Nx` > 1) block exposes the same pad geometry per column is not shown here.
