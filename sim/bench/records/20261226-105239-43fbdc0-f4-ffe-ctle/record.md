# F4 record 20261226-105239-43fbdc0-f4-ffe-ctle: CTLE and FFE settings across PVT and their combined CH-A pulse response (issue #460)

**Simulated, never measured; not a signoff.** R5 and R10 are PROPOSED rows of `spec/target-spec.md` (issue #2, not ratified) and are graded here against the first-look rules stated in each section. The operator ruling of 2026-12-25 on PR #47 holds ratification until EE findings F1 to F4 are simulated; this record is F4.

## Corner set against the spec

The F4 requests target the **27-point HBT-family grid**: `hbt_typ/bcs/wcs` x 1.08/1.2/1.32 V x -40/27/125 C, with CAP and DIO sections ganged to the same typ/bcs/wcs index. It is **not PVT-full** (the spec's 135 points). Left out, and why:

- the five MOS sections (`mos_tt/ff/ss/fs/sf`): no MOS device is in either deck. The TX deck drives `vbp0..2` from ideal sources at `en*vbn`, so the `ffe_en` CMOS cell (its own bench: `tx_mos_ffe_en`) is not exercised here.
- resistor corners on the RX side: every resistor in `design/rx/netlists/ctle.spice` is an ideal `res`, so `res_typ/bcs/wcs` cannot act on the CTLE result. The TX deck's `rsil` stand-in carries the ganged `rsh` corner (`res_bcs/typ/wcs`, as `sim/tx/tx_sizing_*`).
- Monte Carlo (mismatch): none.

What that leaves open: the loaded FFE figures hold for an ideal enable drive, so what the `ffe_en` cell's own drive of the `vbp` bases costs the de-emphasis is not in them; the CTLE peaking is what ideal resistors give, so the spread of real resistors is not in these numbers; and no figure here is a distribution over mismatch. The per-corner extrema bound the HBT family, supply and temperature only, and nothing on an omitted axis is graded.

## Pins

- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0, tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc` (sim/pdk.json)
- klt: `0.10.13.dev142+g6772c82548e1` (`6772c82548e191e09cc6cb1dc7f7cee1e33225f5`), from the report provenance
- `f4_ctle_ac_dense`: staged deck sha256 `f2bcf6b514ba07e06d7a8688f50fe8ee7f3c68f48d2e97b48e2b10e74c3d8e67`
- Input `batch-set.json`: sha256 `983d247a0ac9cdb83c90724d8c124a9885d23ac17b9dd15bc179f2f68f9c7e21`
- Input `members/f4_ctle_ac_dense/report.json`: sha256 `553663c6d354020112fdbec9b78776c83844f5ce3f5fd196b86e0c07a3d5dc39`
- Input `inputs/sim/bench/f4_ctle_ac_dense.request.json`: sha256 `b9e069d9291c43f7d88ccb8aeae835975a16e6bb1c694094ccfac8151456ed24`

## Runs

- Runner: `sim/bench/run_f4.sh`. The set envelope is `batch-set.json` (four members, up to four in flight, 600 s capacity wait per pass). Capacity re-submits per request in this run: `f4_ffe_pulse_typ` 1, `f4_ffe_pulse_bcs` 1, `f4_ffe_pulse_wcs` 1, `f4_ctle_ac_dense` 0.
- f4_ffe_pulse_typ: NO REPORT: no report written
- f4_ffe_pulse_bcs: NO REPORT: no report written
- f4_ffe_pulse_wcs: NO REPORT: no report written
- f4_ctle_ac_dense: status **pass** (27/27 corners pass, 0 fail, 0 error), backend job `klt-sim-23e1b1d739a5`
- f4_ctle_ac_dense/hbt_typ/1.080V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_typ/1.200V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_typ/1.320V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_bcs/1.080V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_bcs/1.200V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_bcs/1.320V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_wcs/1.080V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_wcs/1.200V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_wcs/1.320V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping

## Requests without a report in the batch outcome

From the batch-set envelope beside this file (`batch-set.json`; `batch-set.stderr.txt` is the client's log).

| request | status | code | job ids | subsequent report |
|---|---|---|---|---|
| f4_ffe_pulse_typ.request.json | error | not_launched | klt-sim-1933cc835f3f, klt-sim-982095f8023e | none |
| f4_ffe_pulse_bcs.request.json | error | not_launched | klt-sim-9fd36cd45d8d, klt-sim-3b328cdf543f | none |
| f4_ffe_pulse_wcs.request.json | error | not_launched | klt-sim-b862bb2fbc2e, klt-sim-9e2a560f9adb | none |

The client log holds `batch_no_capacity` launch refusals.

## R10: CTLE peaking per setting (dB, gain at 5 GHz minus gain at 0.1 GHz)

Deck `f4_ctle_ac.sp` is `sim/rx/ctle_ac.sp` byte for byte (ideal-source drive, 80 fF placeholder load, ideal resistors); its 0.1 / 2.5 / 5 GHz readings are the same cards as record `sim/rx/records/20261123-102613-14d2158`. Code = c2c1c0. Grade: all 8 settings present; per corner, code 0 <= 1.0 dB, code 7 >= 10 dB, peaking strictly increases with the code. Simulated.

Graded corners: all 27 of the grid.

| code | min peaking (corner) | max peaking (corner) | mean peaking |
|---|---|---|---|
| 0 | -0.29 (hbt_bcs/1.320V/27C) | 1.14 (hbt_wcs/1.080V/-40C) | -0.05 |
| 1 | 3.80 (hbt_wcs/1.080V/125C) | 4.19 (hbt_bcs/1.320V/-40C) | 3.99 |
| 2 | 5.97 (hbt_wcs/1.080V/125C) | 6.66 (hbt_bcs/1.320V/-40C) | 6.29 |
| 3 | 7.18 (hbt_wcs/1.080V/-40C) | 8.19 (hbt_bcs/1.320V/-40C) | 7.72 |
| 4 | 7.98 (hbt_wcs/1.080V/-40C) | 9.19 (hbt_bcs/1.320V/-40C) | 8.66 |
| 5 | 8.50 (hbt_wcs/1.080V/-40C) | 9.85 (hbt_bcs/1.320V/-40C) | 9.29 |
| 6 | 8.87 (hbt_wcs/1.080V/-40C) | 10.30 (hbt_bcs/1.320V/-40C) | 9.72 |
| 7 | 9.12 (hbt_wcs/1.080V/-40C) | 10.61 (hbt_bcs/1.320V/-40C) | 10.01 |

Defined step sizes (peaking[k+1] - peaking[k]) across available pairs: min 0.24 dB, max 4.47 dB (8 settings = 7 steps).

R10 verdict: **13 of 27 graded corners** meet the grade. 13 of 27 graded corners reach the 10 dB R10 asks for at code 7. The largest code-7 peaking is 10.61 dB, above the 10.18 dB CH-A loses at 5 GHz.

| corner | c0 | c1 | c2 | c3 | c4 | c5 | c6 | c7 | grade |
|---|---|---|---|---|---|---|---|---|---|
| hbt_typ/1.080V/-40C | 0.60 | 4.08 | 6.19 | 7.53 | 8.42 | 9.01 | 9.42 | 9.71 | c7 9.71 dB < 10 |
| hbt_typ/1.080V/27C | 0.02 | 3.96 | 6.23 | 7.64 | 8.57 | 9.18 | 9.61 | 9.90 | c7 9.90 dB < 10 |
| hbt_typ/1.080V/125C | 0.03 | 3.89 | 6.14 | 7.57 | 8.51 | 9.15 | 9.60 | 9.91 | c7 9.91 dB < 10 |
| hbt_typ/1.200V/-40C | -0.19 | 4.06 | 6.40 | 7.83 | 8.75 | 9.35 | 9.76 | 10.03 | ok |
| hbt_typ/1.200V/27C | -0.21 | 4.00 | 6.35 | 7.80 | 8.74 | 9.36 | 9.78 | 10.07 | ok |
| hbt_typ/1.200V/125C | -0.10 | 3.89 | 6.19 | 7.64 | 8.59 | 9.24 | 9.69 | 9.99 | c7 9.99 dB < 10 |
| hbt_typ/1.320V/-40C | -0.28 | 4.09 | 6.47 | 7.92 | 8.84 | 9.44 | 9.84 | 10.11 | ok |
| hbt_typ/1.320V/27C | -0.28 | 4.02 | 6.40 | 7.86 | 8.81 | 9.43 | 9.85 | 10.13 | ok |
| hbt_typ/1.320V/125C | -0.19 | 3.84 | 6.15 | 7.61 | 8.56 | 9.21 | 9.64 | 9.93 | c7 9.93 dB < 10 |
| hbt_bcs/1.080V/-40C | 0.28 | 4.13 | 6.42 | 7.88 | 8.86 | 9.53 | 10.00 | 10.33 | ok |
| hbt_bcs/1.080V/27C | -0.08 | 4.07 | 6.45 | 7.95 | 8.95 | 9.62 | 10.09 | 10.42 | ok |
| hbt_bcs/1.080V/125C | -0.03 | 3.99 | 6.33 | 7.82 | 8.82 | 9.50 | 9.97 | 10.30 | ok |
| hbt_bcs/1.200V/-40C | -0.22 | 4.16 | 6.61 | 8.13 | 9.13 | 9.79 | 10.25 | 10.56 | ok |
| hbt_bcs/1.200V/27C | -0.24 | 4.10 | 6.54 | 8.07 | 9.07 | 9.74 | 10.21 | 10.52 | ok |
| hbt_bcs/1.200V/125C | -0.13 | 3.98 | 6.34 | 7.84 | 8.84 | 9.52 | 9.99 | 10.31 | ok |
| hbt_bcs/1.320V/-40C | -0.29 | 4.19 | 6.66 | 8.19 | 9.19 | 9.85 | 10.30 | 10.61 | ok |
| hbt_bcs/1.320V/27C | -0.29 | 4.11 | 6.57 | 8.10 | 9.10 | 9.78 | 10.24 | 10.55 | ok |
| hbt_bcs/1.320V/125C | -0.22 | 3.88 | 6.23 | 7.72 | 8.69 | 9.35 | 9.78 | 10.07 | ok |
| hbt_wcs/1.080V/-40C | 1.14 | 4.11 | 5.99 | 7.18 | 7.98 | 8.50 | 8.87 | 9.12 | c0 1.14 dB > 1.0; c7 9.12 dB < 10 |
| hbt_wcs/1.080V/27C | 0.19 | 3.87 | 6.02 | 7.35 | 8.22 | 8.80 | 9.19 | 9.46 | c7 9.46 dB < 10 |
| hbt_wcs/1.080V/125C | 0.14 | 3.80 | 5.97 | 7.36 | 8.28 | 8.90 | 9.34 | 9.64 | c7 9.64 dB < 10 |
| hbt_wcs/1.200V/-40C | -0.14 | 3.95 | 6.20 | 7.55 | 8.40 | 8.96 | 9.33 | 9.57 | c7 9.57 dB < 10 |
| hbt_wcs/1.200V/27C | -0.15 | 3.91 | 6.18 | 7.57 | 8.47 | 9.06 | 9.45 | 9.72 | c7 9.72 dB < 10 |
| hbt_wcs/1.200V/125C | -0.05 | 3.81 | 6.06 | 7.49 | 8.43 | 9.07 | 9.51 | 9.82 | c7 9.82 dB < 10 |
| hbt_wcs/1.320V/-40C | -0.27 | 3.99 | 6.29 | 7.67 | 8.53 | 9.09 | 9.45 | 9.69 | c7 9.69 dB < 10 |
| hbt_wcs/1.320V/27C | -0.24 | 3.94 | 6.26 | 7.67 | 8.58 | 9.18 | 9.57 | 9.84 | c7 9.84 dB < 10 |
| hbt_wcs/1.320V/125C | -0.14 | 3.81 | 6.10 | 7.55 | 8.50 | 9.15 | 9.60 | 9.90 | c7 9.90 dB < 10 |

R10 misses among fully graded corners: hbt_typ/1.080V/-40C (c7 9.71 dB < 10), hbt_typ/1.080V/27C (c7 9.90 dB < 10), hbt_typ/1.080V/125C (c7 9.91 dB < 10), hbt_typ/1.200V/125C (c7 9.99 dB < 10), hbt_typ/1.320V/125C (c7 9.93 dB < 10), hbt_wcs/1.080V/-40C (c0 1.14 dB > 1.0; c7 9.12 dB < 10), hbt_wcs/1.080V/27C (c7 9.46 dB < 10), hbt_wcs/1.080V/125C (c7 9.64 dB < 10), hbt_wcs/1.200V/-40C (c7 9.57 dB < 10), hbt_wcs/1.200V/27C (c7 9.72 dB < 10), hbt_wcs/1.200V/125C (c7 9.82 dB < 10), hbt_wcs/1.320V/-40C (c7 9.69 dB < 10), hbt_wcs/1.320V/27C (c7 9.84 dB < 10), hbt_wcs/1.320V/125C (c7 9.90 dB < 10).

## R5: FFE de-emphasis per setting, loaded driver and pad

Deck `f4_ffe_pulse_*.sp`: bias, two predrivers and `driver_ffe` with the `tx_sizing_*` pad load (4 ohm stand-in, 70.66 fF extracted pad-metal C, PDK ESD clamps, 100 ohm differential). One transient per process corner steps the enable codes 000, 001, 011, 111 (`en2..en0`, 0..3 post-cursor slices) through a steady-low run, an isolated 1-UI pulse, a steady-high run and an isolated low pulse. Simulated.

Definitions, from the simulated waveform: `A_ss` = half the steady-state swing after 6 identical bits; `A_tr` = mean of (isolated-pulse top - mid level) and (mid level - isolated-low-pulse bottom), the transition-bit amplitude. **De-emphasis D = 20 log10(A_tr / A_ss)** (the transition bit is boosted relative to the run; PCIe reports the same quantity negative). The signed ratio `post_over_main` divides the post-cursor by the main cursor of the sampled single-bit response, 1 UI apart. The table reports its magnitude `r`. The two-tap estimate is `D_pulse = 20 log10((1-post_over_main)/(1+post_over_main))` for r < 1. Grade: 4 usable settings per corner, code 0 within ±0.5 dB of zero, code 3 >= 6 dB, and D strictly increases with the code.

**Not graded.** `f4_ffe_pulse_typ`: no report; `f4_ffe_pulse_bcs`: no report; `f4_ffe_pulse_wcs`: no report.

## Combined TX FFE -> CH-A -> CTLE single-bit response

**Simulated (behavioural composition over transistor-level records), never measured.** 32 setting pairs per corner (4 FFE x 8 CTLE), each either composed or listed with the reason it is not. A pair is composed only with a complete TX waveform, defined FFE de-emphasis and pulse ratios, all CTLE complex samples for that code, and a positive composed main cursor.

- TX: the sampled single-bit response of this record's `f4_ffe_pulse_*` reports (32 samples per UI, -1..+5 UI), baseline-subtracted and taken as linear (superposition); the driver's pattern dependence enters only through the isolated pulse.
- Channel: CH-A of `spec/channel/channel_model.py` (R14, DR-004): IL = 1.2 sqrt(f) + 1.5 f dB, **pure 1.0 ns delay, no dispersion, no reflections** -- an analytic model, fitted to no transistor-level record by design.
- CTLE: the **simulated small-signal complex response** of this record's `f4_ctle_ac_dense` report at 23 frequencies from 10 MHz to 15 GHz (real and imaginary parts of `dif`). All 23 frequencies lie on the 10 MHz linear AC sweep grid. The composition linearly interpolates between the 23 samples, uses a real DC point and holds the response flat above 15 GHz (the composition grid runs to 160 GHz). No phase or delay assumption beyond that interpolation; the pulse is re-centred on its peak and the cursors are read on a 1/32 UI grid.

Rule for the setting pair: **least residual ISI per corner**, ISI = sum of |cursor| over +-12 UI excluding the main cursor, divided by the main cursor (worst-case figure). Ties: fewest slices, then lowest CTLE code. `isi` columns: `none` = FFE 0 + CTLE 0; `ctle` = best CTLE code with FFE off; `ffe` = best FFE code with CTLE 0. pre / post = largest |cursor| before / after the main one. No spec row sets an ISI limit; nothing here is graded.

**Not composed.** No corner has both CTLE data and a usable FFE/CTLE setting pair. `f4_ffe_pulse_typ`: no report; `f4_ffe_pulse_bcs`: no report; `f4_ffe_pulse_wcs`: no report; `f4_ctle_ac_dense`: report present.

## Limits missed

- R10: 14 of 27 graded corners miss the grade (listed above). The row is not relaxed; any re-sizing is proposed in its own issue.
- R5: not graded in this record.
- Neither run is PVT-full (see the corner set above).

## Not simulated

- The `ffe_en` CMOS cell loaded by the `vbp` tail bases (`tx_mos_ffe_en` covers its unloaded bias only).
- Bondwire, package, pad-to-pad coupling and a channel with reflections or dispersion; a fitted sampler, offset or noise (no Monte Carlo record exists, DR-002).
- Resistor corners on the CTLE, MOS corners anywhere in these decks, mismatch.
- Post-layout parasitics: every deck is a schematic bench.
