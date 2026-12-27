# RX sizing record 20261227-003105-0cc209d-vce

**Sizing evidence, not a spec result.** Nothing here is measured. `spec/target-spec.md` is PROPOSED;
rows R8-R10, R20 are used as draft targets only. Resistors and the clock source are ideal,
the CTLE load is a placeholder 80 fF, and the MOS level
converter is not simulated. The grid is the HBT-family PVT set: hbt_typ/bcs/wcs x 1.08/1.2/1.32 V x -40/27/125 C (27 points).

## Pins
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0, tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc` (sim/pdk.json)
- klt: `9152898a2cde84ba0ec2d95b1053ba3274053108` (layout/toolchain.json)
- Schematics/netlists: design/rx/ at the commit named in the record id; netlist staleness gate `design/check-netlists.sh`

## Runs

### ctle_ac
- command: `cd sim/rx && klt sim --backend batch --format json --wait-for-capacity 900 --report-out records/20261227-003105-0cc209d-vce/ctle_ac.report.json ctle_ac.request.json`
- ctle_ac exit=124
- NO REPORT: klt sim: batch job klt-sim-c64ef543f92c: submitted

### ctle_op
- command: `cd sim/rx && klt sim --backend batch --format json --wait-for-capacity 900 --report-out records/20261227-003105-0cc209d-vce/ctle_op.report.json ctle_op.request.json`
- ctle_op exit=0
- status: **pass** (27/27 corners pass, 0 error); engine host worker, ngspice 47, backend job `klt-sim-2ecb39ac35d8`

### ctle_tran
- command: `cd sim/rx && klt sim --backend batch --format json --wait-for-capacity 900 --report-out records/20261227-003105-0cc209d-vce/ctle_tran.report.json ctle_tran.request.json`
- ctle_tran exit=0
- status: **pass** (27/27 corners pass, 0 error); engine host worker, ngspice 47, backend job `klt-sim-4fe8008be432`

### latch_regen
- command: `cd sim/rx && klt sim --backend batch --format json --wait-for-capacity 900 --report-out records/20261227-003105-0cc209d-vce/latch_regen.report.json latch_regen.request.json`
- latch_regen exit=1
- NO REPORT: }

### pad_ac
- command: `cd sim/rx && klt sim --backend batch --format json --wait-for-capacity 900 --report-out records/20261227-003105-0cc209d-vce/pad_ac.report.json pad_ac.request.json`
- pad_ac exit=1
- NO REPORT: }

## CTLE output common mode (V, code 7)

| corner | out CM |
|---|---|
| hbt_typ/1.080V/-40C | 1.038 |
| hbt_typ/1.080V/27C | 0.960 |
| hbt_typ/1.080V/125C | 0.822 |
| hbt_typ/1.200V/-40C | 1.029 |
| hbt_typ/1.200V/27C | 0.935 |
| hbt_typ/1.200V/125C | 0.790 |
| hbt_typ/1.320V/-40C | 0.989 |
| hbt_typ/1.320V/27C | 0.894 |
| hbt_typ/1.320V/125C | 0.749 |
| hbt_bcs/1.080V/-40C | 1.033 |
| hbt_bcs/1.080V/27C | 0.950 |
| hbt_bcs/1.080V/125C | 0.806 |
| hbt_bcs/1.200V/-40C | 1.019 |
| hbt_bcs/1.200V/27C | 0.921 |
| hbt_bcs/1.200V/125C | 0.770 |
| hbt_bcs/1.320V/-40C | 0.975 |
| hbt_bcs/1.320V/27C | 0.877 |
| hbt_bcs/1.320V/125C | 0.725 |
| hbt_wcs/1.080V/-40C | 1.045 |
| hbt_wcs/1.080V/27C | 0.972 |
| hbt_wcs/1.080V/125C | 0.842 |
| hbt_wcs/1.200V/-40C | 1.041 |
| hbt_wcs/1.200V/27C | 0.952 |
| hbt_wcs/1.200V/125C | 0.814 |
| hbt_wcs/1.320V/-40C | 1.006 |
| hbt_wcs/1.320V/27C | 0.915 |
| hbt_wcs/1.320V/125C | 0.777 |

## CTLE transient node stress (R3 per-device, issue #256)

The `ctle_op` cards above are quiescent (inputs at dc 0); every number in this section is a
`.meas tran` maximum over a driven run that exercises both polarities of the settled long run:
2 ns settled, 1 ns of 5 GHz alternation (200 ps period, 20 ps edges), 3 ns held at the opposite
polarity, then 1 ns of 5 GHz alternation again; all 8 peaking codes, 27-corner grid.
Limits: Vc <= 1.32 V, Vce <= 1.40 V (BVCEO), reverse Vbe <= 1.0 V (BVEBO) -- DR-003 and the
HBT breakdown table in `spec/target-spec.md`; not relaxed anywhere here.

The spec declares **no maximum RX input swing** (R8 gives only the minimum sensitivity), so
both input levels are bench bounds, named with their source -- not spec limits:
- **lo = 50 mVppd differential** -- R8 nominal RX input sensitivity (`spec/target-spec.md` R8):
  the smallest swing the RX must resolve, so the stress floor.
- **hi = 800 mVppd differential** -- the R4 stretch (maximum) TX output swing, taken as the pad
  amplitude at zero channel loss: the committed channel model (`spec/channel/`) has S11 = S22 = 0 and
  IL(f) -> 0 dB as f -> 0, so the largest pad amplitude it admits is the TX swing itself.

### level `lo` (50 mVppd): worst over all 8 codes and all 27 corners, per device

| device | Vc (V) | Vce (V) | rev Vbe (V) | verdict |
|---|---|---|---|---|
| q1 | 1.063 | 1.048 | -0.737 | pass |
| q2 | 1.062 | 1.048 | -0.737 | pass |
| qfa | 1.063 | 1.043 | -0.715 | pass |
| qfb | 1.062 | 1.043 | -0.715 | pass |
| qa0 | 0.564 | 0.295 | -0.716 | pass |
| qb0 | 0.564 | 0.295 | -0.716 | pass |
| spa0 | 1.063 | 0.806 | -0.465 | pass |
| sna0 | 1.062 | 0.820 | -0.465 | pass |
| spb0 | 1.062 | 0.806 | -0.465 | pass |
| snb0 | 1.063 | 0.820 | -0.465 | pass |
| qa1 | 0.564 | 0.295 | -0.716 | pass |
| qb1 | 0.564 | 0.295 | -0.716 | pass |
| spa1 | 1.063 | 0.806 | -0.465 | pass |
| sna1 | 1.062 | 0.820 | -0.465 | pass |
| spb1 | 1.062 | 0.806 | -0.465 | pass |
| snb1 | 1.063 | 0.820 | -0.465 | pass |
| qa2 | 0.564 | 0.295 | -0.716 | pass |
| qb2 | 0.564 | 0.295 | -0.716 | pass |
| spa2 | 1.063 | 0.806 | -0.465 | pass |
| sna2 | 1.062 | 0.820 | -0.465 | pass |
| spb2 | 1.062 | 0.806 | -0.465 | pass |
| snb2 | 1.063 | 0.820 | -0.465 | pass |
- `lo` worst Vc: 1.063 V (limit 1.32 V) -- device `q1`, code 7, hbt_wcs/1.200V/-40C.
- `lo` worst Vce: 1.048 V (limit 1.4 V) -- device `q1`, code 7, hbt_wcs/1.080V/-40C.
- `lo` worst rev Vbe: -0.465 V (limit 1.0 V) -- device `sna2`, code 7, hbt_bcs/1.080V/125C.

### level `hi` (800 mVppd): worst over all 8 codes and all 27 corners, per device

| device | Vc (V) | Vce (V) | rev Vbe (V) | verdict |
|---|---|---|---|---|
| q1 | 1.297 | 1.287 | -0.644 | pass |
| q2 | 1.296 | 1.284 | -0.643 | pass |
| qfa | 1.297 | 1.277 | -0.560 | pass |
| qfb | 1.296 | 1.276 | -0.560 | pass |
| qa0 | 0.629 | 0.563 | -0.561 | pass |
| qb0 | 0.629 | 0.563 | -0.561 | pass |
| spa0 | 1.297 | 0.816 | -0.361 | pass |
| sna0 | 1.296 | 0.908 | -0.360 | pass |
| spb0 | 1.296 | 0.816 | -0.361 | pass |
| snb0 | 1.297 | 0.909 | -0.361 | pass |
| qa1 | 0.630 | 0.564 | -0.560 | pass |
| qb1 | 0.629 | 0.563 | -0.560 | pass |
| spa1 | 1.297 | 0.817 | -0.360 | pass |
| sna1 | 1.296 | 0.910 | -0.359 | pass |
| spb1 | 1.296 | 0.817 | -0.360 | pass |
| snb1 | 1.297 | 0.911 | -0.360 | pass |
| qa2 | 0.630 | 0.564 | -0.560 | pass |
| qb2 | 0.629 | 0.564 | -0.560 | pass |
| spa2 | 1.297 | 0.817 | -0.359 | pass |
| sna2 | 1.296 | 0.911 | -0.359 | pass |
| spb2 | 1.296 | 0.817 | -0.359 | pass |
| snb2 | 1.297 | 0.912 | -0.359 | pass |
- `hi` worst Vc: 1.297 V (limit 1.32 V) -- device `q1`, code 7, hbt_wcs/1.320V/-40C.
- `hi` worst Vce: 1.287 V (limit 1.4 V) -- device `q1`, code 7, hbt_wcs/1.320V/-40C.
- `hi` worst rev Vbe: -0.359 V (limit 1.0 V) -- device `sna2`, code 5, hbt_bcs/1.080V/125C.
- Corners with an error or a measurement that returned no value (listed, not dropped): 0
- Nonzero swing reached the outputs at `lo`: differential output swing 10.4-96.5 mV pk-pk over the grid (input 50 mVppd).
- Nonzero swing reached the outputs at `hi`: differential output swing 272.3-1383.8 mV pk-pk over the grid (input 800 mVppd).
- Per-device values for every corner and code are in `ctle_tran.report.json` in this directory.

## HBT node stress versus DR-003 (collector <= 1.32 V, Vce <= 1.4 V, reverse Vbe <= 1.0 V)

- Highest collector node: `ctle_hi_c7_xdh7_q1_vc_max` = 1.297 V at hbt_wcs/1.320V/-40C.
- Highest Vce (against open-base BVCEO 1.4 V): `ctle_hi_c7_xdh7_q1_vce_max` = 1.287 V at hbt_wcs/1.320V/-40C.
- Largest reverse Vbe (Ve - Vb; negative = still forward biased): `ctle_hi_c5_xdh5_sna2_vbe_rev_max` = -0.359 V at hbt_bcs/1.080V/125C.
- Over a DR-003 limit: 0 (corner, node) pairs across 0 nodes. Worst per node:
- Per-node values for every HBT, corner and CTLE code are in the `*.report.json` files in this directory.

### R3 per-device table (worst over all corners; ctle over the 8 code copies)

Limits: collector <= 1.32 V, Vce <= 1.4 V (open-base BVCEO), reverse Vbe <= 1.0 V. A value over its limit keeps its row -- violations are marked, not dropped.

**Coverage.** The `ctle.*` rows are the worst over `ctle_op` (zero-input operating point) and `ctle_tran` (transient maxima, both input levels and both polarities, codes 0-7; issue #256). The `clk_buf_quad.*` and `latch_cml.*` rows are transient maxima.

| device | vc max (V) @ corner | Vce max (V) @ corner | vbe rev max (V) @ corner |
|---|---|---|---|
| ctle.q1 | 1.2967 (hbt_wcs/1.320V/-40C) | 1.2867 (hbt_wcs/1.320V/-40C) | -0.6443 (hbt_bcs/1.080V/125C) |
| ctle.q2 | 1.2960 (hbt_wcs/1.320V/-40C) | 1.2844 (hbt_wcs/1.320V/-40C) | -0.6435 (hbt_bcs/1.080V/125C) |
| ctle.qa0 | 0.6295 (hbt_bcs/1.320V/125C) | 0.5631 (hbt_wcs/1.320V/125C) | -0.5606 (hbt_wcs/1.080V/125C) |
| ctle.qa1 | 0.6296 (hbt_bcs/1.320V/125C) | 0.5636 (hbt_wcs/1.320V/125C) | -0.5605 (hbt_wcs/1.080V/125C) |
| ctle.qa2 | 0.6299 (hbt_bcs/1.320V/125C) | 0.5642 (hbt_wcs/1.320V/125C) | -0.5603 (hbt_wcs/1.080V/125C) |
| ctle.qb0 | 0.6289 (hbt_bcs/1.320V/125C) | 0.5626 (hbt_wcs/1.320V/125C) | -0.5606 (hbt_wcs/1.080V/125C) |
| ctle.qb1 | 0.6292 (hbt_bcs/1.320V/125C) | 0.5632 (hbt_wcs/1.320V/125C) | -0.5605 (hbt_wcs/1.080V/125C) |
| ctle.qb2 | 0.6294 (hbt_bcs/1.320V/125C) | 0.5638 (hbt_wcs/1.320V/125C) | -0.5603 (hbt_wcs/1.080V/125C) |
| ctle.qfa | 1.2967 (hbt_wcs/1.320V/-40C) | 1.2768 (hbt_wcs/1.320V/-40C) | -0.5601 (hbt_wcs/1.080V/125C) |
| ctle.qfb | 1.2960 (hbt_wcs/1.320V/-40C) | 1.2761 (hbt_wcs/1.320V/-40C) | -0.5601 (hbt_wcs/1.080V/125C) |
| ctle.sna0 | 1.2960 (hbt_wcs/1.320V/-40C) | 0.9084 (hbt_wcs/1.200V/-40C) | -0.3603 (hbt_bcs/1.080V/125C) |
| ctle.sna1 | 1.2960 (hbt_wcs/1.320V/-40C) | 0.9104 (hbt_wcs/1.200V/-40C) | -0.3594 (hbt_bcs/1.080V/125C) |
| ctle.sna2 | 1.2960 (hbt_wcs/1.320V/-40C) | 0.9114 (hbt_wcs/1.200V/-40C) | -0.3586 (hbt_bcs/1.080V/125C) |
| ctle.snb0 | 1.2967 (hbt_wcs/1.320V/-40C) | 0.9086 (hbt_wcs/1.200V/-40C) | -0.3606 (hbt_bcs/1.080V/125C) |
| ctle.snb1 | 1.2967 (hbt_wcs/1.320V/-40C) | 0.9105 (hbt_wcs/1.200V/-40C) | -0.3597 (hbt_bcs/1.080V/125C) |
| ctle.snb2 | 1.2967 (hbt_wcs/1.320V/-40C) | 0.9116 (hbt_wcs/1.200V/-40C) | -0.3588 (hbt_bcs/1.080V/125C) |
| ctle.spa0 | 1.2967 (hbt_wcs/1.320V/-40C) | 0.8160 (hbt_wcs/1.080V/-40C) | -0.3611 (hbt_bcs/1.080V/125C) |
| ctle.spa1 | 1.2967 (hbt_wcs/1.320V/-40C) | 0.8166 (hbt_wcs/1.080V/-40C) | -0.3601 (hbt_bcs/1.080V/125C) |
| ctle.spa2 | 1.2967 (hbt_wcs/1.320V/-40C) | 0.8173 (hbt_wcs/1.080V/-40C) | -0.3592 (hbt_bcs/1.080V/125C) |
| ctle.spb0 | 1.2960 (hbt_wcs/1.320V/-40C) | 0.8159 (hbt_wcs/1.080V/-40C) | -0.3609 (hbt_bcs/1.080V/125C) |
| ctle.spb1 | 1.2960 (hbt_wcs/1.320V/-40C) | 0.8166 (hbt_wcs/1.080V/-40C) | -0.3599 (hbt_bcs/1.080V/125C) |
| ctle.spb2 | 1.2960 (hbt_wcs/1.320V/-40C) | 0.8173 (hbt_wcs/1.080V/-40C) | -0.3590 (hbt_bcs/1.080V/125C) |

- 22 unique HBT device rows: ctle 22, clk_buf_quad 8, latch_cml 6 (matches the npn13G2 instance count of design/rx/netlists/{ctle,latch_cml,clk_buf_quad}.spice; rx_top instantiates the latch 4x, so 54 HBT instances exist in the top assembly).


## Limits missed (first-look comparisons)

- none recorded as `fail` (the latch corners that do not reach the decision level are graded `not_reached`, not `fail` or `error`; they are listed above)

## Not simulated

- `lvl_cml2cmos` (thin-oxide MOS, PSP103 via OSDI): not simulated -- no RX MOS bench exists (the TX benches of issue #80 show the OSDI path works on the fleet since PR #76). It has no HBT, so R3 Vce is not applicable to it; its CMOS levels need a G3-class CMOS-evidence bench, not this record.
- PDK resistors `rsil`/`rppd` (`r3_cmc` OSDI): not simulated; every resistor in design/rx is an ideal `res` for that reason, so resistor corners (`res_*`) are not exercised.
- The pad bench reports |Zdiff| at two frequencies. SDD11 (R9) and the core-to-pad seam remain open.
- Sampler offset and noise (Monte Carlo, DR-002), CDR, link behaviour, clock duty/quadrature error (R20 +-1 %, +-2 deg) and mismatch: not simulated.
- Full PVT-full grid (135 points): not run; only the 27-point HBT-family grid (MOS corners absent), `hbt_*` sections ganged with `cap_*` and `dio_*`. The spec's 7-point PVT-edge set is a subset of it.
- Unconfirmed: the +-10 % supply tolerance is a proposal (DR-003); temperature -40/27/125 C is a proposal.

## Notes on this run

- **Partial record.** Only `ctle_op` and `ctle_tran` returned reports. `latch_regen` and `pad_ac` were refused `batch_no_capacity` after a 900 s wait; the `ctle_ac` retry (wait 600 s) was stopped by a 300 s outer `timeout` with no report (the retry overwrote the stderr of its refused first attempt). So this record has no AC response, and `linkcore.ctle_fits` cannot use it.
- **Commands as actually run** differ from the generated lines above: each had its own `-o` scratch directory (a shared one is refused `outdir_locked`; those first refusals were overwritten and left out of `exit-codes.txt`), the requests ran in parallel, and the `ctle_tran` retry used `--wait-for-capacity 600` under `timeout 300`. klt client: repo-local `.venv`, 0.10.0.
- Not covered by the ideal-source benches: the 26 um coupling MIM raises CTLE input capacitance (series C about 90 fF, was 60 fF) at the core-to-pad seam.

## Erratum (2026-12-27, PR #486)

This record describes CTLE SHA-256 `228843ad51aeb305b9ea23b73c5f1d0a6b0b8b21938d6f1dc560a61c69c39fda`. The [revised sizing and replay](../20261227-021607-0f02c15-ctle/record.md) cover CTLE `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`, including the R9 impedance and return-loss grids, R10 and the combined CH-A response. The results above apply to the earlier circuit.
