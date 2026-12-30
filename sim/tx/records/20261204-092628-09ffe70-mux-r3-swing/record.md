# TX mux collector peaks versus clock drive at 1.320 V

At 0.300 Vpp per clock input, both production mux collectors exceed the 1.320 V R3 ceiling at `ss_wcs`, 1.320 V, −40 °C. The finest transient gives **1.32028 V on each collector** over 6–10 ns. The exceedance persists across all three solver settings. All seven previously marginal samples stay below R3 at their original drives. The smallest headroom among those samples is **0.09 mV**, at `sf_typ`, −40 °C, 0.200 Vpp. The operating range remains open pending design correction or an operator disposition. [Issue #338](https://github.com/2AMLogic/sg13g2-serdes/issues/338) · [R3 ruling in #249](https://github.com/2AMLogic/sg13g2-serdes/issues/249)

## Recheck of the reported samples

The bench drives complementary 5 GHz clocks about 0.6 V with 20 ps edges. Each drive starts a separate 10 ns schematic simulation from the production bench's initial conditions. The mux drives the production predriver with 20 fF on each predriver output. The R3 observable is the maximum voltage to ground at each mux collector, `mp` (outp) and `mn` (outn), from 6 to 10 ns. The same nodes are also measured separately over 6–8 and 8–10 ns. The low-supply switching criterion is tracked in [#336](https://github.com/2AMLogic/sg13g2-serdes/issues/336).

| Setting | Transient card | reltol | abstol (A) | vntol (V) |
|---|---|---:|---:|---:|
| Base | `.tran 2p 10n` | 1e−3 (default) | 1e−12 | 1e−6 |
| Medium | `.tran 2p 10n 0 0.5p` | 1e−4 | 1e−13 | 1e−7 |
| Fine | `.tran 2p 10n 0 0.1p` | 1e−5 | 1e−14 | 1e−8 |

Each pair below gives outp / outn in mV. Spread is the largest minus smallest reading for each collector across the three settings. Headroom is 1320 mV minus the highest reading on either collector at any setting. All 16 base readings reproduce the source reports. At 100 mVpp the `ss_wcs` cold corner had an overall timing error in that sweep, but both collector measurements were available. [Source reports on PR #315](https://github.com/2AMLogic/sg13g2-serdes/tree/12820981a7b3e7569c646f9c3f049972b0b3feef/sim/tx/records/20261201-004324-4bdf179-ckswing)

| Drive (mVpp/input) | Process pair | °C | Base (mV) | Medium (mV) | Fine (mV) | Spread p/n (mV) | Headroom (mV) |
|---:|---|---:|---|---|---|---|---:|
| 300 | ss_wcs | -40 | 1320.32/1320.32 | 1320.31/1320.32 | 1320.28/1320.28 | 0.04 / 0.04 | -0.32 |
| 100 | ss_wcs | -40 | 1319.15/1319.14 | 1319.15/1319.14 | 1319.15/1319.14 | 0.00 / 0.00 | 0.85 |
| 100 | sf_typ | -40 | 1319.24/1319.24 | 1319.25/1319.25 | 1319.24/1319.24 | 0.01 / 0.01 | 0.75 |
| 200 | ss_wcs | -40 | 1319.84/1319.85 | 1319.83/1319.84 | 1319.82/1319.83 | 0.02 / 0.02 | 0.15 |
| 200 | sf_typ | -40 | 1319.86/1319.87 | 1319.90/1319.91 | 1319.88/1319.89 | 0.04 / 0.04 | 0.09 |
| 200 | fs_typ | -40 | 1319.37/1319.38 | 1319.41/1319.41 | 1319.39/1319.40 | 0.04 / 0.03 | 0.59 |
| 200 | tt_typ | -40 | 1319.64/1319.65 | 1319.68/1319.69 | 1319.67/1319.68 | 0.04 / 0.04 | 0.31 |
| 200 | ss_wcs | 27 | 1319.30/1319.30 | 1319.30/1319.30 | 1319.28/1319.28 | 0.02 / 0.02 | 0.70 |

## Interior maxima

At −40 °C we swept all five process pairs used in the earlier drive study from 100 through 400 mVpp per input in 25 mV steps. The additional `ss_wcs` sweep at 27 °C covers the remaining marginal corner. For each curve we selected the highest base sample and ran the medium setting at 5 mV intervals from 25 mV below to 25 mV above it. Each sweep uses a 1.320 V supply and the larger of the two settled collector peaks to select drives for refinement.

![Higher collector peak relative to R3 across drive at six high-supply corners. The right panel shows the near-ceiling region on an expanded vertical scale.](collector-peaks.png)

Positive values in the figure exceed R3. Lines connect sampled drives to show the shape of each curve. The fine setting checks the medium maximum, ties at the report precision, and their neighbors on the 5 mV grid.

| Process pair | °C | Coarse peak drive | Medium peak drives | Fine peak drives | Higher fine collector (mV) | Fine headroom (mV) |
|---|---:|---:|---|---|---:|---:|
| ss_wcs | -40 | 300 | 295, 300 | 290, 295, 300, 305 | 1320.28 | -0.28 |
| sf_typ | -40 | 175 | 170, 175, 180 | 170, 175, 180 | 1320.01 | -0.01 |
| tt_typ | -40 | 175 | 170, 175 | 175 | 1319.83 | 0.17 |
| fs_typ | -40 | 175 | 170 | 170 | 1319.65 | 0.35 |
| ss_wcs | 27 | 225 | 210, 215, 220 | 210, 215 | 1319.32 | 0.68 |
| ff_bcs | -40 | 125 | 110, 115 | 110, 115 | 1317.45 | 2.55 |

Drives in the table are mVpp per input. At cold `ss_wcs`, the fine peak reads 1320.28 mV at four consecutive grid points. The neighboring 285 and 310 mVpp drives both give 1320.27 mV. At cold `sf_typ`, the base, medium and fine settings give 1319.99, 1320.02 and 1320.01 mV respectively at 175 mVpp. The sign of the margin there depends on the solver settings. The passing 100 and 200 mVpp endpoints at that corner miss this interior peak.

The reports resolve 0.01 mV in collector voltage. At 300 mVpp, cold `ss_wcs` gives 1320.28 mV on both collectors in each half of the fine transient's graded window. Across all 191 transients the largest per-collector difference between the two half-windows is 0.03 mV. The solver spreads describe sensitivity at the sampled drives. The exact peak location and voltage between samples remain uncertain. [All settings, peaks, half-windows and headroom](peaks.csv)

## Coverage and design follow-up

The original lower-drive reports cover 45 of 135 PVT-full identities at each of 0.100, 0.200 and 0.300 Vpp. They use five MOS/HBT pairs (`tt_typ`, `ff_bcs`, `ss_wcs`, `fs_typ`, `sf_typ`) across three supplies and three temperatures. The target grid crosses five MOS corners with three HBT corners, with CAP and RES ganged to HBT. The other ten process pairs account for the missing 90 identities per original drive. This refinement samples six PVT identities per coarse drive, all at 1.320 V. Its tighter settings target particular drives. The 0.07 mV spread at 0.400 Vpp from the earlier study applies only at its recorded drive and corner. [PVT-full definition](../../../../spec/target-spec.md) · [0.400 Vpp convergence study](../20261201-005047-addc0c5-mux-vc-bound/record.md)

One counterexample rules out a pass over the whole 0.100–0.400 Vpp interval for this design. The repeatable `ss_wcs` peak calls for design correction under the standing R3 ruling. The `sf_typ` peak is a second regression point with a margin comparable to solver variation. After correction, recheck both peaks and cover the remaining drive and PVT range, or obtain an explicit operator disposition before closing #338. Clock delivery and the proposed mux drive requirement remain separate from this collector-to-ground limit. [R3 design correction](https://github.com/2AMLogic/sg13g2-serdes/issues/249) · [DR-015](../../../../spec/decisions/DR-015-mux-clock-swing.md)

## Provenance and replay

Generator commit `09ffe70` uses the production `mux_deck(swing)` and solver settings from `vc_request`. At 100, 200 and 300 mVpp per input its deck hashes match the source reports on PR #315. At 400 mVpp the deck hash matches the earlier convergence study. The production mux and predriver netlist SHA-256 values are `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` and `7560c58c40f02776081d1eb27b67d3373c5750c9abd18d81932261b45b32f331`.

These local runs used ngspice 47, klt 0.9.0 and IHP-Open-PDK v0.3.0. The PDK tarball verified against SHA-256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`. Each raw report records its deck, four model-library hashes and four OSDI hashes. On this worker the simulator's anonymous temporary files were redirected to workspace storage because the system temporary filesystem was full. [PDK pin](../../../pdk.json) · [Tool pin](../../../../layout/toolchain.json) · [Exact requests, decks and raw reports](inputs-and-reports.tar.gz)

Run the following from the repository root after `scripts/setup-env.sh` to replay the failing corner.

```sh
source scripts/env.sh
scratch=$(mktemp -d)
python3 -I sim/tx/mux_r3_swing.py "$scratch" ss_wcs -40 300 fine
OMP_THREAD_LIMIT=1 klt sim --report-out "$scratch/replay.json" \
  "$scratch/ss_wcs_-40C_300mV_fine.request.json"
```

The expected klt exit code is 3 for this R3 failure. Each row of the CSV identifies one request by process pair, temperature, drive and setting. Use those arguments to regenerate another input or run its archived request directly.

## Erratum (2026-12-15, issue #249)

"The production mux and predriver netlist SHA-256 values" under "Provenance
and replay" above name the **pre-correction** mux,
`44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f`. Commit
`effce40` (2026-12-15, *fix(tx): bypass the mux load return so both collectors
stay under R3*) added one device, `XCvlm vlm vss cap_cmim w=58u l=58u m=1`
(about 5 pF from the load return `vlm` to ground); the mux netlist at `main`
is now `f4e8d18ab58f40533b3de73c7a4da311af7ee800e473b7de63b06e435b15e5de`. The
predriver netlist is unchanged.

This record's collector peaks were taken against the pre-correction cell, by
design: it is the record that found the overshoot. Per figure:

- **The seven interior samples** (`ss_wcs` 290, 295, 300, 305 mVpp and
  `sf_typ` 170, 175, 180 mVpp, each at base, medium and fine):
  **superseded by `records/20261215-172703-9138a97-mux-r3-fix/`**, which runs
  the corrected and this cell side by side on the batch fleet. Its baseline
  reproduces this record's 21 readings to 0.00 mV; every corrected reading is
  under the ceiling, the highest 1315.50 mV.
- **Every other drive and corner in `peaks.csv`** (0.100 through 0.400 Vpp on
  the 25 mV grid, the refined 5 mV points, `tt_typ`, `fs_typ`, `ff_bcs` and
  `ss_wcs` at 27 °C): **not re-run.** They describe the pre-correction cell
  and are not superseded; the correction across the rest of the drive range
  stays with #338. The lowest drive in the corrected low-drive record is
  0.170 Vpp at `sf_typ`, −40 °C.

The replay commands above now regenerate the corrected deck; the `--netlists`
option of `sim/tx/mux_r3_swing.py` replays this record's cell from the
`baseline-netlists/` directory of the correction record. Nothing was
re-simulated for this record and no number in it changes. The original text
above is unchanged.

## Erratum (2026-12-27, issue #336, PR #491, commit 5689840b)

The `design/tx/netlists/mux2to1_cml.spice` sha256 `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` cited in this record are the **8 µm** revisions: both second-inverter NMOS devices of `mux2to1_cml` were `w=8u`. Commit `5689840b` (2026-12-27, *fix(tx): adopt the 6 µm second-inverter NMOS in the mux cell*; issue #336, the operator ruling of 2026-12-03 on DR-015) narrows `XMN2a` and `XMN2b` to 6 µm. The change is substantive, not a comment edit; no other device changes. The only other changed lines are header comments (a new `** klt-netlist-inputs:` line and the `** sch_path:` / `** sym_path:` paths).

    -XMN2a sqa mida vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2a sqa mida vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1
    -XMN2b sqb midb vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2b sqb midb vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1

Cited -> committed (`5689840b`):

- `design/tx/netlists/mux2to1_cml.spice`: `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` -> `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e`

This record's collector peaks at 0.100 to 0.400 Vpp per input are the 8 µm cell's and stand as that cell's. The 6 µm cell is recorded at 0.400 Vpp only (`records/20261227-162959-0ad7e272-mux-w6-pvt/`: worst collector peak 1299.58 mV over 45 corners, 4.99 to 31.42 mV below the 8 µm cell's at every corner); its collector peaks at the lower drives of this record are not recorded (#338, #249).

Nothing in this record was re-simulated and no number in it changes. The original text is left as recorded.
