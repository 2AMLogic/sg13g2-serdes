# TX core record, 2026-12-08 (source commit 52523be, directory `t1401`)

Append-only. Re-run with `layout/analog/tx/scripts/tx-core-regen.sh` into a new
dated directory, then `scripts/analog-lvs-regen.sh tx` for the per-cell
evidence. Supersedes `2026-12-08-be27689` as the newest TX record. New here:
`driver_ffe` (HBT) is routed from an explicit per-net route plan (issue #127,
`gen_tx_core.build_driver_ffe_routed`). `tx_lvl_cml2cmos`, `ffe_en`, `bias` and
`predriver` keep their plans (their DRC + LVS / DRC evidence is re-run here).
`mux2to1_cml` is shelf-packed as before: **placement and pins only, no
routing, no DRC/LVS claim.**

Directory name: the newest record is chosen by name (`latest_record_dir`, a
plain sort), and a same-day record whose short sha sorts below `be27689`
(`52523be`) would not be selected, so the freshness gates and the evidence
regen would write into / read the older record. The `t1401` infix (UTC time)
makes this one sort after it. Observation only: a same-day tie-break by sha is
arbitrary; not changed here.

## `driver_ffe` (18 devices, 12 ports, 20 nets)

Floorplan: four predriver-style rows stacked south to north at a 24 um pitch,
all centred on one x. Row 0 is the main pair (`XQM1` outn, tail `XQTM`, `XQM2`
outp, Nx=8); rows 1-3 are the FFE taps (`XQPkb` outn, tail `XQTPk`, `XQPka`
outp, Nx=1, k = 0..2). Each tail resistor (`XREM`, `XREPk`) sits below its tail
HBT. The load resistors `XRT2` (outn, `mirror_x` so its B end faces west) and
`XRT1` (outp) sit above the rows with their vdd ends facing; the substrate tie
is below the main row's resistor. Cell bbox `[-3.1, -28.05, 217.9, 139.9]` um.

Planes: metal2 = `outn` (lane west of the rows), `outp` (lane east), and each
row's `e` / `et` nets, as in `predriver`; metal3 = `vdd` (between the loads),
`vss` (one vertical east of every tail resistor, a leg to each resistor's B)
and the tap bases `pin` / `pip` (each tap's base leg leaves its block on
metal2 and changes plane at a lane next to the output lanes, so no metal2
output leg meets it). `inp`, `inn`, `vbn`, `vbp0..2` are single-terminal nets
labelled on the base ports of their HBT (nothing to route).

| Item | `driver_ffe` |
|---|---|
| Nets / devices / ports | 20 / 18 / 12 |
| Nets routed / pin-only | 14 / 6 |
| Drawn-metal gate | 20 nets, 53 pins, 20 components (no open, no short) |
| Substrate ties | 1 (no well: HBT / resistor cell) |
| DRC `klt drc --deck sg13g2` | `clean` (bound to the GDS by hash) |
| LVS `klt lvs` | `mismatch`, informational (see below) |

`driver_ffe.gds` sha256
`087db7efaac385e0ab030503f1c16decb9761b315af0a9d75fa6a5fac951582b`.

## What stands in for an LVS match

As for `bias` and `predriver` (`2026-12-08-be27689/record.md`): no engine at
the klt 0.9.0 pin extracts `npn13G2`, so `driver_ffe/lvs.report.json` is written
for information only and gates nothing (`ANALOG_DRC_CELLS` in
`scripts/analog-cell-evidence-lib.sh` now lists the cell; `analog_drc_verify`
is its gate, in `analog-lvs-regen.sh`, `check-analog-lvs-fresh.sh` and
`check-ci.sh fresh`). The gates that stand in for it, in `compose_routed_cell`:
`assert_plan_is_netlist` before composing (the plan is the netlist terminal by
terminal), `assert_plan_followed` (every planned leg drawn), then
`metal_components` + `assert_nets_connected` on the composed GDS. The resistor
class parameters are not compared by the LVS run either (`rsil` area / perimeter
secondary, reported as a warning).

## Negative controls (scratch copies of this record's GDS; not committed)

`metal_components` component count on `driver_ffe.gds`: 108 as drawn.

- **Open.** Subtract a 1 x 1 um window from the Metal3 `vss` vertical (x about
  125.9, y about 30.5): 109 components.
- **Short.** Insert one Metal2 bar across the `outn` and `outp` lanes in the
  gap above the top row (y 83-84 um): 107 components.

## What is not routed here

`mux2to1_cml`, the three RX HBT cells, the pad cells, the top-level
interconnect and the core-to-pad seam stay with #127; partition-level LVS stays
with #128. No capacitance, parasitic or 5 GHz claim is made (#94). The item-2
attestations are not regenerated in this record.

Provenance: klt 0.9.0 (the repo pin), KLayout 0.30.14 against the tested
0.30.12 (`klayout_version_mismatch: true`; verdicts unaffected).

## Erratum (2026-12-10, PR #365)

Every DRC `clean` above and in this record's `drc.report.json` files is a `klt
drc --deck sg13g2` verdict and held only under that curated deck, which
transcribes none of the foundry's implant-enclosure rules. Under the PDK's own
deck (IHP-Open-PDK v0.3.0 `run_drc.py`, main table, `--run_mode=flat
--no_density --mp=1`) the substrate-tie strap this record draws in `bias`,
`driver_ffe`, `ffe_en`, `predriver` and `tx_lvl_cml2cmos` -- pSD coincident
with its Activ -- fails `pSD.c1` (min. pSD enclosure of P+Activ in PWell, 0.03
um; 4 markers) and `Cnt.g2` (min. pSD overlap of Cont on pSD-Activ, 0.09 um; 2
markers): re-measured 2026-12-10, 4 + 2 on each cell named. The same run
reports further main-table markers on the CMOS cells among them (`LU.b`),
tracked in #363.

The original text and the reports above are left as written. The strap now
draws its pSD 0.03 um outside its Activ (commit 746309f, PR #365), and the records
`layout/analog/rx/records/2026-12-10-t073213-746309f` and
`layout/analog/tx/records/2026-12-10-t073249-746309f` re-record these cells
with a `foundry-drc.report.json` beside the curated reports: `pSD.c1` and
`Cnt.g2` at 0.

## Erratum (2026-12-11, PR #378)

The IHP-Open-PDK v0.3.0 main-table rerun confirmed 4 `LU.b` and 1,168 off-grid markers in `ffe_en` and 2 `LU.b` markers in `tx_lvl_cml2cmos`.
The regenerated record clears these findings.
[PR #378](https://github.com/2AMLogic/sg13g2-serdes/pull/378) · [Regenerated TX record](../2026-12-11-t043242-c1456fd/record.md)
