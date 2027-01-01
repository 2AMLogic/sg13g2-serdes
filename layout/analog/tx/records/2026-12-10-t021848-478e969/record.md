# TX core record, 2026-12-10 (source commit 478e969, directory `t021848`)

Append-only. Re-run with `layout/analog/tx/scripts/tx-core-regen.sh` into a new
dated directory, then `scripts/analog-lvs-regen.sh tx` for the per-cell
evidence. Supersedes `2026-12-08-t1401-52523be` as the newest TX record. New
here: `mux2to1_cml` (MOS + HBT + MIM caps + resistors) is routed from an
explicit per-net route plan (issue #127, `gen_tx_core.build_mux_routed`), so
every TX cell is now composed from a plan. The other five cells keep their
plans; their DRC (+ LVS for the CMOS pair) evidence is re-run here, all clean.

## `mux2to1_cml` (23 devices, 10 ports, 21 nets)

The subckt carries the two CML mux halves plus the shared load group
(`XRLn`, `XRLp`, `XRSm`, net `vlm`).

Floorplan: two self-contained halves, `a` (`ckp`, `dap` / `dan`) and `b`
(`ckn`, `dbp` / `dbn`), the same plan with `b` 32 um below `a`. One half, west
to east: the coupling capacitor `XCc` (mirror_x, bottom plate east); inverter 1
(`XMN1` with `XMP1` mirrored above it, gates joined, drains on a lane);
inverter 2 (`XMN2` / `XMP2`); the NWell strip with its tie; then the HBT row
`XQ1` (outn) | `XMT` (tail nfet) | `XQ2` (outp) with the tail resistor `XRs`
(mirror_y, its vss end low) east of it. The feedback resistor `XRf` runs above
the pfets: its `mid` end drops onto the inverter-1 drain lane, its `nc` end
returns on a Metal3 run over it to the capacitor. The load group sits below
half `b`: `XRLn` and `XRLp` (both mirror_x, B ends west) either side of the
`outp` lane, `XRSm` east of both. Cell bbox `[-3.3, -74.6, 138.423, 21.22]` um.

Planes: metal2 = the vertical lanes (`mid`, `sq`, `e`, `outn`, `outp`) and the
tie risers of `vdd`; metal3 = the long runs (`vdd` trunk and its lane between
the halves and down to `XRSm`, the `vss` trunks, `s`, `nc`, `vlm`). `sq`
crosses the `outn` lane, so it runs its horizontal on Metal3 (plane change at
both corners). One NWell per half, each with its own tie (`TIE_VDD`,
`TIE_VDD_B`); one substrate tie (`TIE_VSS`) joined to both halves by the `vss`
trunks and a vertical west of the cell. `ckp`, `ckn`, `dap`, `dan`, `dbp`,
`dbn` are single-terminal nets labelled on their device port (nothing to
route).

| Item | `mux2to1_cml` |
|---|---|
| Nets / devices / ports | 21 / 23 / 10 |
| Nets routed / pin-only | 15 / 6 |
| Drawn-metal gate | 21 nets, 63 pins, 21 components (no open, no short) |
| Substrate ties / well ties / merged NWell polygons | 1 / 2 / 2 |
| DRC `klt drc --deck sg13g2` | `clean`, 0 violations (bound to the GDS by hash) |
| LVS `klt lvs` | `mismatch`, informational (see below) |

`mux2to1_cml.gds` sha256
`66f1c1f32b51302c96e2bba8f5ba651b241f991a829c2cfb7b114edf4e71ebd0`.

Generator change outside the plan: `layout_common.assert_plan_is_netlist` now
accepts a second well-tie strap on a rail named `TIE_<rail>_<tag>`
(`TIE_VDD_B`); it must still tap its own rail.

## What stands in for an LVS match

As for `bias`, `predriver` and `driver_ffe` (`2026-12-08-t1401-52523be`): no
engine at the klt 0.9.0 pin extracts `npn13G2`, so
`mux2to1_cml/lvs.report.json` is written for information only and gates
nothing (`ANALOG_DRC_CELLS` lists the cell; `analog_drc_verify` is its gate).
Stand-ins, in `compose_routed_cell`: `assert_plan_is_netlist` (23 devices,
60 terminals, 21 nets, 10 ports checked terminal by terminal),
`assert_plan_followed` (every planned leg drawn) and `metal_components` +
`assert_nets_connected` on the composed GDS.

## Negative controls (scratch copies of this record's GDS; not committed)

`metal_components` count on `mux2to1_cml.gds`: 119 as drawn.

- **Open.** Subtract a 2 x 1 um window from the Metal3 `vdd` lane east of the
  cell (x about 138, y about -30): 120 components.
- **Short.** Insert one Metal2 bar (x 14-30.5 um, y -14 um) across the `outn`
  lane and half `b`'s `mid` lane: 118 components.

## What is not routed here

The three RX HBT cells, the pad cells, the top-level interconnect and the
core-to-pad seam stay with #127; partition-level LVS stays with #128. No
capacitance, parasitic or 5 GHz claim is made (#94). The item-2 attestations
are not regenerated in this record.

Provenance: klt 0.9.0 (the repo pin), KLayout 0.30.14 against the tested
0.30.12 (`klayout_version_mismatch: true`; verdicts unaffected).

## Erratum (2026-12-10, PR #365)

Every DRC `clean` above and in this record's `drc.report.json` files is a `klt
drc --deck sg13g2` verdict and held only under that curated deck, which
transcribes none of the foundry's implant-enclosure rules. Under the PDK's own
deck (IHP-Open-PDK v0.3.0 `run_drc.py`, main table, `--run_mode=flat
--no_density --mp=1`) the substrate-tie strap this record draws in `bias`,
`driver_ffe`, `ffe_en`, `mux2to1_cml`, `predriver` and `tx_lvl_cml2cmos` -- pSD
coincident with its Activ -- fails `pSD.c1` (min. pSD enclosure of P+Activ in
PWell, 0.03 um; 4 markers) and `Cnt.g2` (min. pSD overlap of Cont on pSD-Activ,
0.09 um; 2 markers): re-measured 2026-12-10, 4 + 2 on each cell named. The same
run reports further main-table markers on the CMOS cells among them (`LU.b`),
tracked in #363.

The original text and the reports above are left as written. The strap now
draws its pSD 0.03 um outside its Activ (commit 746309f, PR #365), and the records
`layout/analog/rx/records/2026-12-10-t073213-746309f` and
`layout/analog/tx/records/2026-12-10-t073249-746309f` re-record these cells
with a `foundry-drc.report.json` beside the curated reports: `pSD.c1` and
`Cnt.g2` at 0.

## Erratum (2026-12-11, PR #378)

The IHP-Open-PDK v0.3.0 main-table rerun confirmed 4 `LU.b` and 1,168 off-grid markers in `ffe_en`, 40 off-grid markers in `mux2to1_cml`, and 2 `LU.b` markers in `tx_lvl_cml2cmos`.
The regenerated record clears these findings.
[PR #378](https://github.com/2AMLogic/sg13g2-serdes/pull/378) · [Regenerated TX record](../2026-12-11-t043242-c1456fd/record.md)

## Erratum (2026-12-27, issue #336, PR #491, commit 5689840b)

The `design/tx/netlists/mux2to1_cml.spice` sha256 `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` cited in this record are the **8 µm** revisions: both second-inverter NMOS devices of `mux2to1_cml` were `w=8u`. Commit `5689840b` (2026-12-27, *fix(tx): adopt the 6 µm second-inverter NMOS in the mux cell*; issue #336, the operator ruling of 2026-12-03 on DR-015) narrows `XMN2a` and `XMN2b` to 6 µm. The change is substantive, not a comment edit; no other device changes. The only other changed lines are header comments (a new `** klt-netlist-inputs:` line and the `** sch_path:` / `** sym_path:` paths).

    -XMN2a sqa mida vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2a sqa mida vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1
    -XMN2b sqb midb vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2b sqb midb vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1

Cited -> committed (`5689840b`):

- `design/tx/netlists/mux2to1_cml.spice`: `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` -> `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e`

The citation is the `reference_sha256` this record's `mux2to1_cml/lvs.report.json` records for `design/tx/netlists/mux2to1_cml.spice`, the standalone reference subcircuit that report compares against. The GDS in this record remain the 8 µm layouts and the report keeps its recorded reference hash; it describes the 8 µm cell. The newest TX record, `layout/analog/tx/records/2026-12-27-t192607-5689840b/`, is generated from the 6 µm netlist (`3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e`), reads `XMN2a` and `XMN2b` back at 6 µm and carries the per-cell DRC and LVS evidence for the adopted cell.

Nothing in this record was re-simulated and no number in it changes. The original text is left as recorded.

## Erratum (2026-12-31, issue #520)

Issue #520 widens the first squarer inverter of `mux2to1_cml` (`XMP1a`/`XMP1b` 8 to 12 µm, `XMN1a`/`XMN1b` 4 to 6 µm), so the following pinned inputs changed. The change is substantive.

- `design/tx/netlists/mux2to1_cml.spice`: `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e` -> `b3642d0421fc2cd406e0d3da4fb4b4382678f87d8e8e5e651afb8fa7eee55da6`

The figures in this record describe the cell and files as they were at its cited hashes. Nothing here was re-simulated and the original text is unchanged. Evidence for the current cell at 0.400 Vpp is in `sim/tx/records/20261231-074500-30b4148a-mux-inv1/`.
