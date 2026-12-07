# RX sizing record 20261123-050201-5214c04

**Sizing evidence, not a spec result.** Nothing here is measured. `spec/target-spec.md` is PROPOSED;
rows R8-R10, R20 are used as draft targets only. Passives are ideal, the pad capacitance is a
placeholder, the clock source is ideal, the CTLE load is a placeholder 80 fF, and the MOS level
converter is not simulated. The grid is the HBT-family PVT set: hbt_typ/bcs/wcs x 1.08/1.2/1.32 V x -40/27/125 C (27 points).

## Pins
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0, tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc` (sim/pdk.json)
- klt: `5dbbad05ff42265c92a6f3d2f20d1bbcd2957d49` (layout/toolchain.json)
- Schematics/netlists: design/rx/ at the commit named in the record id; netlist staleness gate `design/check-netlists.sh`

## Runs

### ctle_ac
- command: `cd sim/rx && klt sim --format json --wait-for-capacity 900 --report-out records/20261123-050201-5214c04/ctle_ac.report.json ctle_ac.request.json`
- ctle_ac exit=0
- status: **pass** (27/27 corners pass, 0 error); engine host worker, ngspice 47, backend job `klt-sim-ef877a61bb87`

### ctle_op
- command: `cd sim/rx && klt sim --format json --wait-for-capacity 900 --report-out records/20261123-050201-5214c04/ctle_op.report.json ctle_op.request.json`
- ctle_op exit=0
- status: **pass** (27/27 corners pass, 0 error); engine host worker, ngspice 47, backend job `klt-sim-7bff12998cc5`

### ctle_tran
- command: `cd sim/rx && klt sim --format json --wait-for-capacity 900 --report-out records/20261123-050201-5214c04/ctle_tran.report.json ctle_tran.request.json`
- ctle_tran exit=0
- status: **pass** (27/27 corners pass, 0 error); engine host worker, ngspice 47, backend job `klt-sim-5ed5f2ae88ca`

### latch_regen
- command: `cd sim/rx && klt sim --format json --wait-for-capacity 900 --report-out records/20261123-050201-5214c04/latch_regen.report.json latch_regen.request.json`
- latch_regen exit=3
- status: **fail** (18/27 corners pass, 0 error); engine host worker, ngspice 47, backend job `klt-sim-235524d04afa`

### pad_ac
- command: `cd sim/rx && klt sim --format json --wait-for-capacity 900 --report-out records/20261123-050201-5214c04/pad_ac.report.json pad_ac.request.json`
- pad_ac exit=0
- status: **pass** (27/27 corners pass, 0 error); engine host worker, ngspice 47, backend job `klt-sim-4dfc74c0fbab`

## CTLE AC response per setting (peaking = gain at 5 GHz minus gain at 0.1 GHz, differential, dB)

Code = c2c1c0. First-look comparison with R10: 0-10 dB peaking at 5 GHz in >= 8 steps (code 0 <= 1 dB, code 7 >= 10 dB, monotonic in between); the `check` column applies that.

| corner | c0 | c1 | c2 | c3 | c4 | c5 | c6 | c7 | gain@0.1G c0 / c7 | gain@5G c7 | check |
|---|---|---|---|---|---|---|---|---|---|---|---|
| hbt_typ/1.080V/-40C | 0.60 | 4.08 | 6.19 | 7.53 | 8.42 | 9.01 | 9.42 | 9.71 | -17.87 / -12.82 | -3.11 | c7 < 10 dB |
| hbt_typ/1.080V/27C | 0.02 | 3.96 | 6.23 | 7.64 | 8.57 | 9.18 | 9.61 | 9.90 | -15.15 / -10.32 | -0.42 | c7 < 10 dB |
| hbt_typ/1.080V/125C | 0.03 | 3.89 | 6.14 | 7.57 | 8.51 | 9.15 | 9.60 | 9.91 | -14.11 / -9.61 | 0.29 | c7 < 10 dB |
| hbt_typ/1.200V/-40C | -0.19 | 4.06 | 6.40 | 7.83 | 8.75 | 9.35 | 9.76 | 10.03 | -13.87 / -8.91 | 1.12 | ok |
| hbt_typ/1.200V/27C | -0.21 | 4.00 | 6.35 | 7.80 | 8.74 | 9.36 | 9.78 | 10.07 | -13.58 / -8.83 | 1.24 | ok |
| hbt_typ/1.200V/125C | -0.10 | 3.89 | 6.19 | 7.64 | 8.59 | 9.24 | 9.69 | 9.99 | -13.38 / -8.97 | 1.02 | c7 < 10 dB |
| hbt_typ/1.320V/-40C | -0.28 | 4.09 | 6.47 | 7.92 | 8.84 | 9.44 | 9.84 | 10.11 | -13.04 / -8.12 | 1.99 | ok |
| hbt_typ/1.320V/27C | -0.28 | 4.02 | 6.40 | 7.86 | 8.81 | 9.43 | 9.85 | 10.13 | -13.02 / -8.32 | 1.81 | ok |
| hbt_typ/1.320V/125C | -0.19 | 3.84 | 6.15 | 7.61 | 8.56 | 9.21 | 9.64 | 9.93 | -13.01 / -8.68 | 1.25 | c7 < 10 dB |
| hbt_bcs/1.080V/-40C | 0.28 | 4.13 | 6.42 | 7.88 | 8.86 | 9.53 | 10.00 | 10.33 | -17.29 / -12.75 | -2.42 | ok |
| hbt_bcs/1.080V/27C | -0.08 | 4.07 | 6.45 | 7.95 | 8.95 | 9.62 | 10.09 | 10.42 | -14.84 / -10.42 | -0.00 | ok |
| hbt_bcs/1.080V/125C | -0.03 | 3.99 | 6.33 | 7.82 | 8.82 | 9.50 | 9.97 | 10.30 | -13.89 / -9.67 | 0.63 | ok |
| hbt_bcs/1.200V/-40C | -0.22 | 4.16 | 6.61 | 8.13 | 9.13 | 9.79 | 10.25 | 10.56 | -13.64 / -9.16 | 1.40 | ok |
| hbt_bcs/1.200V/27C | -0.24 | 4.10 | 6.54 | 8.07 | 9.07 | 9.74 | 10.21 | 10.52 | -13.39 / -9.02 | 1.50 | ok |
| hbt_bcs/1.200V/125C | -0.13 | 3.98 | 6.34 | 7.84 | 8.84 | 9.52 | 9.99 | 10.31 | -13.20 / -9.05 | 1.27 | ok |
| hbt_bcs/1.320V/-40C | -0.29 | 4.19 | 6.66 | 8.19 | 9.19 | 9.85 | 10.30 | 10.61 | -12.85 / -8.40 | 2.21 | ok |
| hbt_bcs/1.320V/27C | -0.29 | 4.11 | 6.57 | 8.10 | 9.10 | 9.78 | 10.24 | 10.55 | -12.85 / -8.52 | 2.03 | ok |
| hbt_bcs/1.320V/125C | -0.22 | 3.88 | 6.23 | 7.72 | 8.69 | 9.35 | 9.78 | 10.07 | -12.87 / -8.77 | 1.31 | ok |
| hbt_wcs/1.080V/-40C | 1.14 | 4.11 | 5.99 | 7.18 | 7.98 | 8.50 | 8.87 | 9.12 | -18.67 / -13.18 | -4.06 | c0 > 1 dB; c7 < 10 dB |
| hbt_wcs/1.080V/27C | 0.19 | 3.87 | 6.02 | 7.35 | 8.22 | 8.80 | 9.19 | 9.46 | -15.53 / -10.41 | -0.95 | c7 < 10 dB |
| hbt_wcs/1.080V/125C | 0.14 | 3.80 | 5.97 | 7.36 | 8.28 | 8.90 | 9.34 | 9.64 | -14.37 / -9.77 | -0.13 | c7 < 10 dB |
| hbt_wcs/1.200V/-40C | -0.14 | 3.95 | 6.20 | 7.55 | 8.40 | 8.96 | 9.33 | 9.57 | -14.12 / -8.77 | 0.80 | c7 < 10 dB |
| hbt_wcs/1.200V/27C | -0.15 | 3.91 | 6.18 | 7.57 | 8.47 | 9.06 | 9.45 | 9.72 | -13.80 / -8.80 | 0.93 | c7 < 10 dB |
| hbt_wcs/1.200V/125C | -0.05 | 3.81 | 6.06 | 7.49 | 8.43 | 9.07 | 9.51 | 9.82 | -13.58 / -9.11 | 0.71 | c7 < 10 dB |
| hbt_wcs/1.320V/-40C | -0.27 | 3.99 | 6.29 | 7.67 | 8.53 | 9.09 | 9.45 | 9.69 | -13.23 / -7.93 | 1.76 | c7 < 10 dB |
| hbt_wcs/1.320V/27C | -0.24 | 3.94 | 6.26 | 7.67 | 8.58 | 9.18 | 9.57 | 9.84 | -13.20 / -8.27 | 1.57 | c7 < 10 dB |
| hbt_wcs/1.320V/125C | -0.14 | 3.81 | 6.10 | 7.55 | 8.50 | 9.15 | 9.60 | 9.90 | -13.19 / -8.82 | 1.09 | c7 < 10 dB |

- Corners meeting the first-look R10 check (c0 <= 1 dB, c7 >= 10 dB, monotonic): 13 of 27.

## CTLE output common mode (V, code 7)

| corner | out CM |
|---|---|
| hbt_typ/1.080V/-40C | 1.038 |
| hbt_typ/1.080V/27C | 0.961 |
| hbt_typ/1.080V/125C | 0.834 |
| hbt_typ/1.200V/-40C | 1.028 |
| hbt_typ/1.200V/27C | 0.940 |
| hbt_typ/1.200V/125C | 0.813 |
| hbt_typ/1.320V/-40C | 0.988 |
| hbt_typ/1.320V/27C | 0.904 |
| hbt_typ/1.320V/125C | 0.784 |
| hbt_bcs/1.080V/-40C | 1.032 |
| hbt_bcs/1.080V/27C | 0.949 |
| hbt_bcs/1.080V/125C | 0.809 |
| hbt_bcs/1.200V/-40C | 1.015 |
| hbt_bcs/1.200V/27C | 0.920 |
| hbt_bcs/1.200V/125C | 0.777 |
| hbt_bcs/1.320V/-40C | 0.969 |
| hbt_bcs/1.320V/27C | 0.876 |
| hbt_bcs/1.320V/125C | 0.738 |
| hbt_wcs/1.080V/-40C | 1.045 |
| hbt_wcs/1.080V/27C | 0.976 |
| hbt_wcs/1.080V/125C | 0.865 |
| hbt_wcs/1.200V/-40C | 1.043 |
| hbt_wcs/1.200V/27C | 0.965 |
| hbt_wcs/1.200V/125C | 0.856 |
| hbt_wcs/1.320V/-40C | 1.011 |
| hbt_wcs/1.320V/27C | 0.939 |
| hbt_wcs/1.320V/125C | 0.841 |

## CTLE transient node stress (R3 per-device, issue #256)

The `ctle_op` cards above are quiescent (inputs at dc 0); every number in this section is a
`.meas tran` maximum over a driven run: 2 ns at one polarity (settled worst-case long run),
then 5 GHz alternation (200 ps period, 20 ps edges), all 8 peaking codes, 27-corner grid.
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
| q1 | 1.054 | 1.039 | -0.721 | pass |
| q2 | 1.067 | 1.045 | -0.721 | pass |
| qfa | 1.054 | 1.037 | -0.719 | pass |
| qfb | 1.067 | 1.046 | -0.717 | pass |
| qa0 | 0.560 | 0.339 | -0.721 | pass |
| qb0 | 0.562 | 0.349 | -0.718 | pass |
| spa0 | 1.054 | 0.808 | -0.470 | pass |
| sna0 | 1.067 | 0.823 | -0.470 | pass |
| spb0 | 1.067 | 0.805 | -0.467 | pass |
| snb0 | 1.054 | 0.811 | -0.467 | pass |
| qa1 | 0.560 | 0.339 | -0.721 | pass |
| qb1 | 0.562 | 0.349 | -0.718 | pass |
| spa1 | 1.054 | 0.808 | -0.470 | pass |
| sna1 | 1.067 | 0.823 | -0.470 | pass |
| spb1 | 1.067 | 0.805 | -0.467 | pass |
| snb1 | 1.054 | 0.811 | -0.467 | pass |
| qa2 | 0.560 | 0.339 | -0.721 | pass |
| qb2 | 0.562 | 0.349 | -0.718 | pass |
| spa2 | 1.054 | 0.808 | -0.470 | pass |
| sna2 | 1.067 | 0.823 | -0.470 | pass |
| spb2 | 1.067 | 0.805 | -0.467 | pass |
| snb2 | 1.054 | 0.811 | -0.467 | pass |
- `lo` worst Vc: 1.067 V (limit 1.32 V) -- device `q2`, code 7, hbt_wcs/1.200V/-40C.
- `lo` worst Vce: 1.046 V (limit 1.4 V) -- device `qfb`, code 7, hbt_wcs/1.080V/-40C.
- `lo` worst rev Vbe: -0.467 V (limit 1.0 V) -- device `spb2`, code 0, hbt_bcs/1.080V/125C.

### level `hi` (800 mVppd): worst over all 8 codes and all 27 corners, per device

| device | Vc (V) | Vce (V) | rev Vbe (V) | verdict |
|---|---|---|---|---|
| q1 | 1.208 | 1.196 | -0.640 | pass |
| q2 | 1.316 | 1.297 | -0.639 | pass |
| qfa | 1.208 | 1.173 | -0.670 | pass |
| qfb | 1.316 | 1.309 | -0.561 | pass |
| qa0 | 0.590 | 0.469 | -0.671 | pass |
| qb0 | 0.633 | 0.601 | -0.561 | pass |
| spa0 | 1.208 | 0.818 | -0.423 | pass |
| sna0 | 1.316 | 0.927 | -0.423 | pass |
| spb0 | 1.316 | 0.806 | -0.335 | pass |
| snb0 | 1.208 | 0.878 | -0.336 | pass |
| qa1 | 0.590 | 0.470 | -0.671 | pass |
| qb1 | 0.633 | 0.601 | -0.561 | pass |
| spa1 | 1.208 | 0.819 | -0.423 | pass |
| sna1 | 1.316 | 0.927 | -0.424 | pass |
| spb1 | 1.316 | 0.807 | -0.334 | pass |
| snb1 | 1.208 | 0.878 | -0.335 | pass |
| qa2 | 0.591 | 0.470 | -0.671 | pass |
| qb2 | 0.633 | 0.601 | -0.561 | pass |
| spa2 | 1.208 | 0.821 | -0.423 | pass |
| sna2 | 1.316 | 0.928 | -0.424 | pass |
| spb2 | 1.316 | 0.807 | -0.333 | pass |
| snb2 | 1.208 | 0.878 | -0.336 | pass |
- `hi` worst Vc: 1.316 V (limit 1.32 V) -- device `q2`, code 7, hbt_wcs/1.320V/-40C.
- `hi` worst Vce: 1.309 V (limit 1.4 V) -- device `qfb`, code 7, hbt_wcs/1.320V/-40C.
- `hi` worst rev Vbe: -0.333 V (limit 1.0 V) -- device `spb2`, code 0, hbt_wcs/1.080V/125C.
- Corners with an error or a measurement that returned no value (listed, not dropped): 0
- Nonzero swing reached the outputs at `lo`: differential output swing 8.6-83.0 mV pk-pk over the grid (input 50 mVppd).
- Nonzero swing reached the outputs at `hi`: differential output swing 162.5-1138.4 mV pk-pk over the grid (input 800 mVppd).
- Per-device values for every corner and code are in `ctle_tran.report.json` in this directory.

## Latch regeneration at 5 GHz (clock buffer + latch, ps)

Time from the clock edge that closes the sample phase to |q| reaching a fixed level, +-10 mV differential input. First-look limit: 100 ps (half period at 5 GHz). Two fixed absolute levels, neither swing-relative:

- **0.25 V (decision level)** -- the level the behavioural link benches need the sampler to resolve to. A corner whose |q| asymptotes below it is recorded `not reached` (`on_unreached: "null"`), which is a swing verdict, not a timing one.
- **0.10 V (floor level)** -- low enough that every corner in this grid crosses it, so a regeneration *speed* is returned even where the decision level is not reached.

`verdict` compares the corner against the 100 ps limit and names the cause: `swing` = the decision level is never reached (the floor-level time shows the latch is not slow), `speed` = a level is reached but later than 100 ps.

| corner | up @0.25 V | dn @0.25 V | up @0.10 V | dn @0.10 V | peak \|q\| (V) | q swing (V) | verdict |
|---|---|---|---|---|---|---|---|
| hbt_typ/1.080V/-40C | not reached | not reached | 10.6 | 10.2 | 0.176 | 0.35 | swing: peak \|q\| 0.176 V < 0.25 V |
| hbt_typ/1.080V/27C | not reached | not reached | 8.6 | 8.0 | 0.222 | 0.44 | swing: peak \|q\| 0.222 V < 0.25 V |
| hbt_typ/1.080V/125C | 71.4 | 66.2 | 8.1 | 7.3 | 0.286 | 0.57 | ok |
| hbt_typ/1.200V/-40C | 85.8 | 84.5 | 5.0 | 4.7 | 0.320 | 0.64 | ok |
| hbt_typ/1.200V/27C | 19.3 | 18.5 | 4.7 | 4.2 | 0.365 | 0.73 | ok |
| hbt_typ/1.200V/125C | 13.7 | 13.1 | 4.9 | 4.4 | 0.414 | 0.83 | ok |
| hbt_typ/1.320V/-40C | 13.4 | 11.6 | 3.6 | 3.2 | 0.458 | 0.92 | ok |
| hbt_typ/1.320V/27C | 11.4 | 10.4 | 3.6 | 3.1 | 0.500 | 1.00 | ok |
| hbt_typ/1.320V/125C | 10.1 | 9.6 | 3.8 | 3.4 | 0.514 | 1.03 | ok |
| hbt_bcs/1.080V/-40C | not reached | not reached | 6.9 | 6.6 | 0.206 | 0.41 | swing: peak \|q\| 0.206 V < 0.25 V |
| hbt_bcs/1.080V/27C | 92.5 | 92.3 | 5.3 | 5.0 | 0.261 | 0.52 | ok |
| hbt_bcs/1.080V/125C | 18.3 | 17.5 | 4.6 | 4.1 | 0.336 | 0.67 | ok |
| hbt_bcs/1.200V/-40C | 22.0 | 18.4 | 3.3 | 3.1 | 0.370 | 0.74 | ok |
| hbt_bcs/1.200V/27C | 13.5 | 12.2 | 2.7 | 2.4 | 0.423 | 0.85 | ok |
| hbt_bcs/1.200V/125C | 10.1 | 9.5 | 2.7 | 2.4 | 0.477 | 0.96 | ok |
| hbt_bcs/1.320V/-40C | 8.4 | 7.3 | 2.0 | 1.7 | 0.527 | 1.06 | ok |
| hbt_bcs/1.320V/27C | 7.7 | 7.0 | 1.8 | 1.5 | 0.558 | 1.12 | ok |
| hbt_bcs/1.320V/125C | 7.3 | 6.9 | 2.0 | 1.8 | 0.569 | 1.14 | ok |
| hbt_wcs/1.080V/-40C | not reached | not reached | 17.5 | 16.8 | 0.148 | 0.30 | swing: peak \|q\| 0.148 V < 0.25 V |
| hbt_wcs/1.080V/27C | not reached | not reached | 14.1 | 13.1 | 0.187 | 0.37 | swing: peak \|q\| 0.187 V < 0.25 V |
| hbt_wcs/1.080V/125C | not reached | not reached | 14.1 | 12.6 | 0.240 | 0.48 | swing: peak \|q\| 0.240 V < 0.25 V |
| hbt_wcs/1.200V/-40C | 93.9 | 93.7 | 6.9 | 6.4 | 0.278 | 0.56 | ok |
| hbt_wcs/1.200V/27C | 67.7 | 50.1 | 7.0 | 6.3 | 0.313 | 0.63 | ok |
| hbt_wcs/1.200V/125C | 19.8 | 18.6 | 7.6 | 6.8 | 0.352 | 0.71 | ok |
| hbt_wcs/1.320V/-40C | 20.7 | 18.4 | 5.1 | 4.7 | 0.401 | 0.80 | ok |
| hbt_wcs/1.320V/27C | 15.3 | 14.3 | 5.2 | 4.7 | 0.433 | 0.87 | ok |
| hbt_wcs/1.320V/125C | 13.3 | 12.4 | 5.5 | 5.0 | 0.454 | 0.91 | ok |

- Corners where |q| never reached the 0.25 V decision level (recorded `not_reached`, a swing limit -- the floor-level time at the same corner shows the latch still regenerates): 6 -- hbt_typ/1.080V/-40C, hbt_typ/1.080V/27C, hbt_bcs/1.080V/-40C, hbt_wcs/1.080V/-40C, hbt_wcs/1.080V/27C, hbt_wcs/1.080V/125C
- Corners that reached 0.25 V but slower than 100 ps (a speed limit): 0
- Corners slower than 100 ps to the 0.10 V floor level: 0
- Top-level `not_reached` measurement count in the report: 12; `errored`: 0.

## Termination + pad first-look |Zdiff| (ohm, placeholder 50 fF pads)

| corner | 0.1 GHz | 5 GHz |
|---|---|---|
| hbt_typ/1.080V/-40C | 99.9 | 95.8 |
| hbt_typ/1.080V/27C | 99.9 | 95.7 |
| hbt_typ/1.080V/125C | 99.9 | 95.5 |
| hbt_typ/1.200V/-40C | 99.9 | 95.9 |
| hbt_typ/1.200V/27C | 99.9 | 95.8 |
| hbt_typ/1.200V/125C | 99.9 | 95.5 |
| hbt_typ/1.320V/-40C | 99.9 | 96.0 |
| hbt_typ/1.320V/27C | 99.9 | 95.8 |
| hbt_typ/1.320V/125C | 99.9 | 95.4 |
| hbt_bcs/1.080V/-40C | 99.9 | 96.0 |
| hbt_bcs/1.080V/27C | 99.9 | 96.0 |
| hbt_bcs/1.080V/125C | 99.9 | 95.8 |
| hbt_bcs/1.200V/-40C | 99.9 | 96.1 |
| hbt_bcs/1.200V/27C | 99.9 | 96.0 |
| hbt_bcs/1.200V/125C | 99.9 | 95.8 |
| hbt_bcs/1.320V/-40C | 99.9 | 96.2 |
| hbt_bcs/1.320V/27C | 99.9 | 96.0 |
| hbt_bcs/1.320V/125C | 99.9 | 95.7 |
| hbt_wcs/1.080V/-40C | 99.9 | 95.4 |
| hbt_wcs/1.080V/27C | 99.9 | 95.4 |
| hbt_wcs/1.080V/125C | 99.8 | 95.1 |
| hbt_wcs/1.200V/-40C | 99.9 | 95.7 |
| hbt_wcs/1.200V/27C | 99.9 | 95.5 |
| hbt_wcs/1.200V/125C | 99.8 | 95.1 |
| hbt_wcs/1.320V/-40C | 99.9 | 95.8 |
| hbt_wcs/1.320V/27C | 99.9 | 95.5 |
| hbt_wcs/1.320V/125C | 99.8 | 95.1 |

## HBT node stress versus DR-003 (collector <= 1.32 V, Vce <= 1.40 V, reverse Vbe <= 1.0 V)

- Highest collector node: `latch_xl_qs1_vc_max` = 1.390 V at hbt_bcs/1.320V/125C.
- Highest Vce: `ctle_hi_c7_xdh7_qfb_vce_max` = 1.309 V at hbt_wcs/1.320V/-40C (ctle_tran only; BVCEO 1.4 V).
- Largest reverse Vbe (Ve - Vb; negative = still forward biased): `latch_xl_qh1_vbe_rev_max` = -0.178 V at hbt_bcs/1.320V/125C.
- Over a DR-003 limit: 35 (corner, node) pairs across 6 nodes. Worst per node:
  - `latch_xl_qs1_vc_max` = 1.390 V at hbt_bcs/1.320V/125C
  - `latch_xl_qh1_vc_max` = 1.390 V at hbt_bcs/1.320V/125C
  - `latch_xl_qs2_vc_max` = 1.348 V at hbt_bcs/1.320V/125C
  - `latch_xl_qh2_vc_max` = 1.348 V at hbt_bcs/1.320V/125C
  - `clk_xclk_qq2a_vc_max` = 1.324 V at hbt_bcs/1.320V/-40C
  - `clk_xclk_qq2b_vc_max` = 1.324 V at hbt_bcs/1.320V/-40C
- Per-node values for every HBT, corner and CTLE code are in the `*.report.json` files in this directory.

## Limits missed (first-look comparisons)

- none recorded as `fail` (the latch corners that do not reach the decision level are graded `not_reached`, not `fail` or `error`; they are listed above)

## Not simulated

- `lvl_cml2cmos` (thin-oxide MOS, PSP103 via OSDI): not simulated; the host ngspice cannot load OSDI v0.4 and batch jobs staging `.osdi` inputs fail (klayout-tools#3818, #3819; sim/README.md; blocked on #3).
- PDK resistors `rsil`/`rppd` (`r3_cmc` OSDI): not simulated; every resistor in design/rx is an ideal `res` for that reason, so resistor corners (`res_*`) are not exercised.
- Pad/ESD capacitance at 5 GHz, SDD11 (R9) and the core-to-pad seam: not simulated beyond the placeholder |Zdiff| above; owned by #24/#28.
- Sampler offset and noise (Monte Carlo, DR-002), CDR, link behaviour, clock duty/quadrature error (R20 +-1 %, +-2 deg) and mismatch: not simulated.
- Full PVT-full grid (135 points): not run; only the 27-point HBT-family grid (MOS corners absent), `hbt_*` sections ganged with `cap_*` and `dio_*`. The spec's 7-point PVT-edge set is a subset of it.
- Unconfirmed: the +-10 % supply tolerance is a proposal (DR-003); temperature -40/27/125 C is a proposal.

### Margin note (appended after render, 2026-11-23)

No DR-003 limit is exceeded at either input level, but the `hi`-level collector
margin is thin: worst Vc 1.316 V against the 1.32 V limit (4 mV, device `q2`,
code 7, hbt_wcs/1.320V/-40C), worst Vce 1.309 V against 1.4 V. The peak moves
with the +10 % supply, not with the input level alone (`lo` worst Vc is
1.067 V): the rail, not the signal, sets the ceiling. A future re-sizing that
raises the CTLE load resistance or the supply beyond +10 % would cross it.
Reverse Vbe never leaves forward bias anywhere in the grid (worst -0.333 V).

## Erratum (2026-11-23, issue #256, PR #257)

The CTLE transient section of this record drove a **single polarity** of the
settled long run on each input source, so half of the 22 `ctle.*` HBTs were
under-stressed (symmetric pairs differed by 76-158 mV at hbt_wcs/1.320V/-40C,
code 7, `hi`) and 96 per-device values sat below their `ctle_op` DC value.
Its worst-case Vc/Vce/reverse-Vbe figures, including the 1.316 V Vc and the
4 mV margin quoted above, are therefore **not** the true transient peaks.
The corrected bench drives both polarities; its record is
`records/20261123-102613-14d2158`. The original text above is unchanged.

## Erratum (2026-12-01, issue #299, PR #307)

This record describes the latch input as "+-10 mV differential input". The
deck (`sim/rx/latch_regen.sp`, since its first commit `ace29de`) drives the
two input legs with opposite-polarity +-10 mV sources, so the differential
stimulus is **+-10 mV per leg, i.e. +-20 mV differential (40 mV peak to
peak)**, with a transition every 200 ps and a 400 ps period. The original
wording therefore understates the differential swing 2x. Only this prose is
affected: the decks, reports and numbers are unchanged, and nothing was
re-simulated (the runs used the stimulus described here). The same
correction for the deck comment, the HBT renderer and the MOS record is
PR #254 (issue #241); this erratum is appended to the nine records that
predate it. The original text above is unchanged.


## Erratum (2026-12-07, issue #266, PR #268)

PR #268 revised the latch and quadrature buffer load returns and changed the
latch bench from fixed data common mode to code-7 CTLE bias. The measurements
above describe the as-run inputs listed below.
Use the [December sizing study](../20261207-rx-collector-ceiling/record.md)
for the revised design. The new SHA-256 values below are from revision
`5aae2223dd168d0182a3356ad77184ae2cd89e61`.

| Report | Repository input | As-run SHA-256 | New SHA-256 |
|---|---|---|---|
| [latch_regen.report.json](latch_regen.report.json) | `sim/rx/latch_regen.sp` | `cf796048c6fe34209c73e90ed66951cc30813a9cfb22b8f11c26b4683260ba14` | `299c269ba2b857860e3d0ba13d8d15b3965c9140843752af074edb55acb5aaf1` |
| [latch_regen.report.json](latch_regen.report.json) | `design/rx/netlists/latch_cml.spice` | `f829d16d83c2bc026d5aff9b7edc14206956a1c73b31df5d29fc2ca1b368166a` | `1d0996da4c387373e1c9137ed3e46752df900dc9a7eb03498f0e7b38ccadc30c` |
| [latch_regen.report.json](latch_regen.report.json) | `design/rx/netlists/clk_buf_quad.spice` | `95f3356809f3bff3f6d1c25738b3faa73182ce099689abf19f7417e2018ed148` | `aa4c0b4f7f73113c4439d82328939f69ae4d6c5ce19b04b29b2c662c71c3978c` |
