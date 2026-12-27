# F4 record 20261226-221150-5f06a9b-f4-ffe-ctle: CTLE and FFE settings across PVT and their combined CH-A pulse response (issue #460)

**Simulated, never measured; not a signoff.** R5 and R10 are PROPOSED rows of `spec/target-spec.md` (issue #2, not ratified) and are graded here against the first-look rules stated in each section. The operator ruling of 2026-12-25 on PR #47 holds ratification until EE findings F1 to F4 are simulated; this record is F4.

## Corner set against the spec

The F4 requests target the **27-point HBT-family grid**: `hbt_typ/bcs/wcs` x 1.08/1.2/1.32 V x -40/27/125 C, with CAP and DIO sections ganged to the same typ/bcs/wcs index. It is **not PVT-full** (the spec's 135 points). Left out, and why:

- the five MOS sections (`mos_tt/ff/ss/fs/sf`): no MOS device is in either deck. The TX deck drives `vbp0..2` from ideal sources at `en*vbn`, so the `ffe_en` CMOS cell (its own bench: `tx_mos_ffe_en`) is not exercised here.
- resistor corners on the RX side: every resistor in `design/rx/netlists/ctle.spice` is an ideal `res`, so `res_typ/bcs/wcs` cannot act on the CTLE result. The TX deck's `rsil` stand-in carries the ganged `rsh` corner (`res_bcs/typ/wcs`, as `sim/tx/tx_sizing_*`).
- Monte Carlo (mismatch): none.

What that leaves open: the loaded FFE figures hold for an ideal enable drive, so what the `ffe_en` cell's own drive of the `vbp` bases costs the de-emphasis is not in them; the CTLE peaking is what ideal resistors give, so the spread of real resistors is not in these numbers; and no figure here is a distribution over mismatch. The per-corner extrema bound the HBT family, supply and temperature only, and nothing on an omitted axis is graded.

## Pins

- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0, tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc` (sim/pdk.json)
- klt: `0.10.14.dev18+g5014065f81ae` (`5014065f81aec0c0f7c5673f253fea4c9f5f1910`), from the report provenance
- `f4_ffe_pulse_typ`: staged deck sha256 `a17fe46d6cb1bfb148ee581721f4ae2fc8f9516049fe642dc40d40e67a97131e`
- `f4_ffe_pulse_bcs`: staged deck sha256 `0b957afc68d7471e56f6fca78b5977ddf53de71973db23172afedfcb9c0a4a76`
- `f4_ffe_pulse_wcs`: staged deck sha256 `2b6c8fe8974b5d274157e6f29db1bbcaa8235fc3048107da613876fcedbb115d`
- `f4_ctle_ac_dense`: staged deck sha256 `f2bcf6b514ba07e06d7a8688f50fe8ee7f3c68f48d2e97b48e2b10e74c3d8e67`
- Input `batch-set.json`: sha256 `a4f8c76e467b8a417c09f188d38d1e2f1a19e09ab11eb782bba0e5e1843bae33`
- Input `members/f4_ffe_pulse_typ/report.json`: sha256 `fa19b8e297404cbbe2017198fe5be99fc1244c8ad6ba3606c8170edf5e9e4c2e`
- Input `inputs/sim/bench/f4_ffe_pulse_typ.request.json`: sha256 `0913a1c4b090476d9161bf0c160f97c385279a2379ca6f86ff3245877fc5273c`
- Input `members/f4_ffe_pulse_bcs/report.json`: sha256 `21c659155a86a6483bc0279ad36011e23b9770d5782cf14bb97041827225018a`
- Input `inputs/sim/bench/f4_ffe_pulse_bcs.request.json`: sha256 `7aff74e847b559cef62a8c85e2461137473adb0ea2f9ee703a93056c44799b07`
- Input `members/f4_ffe_pulse_wcs/report.json`: sha256 `339736ac3175111c0857270d4b765bfb494adb7983aad07b516cf997d50c2b1e`
- Input `inputs/sim/bench/f4_ffe_pulse_wcs.request.json`: sha256 `02a038a19c865daf02655f7be748cb0135f70f1edc84ee46e74fbb89a7b15958`
- Input `members/f4_ctle_ac_dense/report.json`: sha256 `399aadc9dd2e82417048bbc9c9eeb4c8153233862276f387dec3c6c10f2e63cb`
- Input `inputs/sim/bench/f4_ctle_ac_dense.request.json`: sha256 `b9e069d9291c43f7d88ccb8aeae835975a16e6bb1c694094ccfac8151456ed24`

## Runs

- Runner: `sim/bench/run_f4.sh`. The set envelope is `batch-set.json` (four members, up to four in flight, 600 s capacity wait per pass). Capacity re-submits per request in this run: `f4_ffe_pulse_typ` 0, `f4_ffe_pulse_bcs` 0, `f4_ffe_pulse_wcs` 0, `f4_ctle_ac_dense` 0.
- f4_ffe_pulse_typ: status **pass** (9/9 corners pass, 0 fail, 0 error), backend job `klt-sim-202f54dfa848`
- f4_ffe_pulse_bcs: status **pass** (9/9 corners pass, 0 fail, 0 error), backend job `klt-sim-bd64ba2da6cb`
- f4_ffe_pulse_wcs: status **pass** (9/9 corners pass, 0 fail, 0 error), backend job `klt-sim-5190d4ddc1b3`
- f4_ctle_ac_dense: status **pass** (27/27 corners pass, 0 fail, 0 error), backend job `klt-sim-cf0b42b17420`
- f4_ffe_pulse_typ/typ/1.080V/27C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_typ/typ/1.080V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_typ/typ/1.200V/27C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_typ/typ/1.200V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_typ/typ/1.320V/27C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_typ/typ/1.320V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_bcs/bcs/1.080V/27C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_bcs/bcs/1.080V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_bcs/bcs/1.200V/27C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_bcs/bcs/1.200V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_bcs/bcs/1.320V/27C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_bcs/bcs/1.320V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_wcs/wcs/1.080V/27C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_wcs/wcs/1.080V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_wcs/wcs/1.200V/27C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_wcs/wcs/1.200V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_wcs/wcs/1.320V/27C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ffe_pulse_wcs/wcs/1.320V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_typ/1.080V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_typ/1.200V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_typ/1.320V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_bcs/1.080V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_bcs/1.200V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_bcs/1.320V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_wcs/1.080V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_wcs/1.200V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping
- f4_ctle_ac_dense/hbt_wcs/1.320V/125C (pass): info `dc_homotopy_recovery` — DC operating point recovered via dynamic gmin stepping

## R10: CTLE peaking per setting (dB, gain at 5 GHz minus gain at 0.1 GHz)

Deck `f4_ctle_ac.sp` is `sim/rx/ctle_ac.sp` byte for byte (ideal-source drive, 80 fF placeholder load, ideal resistors); its 0.1 / 2.5 / 5 GHz readings are the same cards as record `sim/rx/records/20261123-102613-14d2158`. Code = c2c1c0. Grade: all 8 settings present; per corner, code 0 <= 1.0 dB, code 7 >= 10 dB, peaking strictly increases with the code. Simulated.

Graded corners: all 27 of the grid.

| code | min peaking (corner) | max peaking (corner) | mean peaking |
|---|---|---|---|
| 0 | -1.03 (hbt_typ/1.080V/-40C) | -0.54 (hbt_bcs/1.320V/-40C) | -0.74 |
| 1 | 1.97 (hbt_bcs/1.320V/125C) | 2.87 (hbt_wcs/1.080V/-40C) | 2.26 |
| 2 | 4.06 (hbt_bcs/1.320V/125C) | 5.44 (hbt_wcs/1.080V/-40C) | 4.53 |
| 3 | 5.78 (hbt_bcs/1.320V/125C) | 7.41 (hbt_wcs/1.080V/-40C) | 6.35 |
| 4 | 7.21 (hbt_bcs/1.320V/125C) | 9.01 (hbt_wcs/1.080V/-40C) | 7.84 |
| 5 | 8.44 (hbt_bcs/1.320V/125C) | 10.35 (hbt_wcs/1.080V/-40C) | 9.12 |
| 6 | 9.52 (hbt_bcs/1.320V/125C) | 11.50 (hbt_wcs/1.080V/-40C) | 10.23 |
| 7 | 10.47 (hbt_bcs/1.320V/125C) | 12.50 (hbt_wcs/1.080V/-40C) | 11.20 |

Defined step sizes (peaking[k+1] - peaking[k]) across available pairs: min 0.95 dB, max 3.69 dB (8 settings = 7 steps).

R10 verdict: **27 of 27 graded corners** meet the grade. 27 of 27 graded corners reach the 10 dB R10 asks for at code 7. The largest code-7 peaking is 12.50 dB, above the 10.18 dB CH-A loses at 5 GHz.

| corner | c0 | c1 | c2 | c3 | c4 | c5 | c6 | c7 | grade |
|---|---|---|---|---|---|---|---|---|---|
| hbt_typ/1.080V/-40C | -1.03 | 2.56 | 5.09 | 7.04 | 8.62 | 9.95 | 11.10 | 12.11 | ok |
| hbt_typ/1.080V/27C | -0.87 | 2.30 | 4.65 | 6.51 | 8.03 | 9.33 | 10.45 | 11.43 | ok |
| hbt_typ/1.080V/125C | -0.78 | 2.23 | 4.50 | 6.31 | 7.80 | 9.07 | 10.17 | 11.14 | ok |
| hbt_typ/1.200V/-40C | -0.70 | 2.26 | 4.53 | 6.35 | 7.85 | 9.14 | 10.25 | 11.23 | ok |
| hbt_typ/1.200V/27C | -0.71 | 2.23 | 4.48 | 6.29 | 7.79 | 9.06 | 10.17 | 11.15 | ok |
| hbt_typ/1.200V/125C | -0.72 | 2.19 | 4.41 | 6.19 | 7.67 | 8.93 | 10.02 | 10.99 | ok |
| hbt_typ/1.320V/-40C | -0.62 | 2.24 | 4.47 | 6.27 | 7.76 | 9.03 | 10.14 | 11.11 | ok |
| hbt_typ/1.320V/27C | -0.66 | 2.21 | 4.43 | 6.22 | 7.71 | 8.98 | 10.08 | 11.06 | ok |
| hbt_typ/1.320V/125C | -0.70 | 2.13 | 4.31 | 6.07 | 7.53 | 8.78 | 9.86 | 10.82 | ok |
| hbt_bcs/1.080V/-40C | -1.02 | 2.32 | 4.75 | 6.66 | 8.21 | 9.53 | 10.67 | 11.67 | ok |
| hbt_bcs/1.080V/27C | -0.78 | 2.14 | 4.38 | 6.19 | 7.69 | 8.97 | 10.08 | 11.06 | ok |
| hbt_bcs/1.080V/125C | -0.71 | 2.08 | 4.26 | 6.02 | 7.48 | 8.74 | 9.83 | 10.80 | ok |
| hbt_bcs/1.200V/-40C | -0.62 | 2.11 | 4.28 | 6.05 | 7.52 | 8.78 | 9.88 | 10.86 | ok |
| hbt_bcs/1.200V/27C | -0.63 | 2.08 | 4.24 | 5.99 | 7.46 | 8.72 | 9.82 | 10.79 | ok |
| hbt_bcs/1.200V/125C | -0.65 | 2.04 | 4.18 | 5.91 | 7.36 | 8.61 | 9.70 | 10.66 | ok |
| hbt_bcs/1.320V/-40C | -0.54 | 2.10 | 4.22 | 5.96 | 7.43 | 8.68 | 9.78 | 10.74 | ok |
| hbt_bcs/1.320V/27C | -0.58 | 2.06 | 4.19 | 5.93 | 7.39 | 8.64 | 9.74 | 10.70 | ok |
| hbt_bcs/1.320V/125C | -0.66 | 1.97 | 4.06 | 5.78 | 7.21 | 8.44 | 9.52 | 10.47 | ok |
| hbt_wcs/1.080V/-40C | -0.82 | 2.87 | 5.44 | 7.41 | 9.01 | 10.35 | 11.50 | 12.50 | ok |
| hbt_wcs/1.080V/27C | -0.93 | 2.45 | 4.89 | 6.78 | 8.33 | 9.63 | 10.76 | 11.75 | ok |
| hbt_wcs/1.080V/125C | -0.82 | 2.37 | 4.71 | 6.55 | 8.05 | 9.34 | 10.44 | 11.42 | ok |
| hbt_wcs/1.200V/-40C | -0.78 | 2.39 | 4.75 | 6.61 | 8.13 | 9.43 | 10.55 | 11.53 | ok |
| hbt_wcs/1.200V/27C | -0.78 | 2.35 | 4.69 | 6.53 | 8.05 | 9.34 | 10.45 | 11.43 | ok |
| hbt_wcs/1.200V/125C | -0.76 | 2.31 | 4.61 | 6.42 | 7.92 | 9.19 | 10.29 | 11.25 | ok |
| hbt_wcs/1.320V/-40C | -0.69 | 2.37 | 4.68 | 6.51 | 8.03 | 9.31 | 10.43 | 11.41 | ok |
| hbt_wcs/1.320V/27C | -0.72 | 2.33 | 4.63 | 6.46 | 7.97 | 9.25 | 10.36 | 11.34 | ok |
| hbt_wcs/1.320V/125C | -0.73 | 2.27 | 4.52 | 6.31 | 7.79 | 9.05 | 10.14 | 11.10 | ok |

R10 misses among fully graded corners: none.

## R5: FFE de-emphasis per setting, loaded driver and pad

Deck `f4_ffe_pulse_*.sp`: bias, two predrivers and `driver_ffe` with the `tx_sizing_*` pad load (4 ohm stand-in, 70.66 fF extracted pad-metal C, PDK ESD clamps, 100 ohm differential). One transient per process corner steps the enable codes 000, 001, 011, 111 (`en2..en0`, 0..3 post-cursor slices) through a steady-low run, an isolated 1-UI pulse, a steady-high run and an isolated low pulse. Simulated.

Definitions, from the simulated waveform: `A_ss` = half the steady-state swing after 6 identical bits; `A_tr` = mean of (isolated-pulse top - mid level) and (mid level - isolated-low-pulse bottom), the transition-bit amplitude. **De-emphasis D = 20 log10(A_tr / A_ss)** (the transition bit is boosted relative to the run; PCIe reports the same quantity negative). The signed ratio `post_over_main` divides the post-cursor by the main cursor of the sampled single-bit response, 1 UI apart. The table reports its magnitude `r`. The two-tap estimate is `D_pulse = 20 log10((1-post_over_main)/(1+post_over_main))` for r < 1. Grade: 4 usable settings per corner, code 0 within ±0.5 dB of zero, code 3 >= 6 dB, and D strictly increases with the code.

Graded corners: all 27 of the grid.

| code (slices) | min D (corner) | max D (corner) | steady swing, min..max (mVppd) | A_tr, min..max (mV) | r, min..max |
|---|---|---|---|---|---|
| 0 | 0.02 (hbt_wcs/1.080V/-40C) | 0.18 (hbt_wcs/1.320V/125C) | 193.2..630.8 | 96.8..321.0 | 0.005..0.013 |
| 1 | 2.11 (hbt_wcs/1.080V/-40C) | 2.22 (hbt_wcs/1.320V/125C) | 170.1..556.3 | 108.4..358.0 | 0.125..0.130 |
| 2 | 4.26 (hbt_bcs/1.320V/125C) | 4.33 (hbt_wcs/1.320V/27C) | 146.9..481.8 | 120.0..393.2 | 0.242..0.248 |
| 3 | 6.38 (hbt_bcs/1.320V/125C) | 6.60 (hbt_bcs/1.080V/-40C) | 123.8..407.2 | 131.5..424.3 | 0.353..0.368 |

Defined step sizes (D[k+1] - D[k]) across available pairs: min 2.04 dB, max 2.30 dB (4 settings = 3 steps).

R5 verdict: **27 of 27 graded corners** meet the grade.

| corner | D c0 | D c1 | D c2 | D c3 | swing c0 / c3 (mVppd) | grade |
|---|---|---|---|---|---|---|
| hbt_typ/1.080V/-40C | 0.04 | 2.13 | 4.29 | 6.58 | 211.8 / 135.4 | ok |
| hbt_typ/1.080V/27C | 0.06 | 2.14 | 4.29 | 6.58 | 261.5 / 167.6 | ok |
| hbt_typ/1.080V/125C | 0.10 | 2.18 | 4.32 | 6.59 | 320.3 / 206.6 | ok |
| hbt_typ/1.200V/-40C | 0.05 | 2.15 | 4.30 | 6.59 | 357.5 / 228.4 | ok |
| hbt_typ/1.200V/27C | 0.09 | 2.17 | 4.31 | 6.59 | 401.8 / 257.6 | ok |
| hbt_typ/1.200V/125C | 0.14 | 2.21 | 4.33 | 6.59 | 445.6 / 287.5 | ok |
| hbt_typ/1.320V/-40C | 0.07 | 2.16 | 4.31 | 6.59 | 506.5 / 323.9 | ok |
| hbt_typ/1.320V/27C | 0.13 | 2.20 | 4.33 | 6.59 | 544.3 / 349.4 | ok |
| hbt_typ/1.320V/125C | 0.18 | 2.22 | 4.30 | 6.45 | 571.5 / 369.1 | ok |
| hbt_bcs/1.080V/-40C | 0.04 | 2.14 | 4.30 | 6.60 | 230.4 / 147.0 | ok |
| hbt_bcs/1.080V/27C | 0.06 | 2.15 | 4.30 | 6.59 | 285.7 / 183.0 | ok |
| hbt_bcs/1.080V/125C | 0.10 | 2.18 | 4.32 | 6.60 | 353.2 / 227.9 | ok |
| hbt_bcs/1.200V/-40C | 0.05 | 2.15 | 4.30 | 6.60 | 387.0 / 247.1 | ok |
| hbt_bcs/1.200V/27C | 0.09 | 2.16 | 4.30 | 6.58 | 438.0 / 280.6 | ok |
| hbt_bcs/1.200V/125C | 0.13 | 2.20 | 4.32 | 6.58 | 491.3 / 317.0 | ok |
| hbt_bcs/1.320V/-40C | 0.06 | 2.15 | 4.30 | 6.59 | 547.8 / 350.2 | ok |
| hbt_bcs/1.320V/27C | 0.11 | 2.18 | 4.31 | 6.57 | 593.4 / 380.7 | ok |
| hbt_bcs/1.320V/125C | 0.15 | 2.19 | 4.26 | 6.38 | 630.8 / 407.2 | ok |
| hbt_wcs/1.080V/-40C | 0.02 | 2.11 | 4.26 | 6.55 | 193.2 / 123.8 | ok |
| hbt_wcs/1.080V/27C | 0.04 | 2.13 | 4.27 | 6.55 | 236.8 / 152.0 | ok |
| hbt_wcs/1.080V/125C | 0.07 | 2.15 | 4.28 | 6.55 | 286.7 / 184.9 | ok |
| hbt_wcs/1.200V/-40C | 0.05 | 2.14 | 4.29 | 6.58 | 329.4 / 210.8 | ok |
| hbt_wcs/1.200V/27C | 0.09 | 2.17 | 4.31 | 6.58 | 366.5 / 235.1 | ok |
| hbt_wcs/1.200V/125C | 0.14 | 2.20 | 4.32 | 6.57 | 400.4 / 258.3 | ok |
| hbt_wcs/1.320V/-40C | 0.07 | 2.16 | 4.31 | 6.59 | 468.2 / 299.6 | ok |
| hbt_wcs/1.320V/27C | 0.14 | 2.20 | 4.33 | 6.59 | 497.4 / 319.4 | ok |
| hbt_wcs/1.320V/125C | 0.18 | 2.22 | 4.31 | 6.51 | 513.6 / 331.7 | ok |

R5 misses among fully graded corners: none.

From code 0 to code 3, steady-state swing falls at 27 of 27 corners with both swing measurements. The transition-bit amplitude changes by +32.2 to +36.4 % across 27 corners. Code 0: smallest swing 193.2 mVppd (hbt_wcs/1.080V/-40C); 7 of 27 corners with swing data are below the proposed R4 fallback of 300 mVppd. Code 3: smallest swing 123.8 mVppd (hbt_wcs/1.080V/-40C); 18 of 27 corners with swing data are below the proposed R4 fallback of 300 mVppd.

## Combined TX FFE -> CH-A -> CTLE single-bit response

**Simulated (behavioural composition over transistor-level records), never measured.** 32 setting pairs per corner (4 FFE x 8 CTLE), each either composed or listed with the reason it is not. A pair is composed only with a complete TX waveform, defined FFE de-emphasis and pulse ratios, all CTLE complex samples for that code, and a positive composed main cursor.

- TX: the sampled single-bit response of this record's `f4_ffe_pulse_*` reports (32 samples per UI, -1..+5 UI), baseline-subtracted and taken as linear (superposition); the driver's pattern dependence enters only through the isolated pulse.
- Channel: CH-A of `spec/channel/channel_model.py` (R14, DR-004): IL = 1.2 sqrt(f) + 1.5 f dB, **pure 1.0 ns delay, no dispersion, no reflections** -- an analytic model, fitted to no transistor-level record by design.
- CTLE: the **simulated small-signal complex response** of this record's `f4_ctle_ac_dense` report at 23 frequencies from 10 MHz to 15 GHz (real and imaginary parts of `dif`). All 23 frequencies lie on the 10 MHz linear AC sweep grid. The composition linearly interpolates between the 23 samples, uses a real DC point and holds the response flat above 15 GHz (the composition grid runs to 160 GHz). No phase or delay assumption beyond that interpolation; the pulse is re-centred on its peak and the cursors are read on a 1/32 UI grid.

Rule for the setting pair: **least residual ISI per corner**, ISI = sum of |cursor| over +-12 UI excluding the main cursor, divided by the main cursor (worst-case figure). Ties: fewest slices, then lowest CTLE code. `isi` columns: `none` = FFE 0 + CTLE 0; `ctle` = best CTLE code with FFE off; `ffe` = best FFE code with CTLE 0. pre / post = largest |cursor| before / after the main one. No spec row sets an ISI limit; nothing here is graded.

Graded corners: all 27 of the grid.

| corner | pair FFE/CTLE | pairs composed (of 32) | main cursor (mV) | pre | post | ISI chosen | ISI none | ISI ctle only | ISI ffe only |
|---|---|---|---|---|---|---|---|---|---|
| hbt_typ/1.080V/-40C | 1 / 1 | 32 | 12.1 | 0.168 | 0.033 | 0.383 | 0.789 | 0.398 | 0.430 |
| hbt_typ/1.080V/27C | 0 / 2 | 32 | 26.0 | 0.162 | 0.026 | 0.365 | 0.753 | 0.365 | 0.406 |
| hbt_typ/1.080V/125C | 0 / 2 | 32 | 36.4 | 0.167 | 0.024 | 0.369 | 0.741 | 0.369 | 0.400 |
| hbt_typ/1.200V/-40C | 0 / 2 | 32 | 42.1 | 0.166 | 0.026 | 0.367 | 0.731 | 0.367 | 0.387 |
| hbt_typ/1.200V/27C | 0 / 2 | 32 | 49.0 | 0.163 | 0.019 | 0.358 | 0.733 | 0.358 | 0.392 |
| hbt_typ/1.200V/125C | 0 / 2 | 32 | 55.5 | 0.166 | 0.019 | 0.365 | 0.734 | 0.365 | 0.397 |
| hbt_typ/1.320V/-40C | 0 / 2 | 32 | 66.2 | 0.166 | 0.023 | 0.366 | 0.724 | 0.366 | 0.381 |
| hbt_typ/1.320V/27C | 0 / 2 | 32 | 71.2 | 0.163 | 0.018 | 0.357 | 0.728 | 0.357 | 0.397 |
| hbt_typ/1.320V/125C | 0 / 2 | 32 | 74.3 | 0.173 | 0.023 | 0.379 | 0.733 | 0.379 | 0.401 |
| hbt_bcs/1.080V/-40C | 0 / 2 | 32 | 16.9 | 0.161 | 0.036 | 0.369 | 0.769 | 0.369 | 0.415 |
| hbt_bcs/1.080V/27C | 0 / 2 | 32 | 29.1 | 0.168 | 0.023 | 0.363 | 0.739 | 0.363 | 0.394 |
| hbt_bcs/1.080V/125C | 0 / 2 | 32 | 40.6 | 0.164 | 0.010 | 0.347 | 0.732 | 0.347 | 0.391 |
| hbt_bcs/1.200V/-40C | 0 / 2 | 32 | 46.2 | 0.161 | 0.010 | 0.341 | 0.721 | 0.341 | 0.388 |
| hbt_bcs/1.200V/27C | 0 / 2 | 32 | 53.9 | 0.168 | 0.016 | 0.357 | 0.724 | 0.357 | 0.384 |
| hbt_bcs/1.200V/125C | 0 / 2 | 32 | 61.6 | 0.163 | 0.011 | 0.343 | 0.728 | 0.343 | 0.397 |
| hbt_bcs/1.320V/-40C | 0 / 2 | 32 | 72.2 | 0.162 | 0.011 | 0.339 | 0.716 | 0.339 | 0.390 |
| hbt_bcs/1.320V/27C | 0 / 2 | 32 | 78.2 | 0.168 | 0.013 | 0.356 | 0.722 | 0.356 | 0.384 |
| hbt_bcs/1.320V/125C | 0 / 2 | 32 | 82.3 | 0.170 | 0.011 | 0.354 | 0.729 | 0.354 | 0.398 |
| hbt_wcs/1.080V/-40C | 1 / 1 | 32 | 10.0 | 0.164 | 0.044 | 0.382 | 0.801 | 0.403 | 0.404 |
| hbt_wcs/1.080V/27C | 0 / 2 | 32 | 22.7 | 0.166 | 0.040 | 0.386 | 0.768 | 0.386 | 0.419 |
| hbt_wcs/1.080V/125C | 0 / 2 | 32 | 31.9 | 0.170 | 0.036 | 0.388 | 0.751 | 0.388 | 0.409 |
| hbt_wcs/1.200V/-40C | 0 / 2 | 32 | 38.1 | 0.170 | 0.040 | 0.389 | 0.742 | 0.389 | 0.397 |
| hbt_wcs/1.200V/27C | 0 / 2 | 32 | 44.0 | 0.167 | 0.032 | 0.379 | 0.742 | 0.379 | 0.400 |
| hbt_wcs/1.200V/125C | 0 / 2 | 32 | 49.3 | 0.169 | 0.031 | 0.384 | 0.741 | 0.384 | 0.403 |
| hbt_wcs/1.320V/-40C | 0 / 2 | 32 | 60.5 | 0.171 | 0.037 | 0.389 | 0.731 | 0.389 | 0.394 |
| hbt_wcs/1.320V/27C | 0 / 2 | 32 | 64.5 | 0.167 | 0.030 | 0.379 | 0.736 | 0.379 | 0.396 |
| hbt_wcs/1.320V/125C | 0 / 2 | 32 | 66.3 | 0.167 | 0.030 | 0.376 | 0.735 | 0.376 | 0.402 |

Setting pairs accounted for: all 32 (4 FFE x 8 CTLE) are composed at 27 of 27 corners.

Cursors of the chosen pair (normalised to the main cursor), -3..+6 UI:

| corner | -3 | -2 | -1 | 0 | +1 | +2 | +3 | +4 | +5 | +6 |
|---|---|---|---|---|---|---|---|---|---|---|
| hbt_typ/1.080V/-40C | 0.023 | 0.047 | 0.168 | 1.000 | -0.033 | 0.010 | 0.015 | 0.010 | 0.007 | 0.005 |
| hbt_typ/1.080V/27C | 0.022 | 0.046 | 0.162 | 1.000 | -0.026 | -0.021 | 0.007 | 0.008 | 0.006 | 0.005 |
| hbt_typ/1.080V/125C | 0.022 | 0.047 | 0.167 | 1.000 | -0.024 | -0.020 | 0.007 | 0.008 | 0.006 | 0.005 |
| hbt_typ/1.200V/-40C | 0.022 | 0.047 | 0.166 | 1.000 | -0.026 | -0.019 | 0.007 | 0.008 | 0.006 | 0.005 |
| hbt_typ/1.200V/27C | 0.022 | 0.046 | 0.163 | 1.000 | -0.019 | -0.019 | 0.007 | 0.008 | 0.006 | 0.005 |
| hbt_typ/1.200V/125C | 0.022 | 0.047 | 0.166 | 1.000 | -0.019 | -0.019 | 0.007 | 0.008 | 0.006 | 0.005 |
| hbt_typ/1.320V/-40C | 0.022 | 0.047 | 0.166 | 1.000 | -0.023 | -0.018 | 0.007 | 0.008 | 0.006 | 0.005 |
| hbt_typ/1.320V/27C | 0.022 | 0.046 | 0.163 | 1.000 | -0.017 | -0.018 | 0.008 | 0.009 | 0.006 | 0.005 |
| hbt_typ/1.320V/125C | 0.023 | 0.048 | 0.173 | 1.000 | -0.023 | -0.017 | 0.008 | 0.009 | 0.007 | 0.005 |
| hbt_bcs/1.080V/-40C | 0.022 | 0.046 | 0.161 | 1.000 | -0.036 | -0.014 | 0.009 | 0.008 | 0.006 | 0.005 |
| hbt_bcs/1.080V/27C | 0.022 | 0.047 | 0.168 | 1.000 | -0.023 | -0.009 | 0.010 | 0.009 | 0.007 | 0.005 |
| hbt_bcs/1.080V/125C | 0.022 | 0.047 | 0.164 | 1.000 | -0.009 | -0.009 | 0.010 | 0.009 | 0.007 | 0.005 |
| hbt_bcs/1.200V/-40C | 0.022 | 0.046 | 0.161 | 1.000 | -0.008 | -0.008 | 0.010 | 0.009 | 0.007 | 0.005 |
| hbt_bcs/1.200V/27C | 0.022 | 0.047 | 0.168 | 1.000 | -0.016 | -0.006 | 0.011 | 0.009 | 0.007 | 0.005 |
| hbt_bcs/1.200V/125C | 0.022 | 0.047 | 0.163 | 1.000 | -0.004 | -0.008 | 0.011 | 0.010 | 0.007 | 0.005 |
| hbt_bcs/1.320V/-40C | 0.022 | 0.046 | 0.162 | 1.000 | -0.006 | -0.007 | 0.011 | 0.009 | 0.007 | 0.005 |
| hbt_bcs/1.320V/27C | 0.022 | 0.047 | 0.168 | 1.000 | -0.013 | -0.005 | 0.011 | 0.010 | 0.007 | 0.005 |
| hbt_bcs/1.320V/125C | 0.023 | 0.048 | 0.170 | 1.000 | -0.007 | -0.006 | 0.011 | 0.010 | 0.007 | 0.006 |
| hbt_wcs/1.080V/-40C | 0.022 | 0.046 | 0.164 | 1.000 | -0.044 | 0.006 | 0.014 | 0.010 | 0.007 | 0.005 |
| hbt_wcs/1.080V/27C | 0.022 | 0.046 | 0.166 | 1.000 | -0.040 | -0.032 | 0.003 | 0.007 | 0.005 | 0.004 |
| hbt_wcs/1.080V/125C | 0.022 | 0.047 | 0.170 | 1.000 | -0.036 | -0.031 | 0.003 | 0.007 | 0.006 | 0.005 |
| hbt_wcs/1.200V/-40C | 0.022 | 0.047 | 0.170 | 1.000 | -0.040 | -0.029 | 0.003 | 0.007 | 0.006 | 0.004 |
| hbt_wcs/1.200V/27C | 0.022 | 0.047 | 0.167 | 1.000 | -0.032 | -0.029 | 0.004 | 0.007 | 0.006 | 0.005 |
| hbt_wcs/1.200V/125C | 0.022 | 0.047 | 0.169 | 1.000 | -0.031 | -0.030 | 0.004 | 0.007 | 0.006 | 0.005 |
| hbt_wcs/1.320V/-40C | 0.022 | 0.047 | 0.171 | 1.000 | -0.037 | -0.028 | 0.004 | 0.007 | 0.006 | 0.005 |
| hbt_wcs/1.320V/27C | 0.022 | 0.047 | 0.167 | 1.000 | -0.030 | -0.028 | 0.004 | 0.007 | 0.006 | 0.005 |
| hbt_wcs/1.320V/125C | 0.022 | 0.047 | 0.167 | 1.000 | -0.023 | -0.030 | 0.004 | 0.007 | 0.006 | 0.005 |

ISI grid of one corner (rows FFE code, columns CTLE code): hbt_bcs/1.200V/27C.

| FFE \ CTLE | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| 0 | 0.724 | 0.502 | 0.357 | 0.440 | 0.506 | 0.583 | 0.627 | 0.682 |
| 1 | 0.559 | 0.386 | 0.441 | 0.522 | 0.602 | 0.647 | 0.702 | 0.750 |
| 2 | 0.384 | 0.479 | 0.553 | 0.629 | 0.706 | 0.749 | 0.800 | 0.842 |
| 3 | 0.499 | 0.574 | 0.670 | 0.741 | 0.796 | 0.859 | 0.916 | 0.963 |

Per-corner numbers, the full cursor sets and the ISI grid of every corner are in `grade.json`, with `pairs` and `excluded_pairs` (FFE code, CTLE code, reason) accounting for all 32 setting pairs.

## Revised CTLE against the earlier circuit (issue #475)

Today's figures come from the composed record `20261226-122000-43fbdc0-f4-ffe-ctle-composed` (`grade.json` sha256 `85d05ade7da33e3e65dc567795140314cb4a4b8cab1b909e668ad867900eb94f`) and the CTLE report it names, `20261226-105239-43fbdc0-f4-ffe-ctle/members/f4_ctle_ac_dense/report.json` (sha256 `553663c6d354020112fdbec9b78776c83844f5ce3f5fd196b86e0c07a3d5dc39`): the CTLE it graded is `design/rx/netlists/ctle.spice` before issue #475 (Rt1 220 ohm, Rca 2 kohm, 10 um AC-coupling MIM, RU 440 ohm). This record's CTLE moves the boost zero to about 4 GHz (Rca 40 ohm, 26 um MIM, RU 510 ohm) and gives the flat pair more of the tail current (Rt1 130 ohm). Gains are the simulated differential gain of the dense AC bench at 0.1 GHz and 5 GHz for codes 0 and 7; the main cursor and ISI are those of the least-ISI pair. Simulated, never measured.

Rule of issue #475: at every corner the least-ISI pair uses a nonzero CTLE code and its ISI is below the best CTLE-code-0 pair. Not a spec row; nothing here is graded.

**CTLE lowers the residual ISI at 27 of 27 compared corners.**

| corner | LF gain c0 today / revised (dB) | LF gain c7 | 5 GHz gain c0 | 5 GHz gain c7 | main cursor today / revised (mV) | ISI today / revised | pair FFE/CTLE today / revised | CTLE lowers ISI |
|---|---|---|---|---|---|---|---|---|
| hbt_typ/1.080V/-40C | -17.87 / -14.84 | -12.82 / -14.75 | -17.27 / -15.87 | -3.11 / -2.64 | 7.3 / 12.1 | 0.409 / 0.383 | 2 / 0 / 1 / 1 | yes |
| hbt_typ/1.080V/27C | -15.15 / -11.42 | -10.32 / -11.34 | -15.13 / -12.29 | -0.42 / +0.09 | 12.1 / 26.0 | 0.399 / 0.365 | 2 / 0 / 0 / 2 | yes |
| hbt_typ/1.080V/125C | -14.11 / -10.18 | -9.61 / -10.11 | -14.08 / -10.96 | +0.29 / +1.03 | 16.9 / 36.4 | 0.394 / 0.369 | 2 / 0 / 0 / 2 | yes |
| hbt_typ/1.200V/-40C | -13.87 / -9.90 | -8.91 / -9.82 | -14.06 / -10.60 | +1.12 / +1.40 | 19.1 / 42.1 | 0.386 / 0.367 | 2 / 0 / 0 / 2 | yes |
| hbt_typ/1.200V/27C | -13.58 / -9.56 | -8.83 / -9.49 | -13.79 / -10.28 | +1.24 / +1.65 | 22.2 / 49.0 | 0.406 / 0.358 | 2 / 0 / 0 / 2 | yes |
| hbt_typ/1.200V/125C | -13.38 / -9.34 | -8.97 / -9.27 | -13.49 / -10.06 | +1.02 / +1.72 | 25.5 / 55.5 | 0.380 / 0.365 | 2 / 0 / 0 / 2 | yes |
| hbt_typ/1.320V/-40C | -13.04 / -8.96 | -8.12 / -8.89 | -13.32 / -9.57 | +1.99 / +2.22 | 29.7 / 66.2 | 0.407 / 0.366 | 2 / 0 / 0 / 2 | yes |
| hbt_typ/1.320V/27C | -13.02 / -8.93 | -8.32 / -8.86 | -13.30 / -9.58 | +1.81 / +2.19 | 32.0 / 71.2 | 0.398 / 0.357 | 2 / 0 / 0 / 2 | yes |
| hbt_typ/1.320V/125C | -13.01 / -8.93 | -8.68 / -8.87 | -13.20 / -9.63 | +1.25 / +1.95 | 34.0 / 74.3 | 0.393 / 0.379 | 2 / 0 / 0 / 2 | yes |
| hbt_bcs/1.080V/-40C | -17.29 / -14.07 | -12.75 / -14.00 | -17.01 / -15.09 | -2.42 / -2.33 | 8.4 / 16.9 | 0.392 / 0.369 | 2 / 0 / 0 / 2 | yes |
| hbt_bcs/1.080V/27C | -14.84 / -10.99 | -10.42 / -10.93 | -14.92 / -11.78 | -0.00 / +0.13 | 13.7 / 29.1 | 0.402 / 0.363 | 2 / 0 / 0 / 2 | yes |
| hbt_bcs/1.080V/125C | -13.89 / -9.87 | -9.67 / -9.81 | -13.92 / -10.58 | +0.63 / +0.99 | 19.1 / 40.6 | 0.402 / 0.347 | 2 / 0 / 0 / 2 | yes |
| hbt_bcs/1.200V/-40C | -13.64 / -9.57 | -9.16 / -9.51 | -13.86 / -10.19 | +1.40 / +1.34 | 21.2 / 46.2 | 0.393 / 0.341 | 2 / 0 / 0 / 2 | yes |
| hbt_bcs/1.200V/27C | -13.39 / -9.27 | -9.02 / -9.22 | -13.62 / -9.90 | +1.50 / +1.57 | 24.7 / 53.9 | 0.385 / 0.357 | 2 / 0 / 0 / 2 | yes |
| hbt_bcs/1.200V/125C | -13.20 / -9.08 | -9.05 / -9.02 | -13.34 / -9.73 | +1.27 / +1.63 | 28.7 / 61.6 | 0.391 / 0.343 | 2 / 0 / 0 / 2 | yes |
| hbt_bcs/1.320V/-40C | -12.85 / -8.68 | -8.40 / -8.62 | -13.14 / -9.22 | +2.21 / +2.12 | 32.8 / 72.2 | 0.386 / 0.339 | 2 / 0 / 0 / 2 | yes |
| hbt_bcs/1.320V/27C | -12.85 / -8.67 | -8.52 / -8.61 | -13.13 / -9.25 | +2.03 / +2.09 | 35.5 / 78.2 | 0.409 / 0.356 | 2 / 0 / 0 / 2 | yes |
| hbt_bcs/1.320V/125C | -12.87 / -8.70 | -8.77 / -8.65 | -13.09 / -9.36 | +1.31 / +1.82 | 38.1 / 82.3 | 0.399 / 0.354 | 2 / 0 / 0 / 2 | yes |
| hbt_wcs/1.080V/-40C | -18.67 / -15.86 | -13.18 / -15.75 | -17.52 / -16.68 | -4.06 / -3.24 | 6.3 / 10.0 | 0.439 / 0.382 | 2 / 0 / 1 / 1 | yes |
| hbt_wcs/1.080V/27C | -15.53 / -11.93 | -10.41 / -11.84 | -15.34 / -12.86 | -0.95 / -0.09 | 10.6 / 22.7 | 0.399 / 0.386 | 2 / 0 / 0 / 2 | yes |
| hbt_wcs/1.080V/125C | -14.37 / -10.53 | -9.77 / -10.45 | -14.23 / -11.35 | -0.13 / +0.97 | 14.8 / 31.9 | 0.388 / 0.388 | 2 / 0 / 0 / 2 | yes |
| hbt_wcs/1.200V/-40C | -14.12 / -10.25 | -8.77 / -10.16 | -14.26 / -11.03 | +0.80 / +1.37 | 17.1 / 38.1 | 0.410 / 0.389 | 2 / 0 / 0 / 2 | yes |
| hbt_wcs/1.200V/27C | -13.80 / -9.87 | -8.80 / -9.79 | -13.96 / -10.66 | +0.93 / +1.64 | 19.7 / 44.0 | 0.397 / 0.379 | 2 / 0 / 0 / 2 | yes |
| hbt_wcs/1.200V/125C | -13.58 / -9.62 | -9.11 / -9.54 | -13.63 / -10.39 | +0.71 / +1.72 | 22.4 / 49.3 | 0.402 / 0.384 | 2 / 0 / 0 / 2 | yes |
| hbt_wcs/1.320V/-40C | -13.23 / -9.24 | -7.93 / -9.16 | -13.49 / -9.93 | +1.76 / +2.25 | 26.9 / 60.5 | 0.398 / 0.389 | 2 / 0 / 0 / 2 | yes |
| hbt_wcs/1.320V/27C | -13.20 / -9.20 | -8.27 / -9.12 | -13.45 / -9.92 | +1.57 / +2.22 | 28.6 / 64.5 | 0.387 / 0.379 | 2 / 0 / 0 / 2 | yes |
| hbt_wcs/1.320V/125C | -13.19 / -9.18 | -8.82 / -9.10 | -13.32 / -9.91 | +1.09 / +2.00 | 30.0 / 66.3 | 0.386 / 0.376 | 2 / 0 / 0 / 2 | yes |

Per-corner figures are in `grade.json` under `comparison`.

## Limits missed

- R10: 0 of 27 graded corners miss the grade (listed above). The row is not relaxed; any re-sizing is proposed in its own issue.
- R5: 0 of 27 graded corners miss the grade (listed above). The row is not relaxed; any re-sizing is proposed in its own issue.
- CTLE lowers the residual ISI (issue #475): met at 27 of 27 compared corners.
- Neither run is PVT-full (see the corner set above).

## Not simulated

- The `ffe_en` CMOS cell loaded by the `vbp` tail bases (`tx_mos_ffe_en` covers its unloaded bias only).
- Bondwire, package, pad-to-pad coupling and a channel with reflections or dispersion; a fitted sampler, offset or noise (no Monte Carlo record exists, DR-002).
- Resistor corners on the CTLE, MOS corners anywhere in these decks, mismatch.
- Post-layout parasitics: every deck is a schematic bench.

## Erratum (2026-12-27, PR #486)

This record describes CTLE SHA-256 `228843ad51aeb305b9ea23b73c5f1d0a6b0b8b21938d6f1dc560a61c69c39fda`. The [revised sizing and replay](../../../rx/records/20261227-021607-0f02c15-ctle/record.md) cover CTLE `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`, including the R9 impedance and return-loss grids, R10 and the combined CH-A response. The results above apply to the earlier circuit.
