# RX sizing record 20261227-010155-eaaf9d6-vce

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
- command: `cd sim/rx && klt sim --backend batch --format json --wait-for-capacity 900 --report-out records/20261227-010155-eaaf9d6-vce/ctle_ac.report.json ctle_ac.request.json`
- ctle_ac exit=0
- status: **pass** (27/27 corners pass, 0 error); engine host worker, ngspice 47, backend job `klt-sim-179c79588d2e`

### ctle_op
- command: `cd sim/rx && klt sim --backend batch --format json --wait-for-capacity 900 --report-out records/20261227-010155-eaaf9d6-vce/ctle_op.report.json ctle_op.request.json`
- no exit code recorded
- NO REPORT: no report written

### ctle_tran
- command: `cd sim/rx && klt sim --backend batch --format json --wait-for-capacity 900 --report-out records/20261227-010155-eaaf9d6-vce/ctle_tran.report.json ctle_tran.request.json`
- no exit code recorded
- NO REPORT: no report written

### latch_regen
- command: `cd sim/rx && klt sim --backend batch --format json --wait-for-capacity 900 --report-out records/20261227-010155-eaaf9d6-vce/latch_regen.report.json latch_regen.request.json`
- latch_regen exit=4
- status: **error** (26/27 corners pass, 1 error); engine host worker, ngspice 47, backend job `klt-sim-a02364ed67f1`

### pad_ac
- command: `cd sim/rx && klt sim --backend batch --format json --wait-for-capacity 900 --report-out records/20261227-010155-eaaf9d6-vce/pad_ac.report.json pad_ac.request.json`
- pad_ac exit=1
- NO REPORT: }

## CTLE AC response per setting (peaking = gain at 5 GHz minus gain at 0.1 GHz, differential, dB)

Code = c2c1c0. First-look comparison with R10: 0-10 dB peaking at 5 GHz in >= 8 steps (code 0 <= 1 dB, code 7 >= 10 dB, monotonic in between); the `check` column applies that.

| corner | c0 | c1 | c2 | c3 | c4 | c5 | c6 | c7 | gain@0.1G c0 / c7 | gain@5G c7 | check |
|---|---|---|---|---|---|---|---|---|---|---|---|
| hbt_typ/1.080V/-40C | -1.03 | 2.56 | 5.09 | 7.04 | 8.62 | 9.95 | 11.10 | 12.11 | -14.84 / -14.75 | -2.64 | ok |
| hbt_typ/1.080V/27C | -0.87 | 2.30 | 4.65 | 6.51 | 8.03 | 9.33 | 10.45 | 11.43 | -11.42 / -11.34 | 0.09 | ok |
| hbt_typ/1.080V/125C | -0.78 | 2.23 | 4.50 | 6.31 | 7.80 | 9.07 | 10.17 | 11.14 | -10.18 / -10.11 | 1.03 | ok |
| hbt_typ/1.200V/-40C | -0.70 | 2.26 | 4.53 | 6.35 | 7.85 | 9.14 | 10.25 | 11.23 | -9.90 / -9.82 | 1.40 | ok |
| hbt_typ/1.200V/27C | -0.71 | 2.23 | 4.48 | 6.29 | 7.79 | 9.06 | 10.17 | 11.15 | -9.56 / -9.49 | 1.65 | ok |
| hbt_typ/1.200V/125C | -0.72 | 2.19 | 4.41 | 6.19 | 7.67 | 8.93 | 10.02 | 10.99 | -9.34 / -9.27 | 1.72 | ok |
| hbt_typ/1.320V/-40C | -0.62 | 2.24 | 4.47 | 6.27 | 7.76 | 9.03 | 10.14 | 11.11 | -8.96 / -8.89 | 2.22 | ok |
| hbt_typ/1.320V/27C | -0.66 | 2.21 | 4.43 | 6.22 | 7.71 | 8.98 | 10.08 | 11.06 | -8.93 / -8.86 | 2.19 | ok |
| hbt_typ/1.320V/125C | -0.70 | 2.13 | 4.31 | 6.07 | 7.53 | 8.78 | 9.86 | 10.82 | -8.93 / -8.87 | 1.95 | ok |
| hbt_bcs/1.080V/-40C | -1.02 | 2.32 | 4.75 | 6.66 | 8.21 | 9.53 | 10.67 | 11.67 | -14.07 / -14.00 | -2.33 | ok |
| hbt_bcs/1.080V/27C | -0.78 | 2.14 | 4.38 | 6.19 | 7.69 | 8.97 | 10.08 | 11.06 | -10.99 / -10.93 | 0.13 | ok |
| hbt_bcs/1.080V/125C | -0.71 | 2.08 | 4.26 | 6.02 | 7.48 | 8.74 | 9.83 | 10.80 | -9.87 / -9.81 | 0.99 | ok |
| hbt_bcs/1.200V/-40C | -0.62 | 2.11 | 4.28 | 6.05 | 7.52 | 8.78 | 9.88 | 10.86 | -9.57 / -9.51 | 1.34 | ok |
| hbt_bcs/1.200V/27C | -0.63 | 2.08 | 4.24 | 5.99 | 7.46 | 8.72 | 9.82 | 10.79 | -9.27 / -9.22 | 1.57 | ok |
| hbt_bcs/1.200V/125C | -0.65 | 2.04 | 4.18 | 5.91 | 7.36 | 8.61 | 9.70 | 10.66 | -9.08 / -9.02 | 1.63 | ok |
| hbt_bcs/1.320V/-40C | -0.54 | 2.10 | 4.22 | 5.96 | 7.43 | 8.68 | 9.78 | 10.74 | -8.68 / -8.62 | 2.12 | ok |
| hbt_bcs/1.320V/27C | -0.58 | 2.06 | 4.19 | 5.93 | 7.39 | 8.64 | 9.74 | 10.70 | -8.67 / -8.61 | 2.09 | ok |
| hbt_bcs/1.320V/125C | -0.66 | 1.97 | 4.06 | 5.78 | 7.21 | 8.44 | 9.52 | 10.47 | -8.70 / -8.65 | 1.82 | ok |
| hbt_wcs/1.080V/-40C | -0.82 | 2.87 | 5.44 | 7.41 | 9.01 | 10.35 | 11.50 | 12.50 | -15.86 / -15.75 | -3.24 | ok |
| hbt_wcs/1.080V/27C | -0.93 | 2.45 | 4.89 | 6.78 | 8.33 | 9.63 | 10.76 | 11.75 | -11.93 / -11.84 | -0.09 | ok |
| hbt_wcs/1.080V/125C | -0.82 | 2.37 | 4.71 | 6.55 | 8.05 | 9.34 | 10.44 | 11.42 | -10.53 / -10.45 | 0.97 | ok |
| hbt_wcs/1.200V/-40C | -0.78 | 2.39 | 4.75 | 6.61 | 8.13 | 9.43 | 10.55 | 11.53 | -10.25 / -10.16 | 1.37 | ok |
| hbt_wcs/1.200V/27C | -0.78 | 2.35 | 4.69 | 6.53 | 8.05 | 9.34 | 10.45 | 11.43 | -9.87 / -9.79 | 1.64 | ok |
| hbt_wcs/1.200V/125C | -0.76 | 2.31 | 4.61 | 6.42 | 7.92 | 9.19 | 10.29 | 11.25 | -9.62 / -9.54 | 1.72 | ok |
| hbt_wcs/1.320V/-40C | -0.69 | 2.37 | 4.68 | 6.51 | 8.03 | 9.31 | 10.43 | 11.41 | -9.24 / -9.16 | 2.25 | ok |
| hbt_wcs/1.320V/27C | -0.72 | 2.33 | 4.63 | 6.46 | 7.97 | 9.25 | 10.36 | 11.34 | -9.20 / -9.12 | 2.22 | ok |
| hbt_wcs/1.320V/125C | -0.73 | 2.27 | 4.52 | 6.31 | 7.79 | 9.05 | 10.14 | 11.10 | -9.18 / -9.10 | 2.00 | ok |

- Corners meeting the first-look R10 check (c0 <= 1 dB, c7 >= 10 dB, monotonic): 27 of 27.

## Latch regeneration at 5 GHz (clock buffer + latch, ps)

Time from the clock edge that closes the sample phase to |q| reaching a fixed level, +-20 mV differential input (+-10 mV per leg, transitions every 200 ps, 400 ps period). First-look limit: 100 ps (half period at 5 GHz). Two fixed absolute levels, neither swing-relative:

- **0.25 V (decision level)** -- the level the behavioural link benches need the sampler to resolve to. A corner whose |q| asymptotes below it is recorded `not reached` (`on_unreached: "null"`), which is a swing verdict, not a timing one.
- **0.10 V (floor level)** -- low enough that every corner in this grid crosses it, so a regeneration *speed* is returned even where the decision level is not reached.

`verdict` compares the corner against the 100 ps limit and names the cause: `swing` = the decision level is never reached (the floor-level time shows the latch is not slow), `speed` = a level is reached but later than 100 ps.

| corner | up @0.25 V | dn @0.25 V | up @0.10 V | dn @0.10 V | peak \|q\| (V) | q swing (V) | verdict |
|---|---|---|---|---|---|---|---|
| hbt_typ/1.080V/-40C | not reached | not reached | 16.6 | 16.1 | 0.145 | 0.29 | swing: peak \|q\| 0.145 V < 0.25 V |
| hbt_typ/1.080V/27C | not reached | not reached | 16.2 | 15.3 | 0.181 | 0.36 | swing: peak \|q\| 0.181 V < 0.25 V |
| hbt_typ/1.080V/125C | not reached | not reached | 17.3 | 15.9 | 0.240 | 0.48 | swing: peak \|q\| 0.240 V < 0.25 V |
| hbt_typ/1.200V/-40C | 97.6 | 97.3 | 9.1 | 8.7 | 0.256 | 0.51 | ok |
| hbt_typ/1.200V/27C | 32.9 | 30.6 | 10.8 | 10.1 | 0.286 | 0.57 | ok |
| hbt_typ/1.200V/125C | 21.9 | 22.0 | 12.0 | 12.1 | 0.342 | 0.68 | ok |
| hbt_typ/1.320V/-40C | 15.3 | 15.1 | 7.4 | 7.2 | 0.377 | 0.76 | ok |
| hbt_typ/1.320V/27C | 15.1 | 15.0 | 8.6 | 8.5 | 0.397 | 0.80 | ok |
| hbt_typ/1.320V/125C | 16.3 | 16.3 | 10.3 | 10.3 | 0.445 | 0.89 | ok |
| hbt_bcs/1.080V/-40C | not reached | not reached | 12.1 | 11.8 | 0.164 | 0.33 | swing: peak \|q\| 0.164 V < 0.25 V |
| hbt_bcs/1.080V/27C | not reached | not reached | 12.2 | 11.6 | 0.203 | 0.41 | swing: peak \|q\| 0.203 V < 0.25 V |
| hbt_bcs/1.080V/125C | 49.2 | 43.5 | 13.2 | 12.3 | 0.269 | 0.54 | ok |
| hbt_bcs/1.200V/-40C | 92.8 | 92.5 | 7.0 | 6.8 | 0.288 | 0.58 | ok |
| hbt_bcs/1.200V/27C | 19.3 | 18.6 | 8.4 | 8.0 | 0.321 | 0.64 | ok |
| hbt_bcs/1.200V/125C | 16.6 | 16.6 | 9.5 | 9.5 | 0.382 | 0.76 | ok |
| hbt_bcs/1.320V/-40C | 11.9 | 11.7 | 6.1 | 5.9 | 0.425 | 0.85 | ok |
| hbt_bcs/1.320V/27C | 11.9 | 11.8 | 7.0 | 6.8 | 0.446 | 0.89 | ok |
| hbt_bcs/1.320V/125C | 12.9 | 12.9 | 8.3 | 8.3 | 0.496 | 0.99 | ok |
| hbt_wcs/1.080V/-40C | not reached | not reached | 23.6 | 22.7 | 0.127 | 0.26 | swing: peak \|q\| 0.127 V < 0.25 V |
| hbt_wcs/1.080V/27C | not reached | not reached | 21.8 | 20.4 | 0.158 | 0.32 | swing: peak \|q\| 0.158 V < 0.25 V |
| hbt_wcs/1.080V/125C | not reached | not reached | 22.9 | 20.8 | 0.210 | 0.42 | swing: peak \|q\| 0.210 V < 0.25 V |
| hbt_wcs/1.200V/-40C | not reached | not reached | 11.6 | 11.0 | 0.226 | 0.45 | swing: peak \|q\| 0.226 V < 0.25 V |
| hbt_wcs/1.200V/27C | 96.3 | 95.7 | 13.7 | 12.7 | 0.254 | 0.51 | ok |
| hbt_wcs/1.200V/125C | not reached | not reached | not reached | not reached | n/a | n/a | ok |
| hbt_wcs/1.320V/-40C | 20.5 | 20.5 | 9.0 | 8.8 | 0.332 | 0.67 | ok |
| hbt_wcs/1.320V/27C | 19.4 | 19.4 | 10.5 | 10.5 | 0.353 | 0.71 | ok |
| hbt_wcs/1.320V/125C | 21.7 | 19.8 | 13.6 | 11.9 | 0.396 | 0.79 | ok |

- Corners where |q| never reached the 0.25 V decision level (recorded `not_reached`, a swing limit -- the floor-level time at the same corner shows the latch still regenerates): 9 -- hbt_typ/1.080V/-40C, hbt_typ/1.080V/27C, hbt_typ/1.080V/125C, hbt_bcs/1.080V/-40C, hbt_bcs/1.080V/27C, hbt_wcs/1.080V/-40C, hbt_wcs/1.080V/27C, hbt_wcs/1.080V/125C, hbt_wcs/1.200V/-40C
- Corners that reached 0.25 V but slower than 100 ps (a speed limit): 0
- Corners slower than 100 ps to the 0.10 V floor level: 0
- Top-level `not_reached` measurement count in the report: 18; `errored`: 1.

## HBT node stress versus DR-003 (collector <= 1.32 V, Vce <= 1.4 V, reverse Vbe <= 1.0 V)

- Highest collector node: `latch_xl_qs1_vc_max` = 1.311 V at hbt_bcs/1.320V/125C.
- Highest Vce (against open-base BVCEO 1.4 V): `latch_xl_qs1_vce_max` = 1.236 V at hbt_bcs/1.320V/125C.
- Largest reverse Vbe (Ve - Vb; negative = still forward biased): `latch_xl_qh2_vbe_rev_max` = -0.288 V at hbt_bcs/1.320V/125C.
- Over a DR-003 limit: 0 (corner, node) pairs across 0 nodes. Worst per node:
- Per-node values for every HBT, corner and CTLE code are in the `*.report.json` files in this directory.

### R3 per-device table (worst over all corners; ctle over the 8 code copies)

Limits: collector <= 1.32 V, Vce <= 1.4 V (open-base BVCEO), reverse Vbe <= 1.0 V. A value over its limit keeps its row -- violations are marked, not dropped.

**Coverage caveat.** The `ctle.*` rows are operating-point values from `ctle_op` (`analysis.kind: "dc"`, `Vip`/`Vin` at `dc 0`, cards `.meas dc ... at=0`): no input signal and no transient peak, so their R3 status is quiescent-only (a lower bound for a differential pair). The `clk_buf_quad.*` and `latch_cml.*` rows are transient maxima. A CTLE large-signal bench is tracked in #256.

| device | vc max (V) @ corner | Vce max (V) @ corner | vbe rev max (V) @ corner |
|---|---|---|---|
| clk_buf_quad.qi1a | 1.2980 (hbt_wcs/1.320V/-40C) | 1.0938 (hbt_wcs/1.320V/-40C) | -0.5106 (hbt_bcs/1.080V/125C) |
| clk_buf_quad.qi1b | 1.2981 (hbt_wcs/1.320V/-40C) | 1.0939 (hbt_wcs/1.320V/-40C) | -0.5105 (hbt_bcs/1.080V/125C) |
| clk_buf_quad.qi2a | 1.1163 (hbt_wcs/1.320V/-40C) | 0.8521 (hbt_wcs/1.080V/-40C) | -0.4875 (hbt_bcs/1.320V/125C) |
| clk_buf_quad.qi2b | 1.0670 (hbt_wcs/1.320V/-40C) | 0.8703 (hbt_wcs/1.080V/-40C) | -0.4879 (hbt_bcs/1.320V/125C) |
| clk_buf_quad.qq1a | 1.2996 (hbt_wcs/1.320V/-40C) | 1.0947 (hbt_wcs/1.320V/-40C) | -0.5123 (hbt_bcs/1.080V/125C) |
| clk_buf_quad.qq1b | 1.3022 (hbt_wcs/1.320V/-40C) | 1.0950 (hbt_wcs/1.320V/-40C) | -0.5077 (hbt_bcs/1.080V/125C) |
| clk_buf_quad.qq2a | 1.3069 (hbt_bcs/1.320V/-40C) | 1.0223 (hbt_wcs/1.320V/-40C) | -0.4851 (hbt_bcs/1.320V/125C) |
| clk_buf_quad.qq2b | 1.3066 (hbt_bcs/1.320V/-40C) | 1.0215 (hbt_wcs/1.320V/-40C) | -0.4923 (hbt_bcs/1.320V/125C) |
| latch_cml.qh1 | 1.3114 (hbt_bcs/1.320V/125C) | 0.9495 (hbt_wcs/1.320V/-40C) | -0.2886 (hbt_bcs/1.320V/125C) |
| latch_cml.qh2 | 1.3113 (hbt_bcs/1.320V/125C) | 0.9483 (hbt_wcs/1.320V/-40C) | -0.2875 (hbt_bcs/1.320V/125C) |
| latch_cml.qs1 | 1.3114 (hbt_bcs/1.320V/125C) | 1.2358 (hbt_bcs/1.320V/125C) | -0.4720 (hbt_bcs/1.200V/125C) |
| latch_cml.qs2 | 1.3113 (hbt_bcs/1.320V/125C) | 1.2357 (hbt_bcs/1.320V/125C) | -0.4734 (hbt_bcs/1.200V/125C) |
| latch_cml.qth | 0.7827 (hbt_bcs/1.320V/125C) | 0.7729 (hbt_bcs/1.320V/125C) | -0.4525 (hbt_bcs/1.080V/125C) |
| latch_cml.qts | 0.3469 (hbt_bcs/1.200V/-40C) | 0.3360 (hbt_bcs/1.200V/-40C) | -0.4528 (hbt_bcs/1.080V/125C) |

- 14 unique HBT device rows: ctle 22, clk_buf_quad 8, latch_cml 6 (matches the npn13G2 instance count of design/rx/netlists/{ctle,latch_cml,clk_buf_quad}.spice; rx_top instantiates the latch 4x, so 54 HBT instances exist in the top assembly).


## Limits missed (first-look comparisons)

- none recorded as `fail` (the latch corners that do not reach the decision level are graded `not_reached`, not `fail` or `error`; they are listed above)

## Not simulated

- `lvl_cml2cmos` (thin-oxide MOS, PSP103 via OSDI): not simulated -- no RX MOS bench exists (the TX benches of issue #80 show the OSDI path works on the fleet since PR #76). It has no HBT, so R3 Vce is not applicable to it; its CMOS levels need a G3-class CMOS-evidence bench, not this record.
- CTLE large-signal/transient node stress: not simulated -- `ctle_op` is a zero-input DC operating point, so the `ctle.*` R3 rows above are quiescent-only. Tracked in #256.
- PDK resistors `rsil`/`rppd` (`r3_cmc` OSDI): not simulated; every resistor in design/rx is an ideal `res` for that reason, so resistor corners (`res_*`) are not exercised.
- The pad bench reports |Zdiff| at two frequencies. SDD11 (R9) and the core-to-pad seam remain open.
- Sampler offset and noise (Monte Carlo, DR-002), CDR, link behaviour, clock duty/quadrature error (R20 +-1 %, +-2 deg) and mismatch: not simulated.
- Full PVT-full grid (135 points): not run; only the 27-point HBT-family grid (MOS corners absent), `hbt_*` sections ganged with `cap_*` and `dio_*`. The spec's 7-point PVT-edge set is a subset of it.
- Unconfirmed: the +-10 % supply tolerance is a proposal (DR-003); temperature -40/27/125 C is a proposal.

## Notes on this run

- **Partial record.** `ctle_ac` (27/27) and `latch_regen` (26/27) returned reports. `pad_ac` was refused `batch_no_capacity` after a 600 s wait. `ctle_op` and `ctle_tran` of the same CTLE netlist are in `../20261227-003105-0cc209d-vce/` and were not re-run, so the renderer's "quiescent-only" CTLE caveat above applies to this directory alone.
- **`latch_regen` is incomplete.** `hbt_wcs/1.200V/125C` aborted (singular matrix, timestep too small): no timing and no R3 value exists for that corner. Its `ok` verdict in the latch table is a renderer artefact and must not be read as a pass.
- **R3 on the latch and clock buffer, 26 corners:** 0 values over a DR-003 limit; highest collector 1.311 V (`latch_xl_qs1`, hbt_bcs/1.320V/125C, 9 mV under 1.32 V). Against `20261123-202156-f5860fa-vce`, which also measured an earlier `latch_cml.spice`, per-measurement increases of up to 0.171 V (collector) and 0.309 V (Vce) appear. They cannot be attributed to the CTLE change from these two records.
- **Decision level:** 9 corners do not reach 0.25 V (the earlier record has 16 `not_reached` measurements, this one 18).
- **Commands as actually run** differ from the generated lines above: requests ran in parallel, each with its own `-o` scratch directory. `ctle_ac` and `pad_ac` used `--wait-for-capacity 600`. The first `latch_regen` attempt (600 s) was refused (`latch_regen.first-attempt.stderr.txt`); the report is from a second attempt (420 s). klt client: repo-local `.venv`, 0.10.0.
- **Margin to watch:** the smallest combined-response ISI margin of the CTLE-code rule is 0.005 at `hbt_wcs/1.320V/-40C` (`sim/bench/records/20261226-221150-5f06a9b-f4-ffe-ctle/`); mismatch and parasitics are not simulated.
- **What the ideal source hides:** the 26 um coupling MIM raises CTLE input capacitance (series C about 90 fF, was 60 fF). With the boost zero near 4 GHz, its loading at 5 GHz across the core-to-pad seam is not covered by these benches.

## Erratum (2026-12-27, PR #486)

This record describes CTLE SHA-256 `228843ad51aeb305b9ea23b73c5f1d0a6b0b8b21938d6f1dc560a61c69c39fda`. The [revised sizing and replay](../20261227-021607-0f02c15-ctle/record.md) cover CTLE `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`, including the R9 impedance and return-loss grids, R10 and the combined CH-A response. The results above apply to the earlier circuit.
