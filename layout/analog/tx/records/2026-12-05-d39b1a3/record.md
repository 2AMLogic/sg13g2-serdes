# TX core record, 2026-12-05 (source commit d39b1a3)

Append-only. Re-run with `layout/analog/tx/scripts/tx-core-regen.sh` into a new
dated directory, then `scripts/analog-lvs-regen.sh tx` for the per-cell
evidence. Supersedes `2026-11-23-4e3c174` as the newest TX record. New here:
`ffe_en` is routed from an explicit per-net route plan (issue #127), with
per-cell DRC + LVS evidence. `tx_lvl_cml2cmos` keeps its plan unchanged: this
record's GDS draws the same geometry as the 2026-11-23 record (the bytes differ
only by the stream's timestamp), and its evidence is re-run under the wider
resistor compare below. The other four cells are shelf-packed as before:
**placement and pins only, no routing**.

## `ffe_en`: the plan

Every planned leg is drawn as planned: 23 planned legs over 12 nets, 0
unrouted legs in `ffe_en/compose.response.json`, enforced by
`layout_common.assert_plan_followed` at generation time.

Three identical slices along x, each a pure translation of the last by one
resistor pitch (39.552 um):

- the inverter: nfet `XMNi` in row A (y = 0), pfet `XMPi` above it with
  gen-compose `orientation: mirror_y`, so the pfet's gate pad faces the nfet's
  and `en` is one straight 1.77 um vertical;
- the enable pull-down `XMNd` east of it: `enb` leaves the inverter east to a
  lane between the two, `vbp` leaves `XMNd` east to a lane of its own;
- the bias resistor `XRb` above the channel, both terminals on its west edge.

The three pfet wells and the well-tie strap merge into one NWell strip under
the vdd trunk; the substrate-tie strap hangs below row A's west end. Planes:
metal2 = `vss`, `en*`, `enb*`, `vbp*`; metal3 = `vdd`, `vbn`. Each `vbp` lane
(metal2) crosses both metal3 trunks on its way to its resistor's top-west
terminal, and `vbn` rides metal3 so its stubs into the resistors' bottom-west
terminals pass under those lanes. Cell bbox `[0.45, -6.55, 125.656, 26.8]` um.

| Item | `ffe_en` | `tx_lvl_cml2cmos` |
|---|---|---|
| Planes | metal2: `vss, en0..2, enb0..2, vbp0..2`; metal3: `vdd, vbn` | metal2: `vss, s, d1, o1, out`; metal3: `vdd, vbm` |
| Route length | vdd 132.1, vss 123.2, vbn 89.5, vbp 27.8 each, en 1.8 each, enb 11.2 each um | vdd 106.3, vss 73.6, s 24.5, d1 27.3, o1 59.1, vbm 111.4, out 15.2 um |
| Body ties / well | 1 substrate tie, 1 well tie, 1 merged NWell polygon, enforced before the GDS is written | same |
| DRC | `ffe_en/drc.report.json`: `status: clean`; `.provenance.input.content_hash` is the sha256 of `ffe_en.gds` in this record | `tx_lvl_cml2cmos/drc.report.json`: `status: clean`; bound to `tx_lvl_cml2cmos.gds` the same way |
| LVS | `ffe_en/lvs.report.json`: `status: match`, devices 12/12, nets 12/12, 9 top-level pins anchored; layout hash is that GDS, reference hash is `design/tx/netlists/ffe_en.spice`; `power_connectivity.status: unchecked` | `status: match`, devices 9/9, nets 9/9, 5 pins anchored; bound to its GDS and `design/tx/netlists/tx_lvl_cml2cmos.spice` the same way |
| Evidence gates | `scripts/check-ci.sh fresh` axes 7-8 and `scripts/check-analog-lvs-fresh.sh` (also with `--rerun`) select this (newest) record first and bind both reports to its GDS and the reference | same |

Engine note: KLayout 0.30.14 against the tested 0.30.12
(`klayout_version_mismatch: true`); verdicts unaffected. Provenance: klt 0.9.0
(`5dbbad05`, the repo pin), deck content hash
`sha256:1c95db40596afc5412e216009bcf0b775d1d74895b32738447eccbc76336dd15`.
`ffe_en.gds` is `be76ff32ed1f7e3eaed3c5c087a0bbb913d7b85f55707764d8fed57821a37f34`,
`tx_lvl_cml2cmos.gds` is
`e32bfefd6789762019a896bbab7e19c7fe4ee652653a5e74d2f711eeee4d2400` (sha256).

## What the `ffe_en` LVS match verifies, and what it does not

The request carries `combine_devices: true` and
`compare_parameters: {"rsil": ["W", "L"]}` with `parameter_tolerance: 0.00002`
(`ffe_en/lvs.request.json`). Until now a drawn resistor was paired on
topology alone (`2026-11-23-4e3c174/record.md`: zero parameters compared for
its `rppd`), and that record's addendum asked for this at the next
regeneration. `tx_lvl_cml2cmos` requests the same for its `rppd`, with no
tolerance (`compared: ["L", "W"]`, exact).

- **Topology.** 12 devices on each side: three `sg13_lv_pmos` (w = 1 um), three
  `sg13_lv_nmos` (w = 2 um), three `sg13_lv_nmos` (w = 0.5 um), three `rsil`;
  12 nets. Every pfet body is on `vdd` and every nfet body on `vss` through the
  tie straps (the well-tie control below).
- **MOS W/L** are compared by default at klt 0.9.0 and stay exact under the
  tolerance: shrinking `XMNd0`'s drawn W from 2.0 to 1.5 um (scratch copy)
  flips the verdict to `mismatch` (`device.property: 'w_um' differs`).
- **Resistor W and L** are compared (`device_parameter_coverage`:
  `compared: ["L", "W"]`). W agrees with no tolerance spent on it. L is
  285.696 um against the reference 285.7 um: `res_array` draws the `rsil` as
  8 series segments and snaps each to its grid (35.712 um; the generator
  reports "one or more dimensions were rounded to the technology grid"), so
  the chain is 4 nm, or 0.0014%, short. The report carries three
  `device.parameter_tolerated` entries for it; the tolerance is the relative
  0.00002 (5.7 nm on this length), just above that shortfall.
- **Not verified: the resistance.** The reference `rsil` comes from a
  subckt call, so its `R` is a literal placeholder and is excluded from the
  compare (`device.placeholder_value`); the layout side reports
  R = 999.46 ohm by the deck's 7 ohm/sq sheet rho, an extracted figure, never
  a measurement. `combine_devices` folds the 8 drawn segments into one device
  and charges the model's 4.5 ohm head term once, so by the report's own
  disclosure (`device.series_fold_offset_absorbed`) 31.5 ohm, 3.15% of that
  R, that the drawn chain carries is not charged to the compare. In other
  words the schematic's single 285.7 x 2 um `rsil` is drawn as an 8-segment
  serpentine with 7 joints, and LVS does not check the two against each other
  in resistance. The drawn body is the `generic` poly flavour (`res_array` has
  no `rsil` flavour at 0.9.0), which the curated deck recognises as `rsil`.

## Negative controls (scratch copies of this record's `ffe_en.gds`)

Each control re-ran this record's `lvs.request.json` (absolute paths,
reference unchanged, pinned klt 0.9.0 / KLayout 0.30.14) on a perturbed copy
under /tmp; the un-perturbed base copy reported `match` 12/12 devices, 12/12
nets before the controls. Scratch files are not committed.

- Remove one device instance (`XMNd1`; separately `XRb2`): `mismatch`
  (11 devices on the layout side).
- Erase every Metal3 (30/0) shape: 2 polygons, `vdd` and `vbn`: `mismatch`
  (17 layout nets).
- Erase every Metal2 (10/0) shape: 17 polygons: `mismatch` (37 layout nets).
- Erase the one Metal2 polygon that carries `enb1`: `mismatch` (13 layout
  nets, `net.split`).
- Remove the well-tie strap instance: `mismatch` (13 layout nets): the tie is
  what puts the three pfet bodies on `vdd`.
- DRC: copy every Via1 (19/0) shape 0.10 um east: `violations`, 35
  `via1.width.1` markers, so `clean` is not vacuous for this deck on this GDS.

## The shelf-packed cells

`bias` and `driver_ffe` draw the same geometry as the 2026-11-23 record.
`mux2to1_cml` and `predriver` are re-emitted from the current
`design/tx/netlists/tx_top.spice` and carry the series resistors `XRSm` and
`XRS` that `bad094e` (2026-11-23, "return predriver and mux loads through a
series resistor below the rail") added to the netlist after that record was
generated: the previous record's two cells were stale against the netlist.
Their other devices are unchanged and re-packed around the new ones
(`predriver` grows from 106.4 to 113.65 um wide). All four remain placement
and pins only, no routing, no DRC/LVS claim.

## What is not routed here

`bias`, `mux2to1_cml`, `predriver`, `driver_ffe`, the top-level interconnect
and the core-to-pad seam stay with #127; partition-level LVS stays with #128.
No claim that T1 item 4 (analog) is met.

## Erratum (2026-12-10, PR #365)

Every DRC `clean` above and in this record's `drc.report.json` files is a `klt
drc --deck sg13g2` verdict and held only under that curated deck, which
transcribes none of the foundry's implant-enclosure rules. Under the PDK's own
deck (IHP-Open-PDK v0.3.0 `run_drc.py`, main table, `--run_mode=flat
--no_density --mp=1`) the substrate-tie strap this record draws in `ffe_en` and
`tx_lvl_cml2cmos` -- pSD coincident with its Activ -- fails `pSD.c1` (min. pSD
enclosure of P+Activ in PWell, 0.03 um; 4 markers) and `Cnt.g2` (min. pSD
overlap of Cont on pSD-Activ, 0.09 um; 2 markers): re-measured 2026-12-10, 4 +
2 on each cell named. The same run reports further main-table markers on the
CMOS cells among them (`LU.b`), tracked in #363.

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
