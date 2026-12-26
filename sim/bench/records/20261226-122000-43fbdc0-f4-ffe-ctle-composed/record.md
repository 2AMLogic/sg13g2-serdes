# F4 record 20261226-122000-43fbdc0-f4-ffe-ctle-composed: CTLE and FFE settings across PVT and their combined CH-A pulse response (issue #460)

**Simulated, never measured; not a signoff.** R5 and R10 are PROPOSED rows of `spec/target-spec.md` (issue #2, not ratified) and are graded here against the first-look rules stated in each section. The operator ruling of 2026-12-25 on PR #47 holds ratification until EE findings F1 to F4 are simulated; this record is F4.

**Composed from two fleet records.** The TX members come from `20261226-111622-43fbdc0-f4-ffe-ctle` and the CTLE member from `20261226-105239-43fbdc0-f4-ffe-ctle`; no member was re-run and no report was altered. Each source record passes the renderer's checks on its own; the reports stay where their batch envelopes put them, and every CTLE input path below is prefixed with `20261226-105239-43fbdc0-f4-ffe-ctle`. Only the combined response needed both in one place.

## Corner set against the spec

The F4 requests target the **27-point HBT-family grid**: `hbt_typ/bcs/wcs` x 1.08/1.2/1.32 V x -40/27/125 C, with CAP and DIO sections ganged to the same typ/bcs/wcs index. It is **not PVT-full** (the spec's 135 points). Left out, and why:

- the five MOS sections (`mos_tt/ff/ss/fs/sf`): no MOS device is in either deck. The TX deck drives `vbp0..2` from ideal sources at `en*vbn`, so the `ffe_en` CMOS cell (its own bench: `tx_mos_ffe_en`) is not exercised here.
- resistor corners on the RX side: every resistor in `design/rx/netlists/ctle.spice` is an ideal `res`, so `res_typ/bcs/wcs` cannot act on the CTLE result. The TX deck's `rsil` stand-in carries the ganged `rsh` corner (`res_bcs/typ/wcs`, as `sim/tx/tx_sizing_*`).
- Monte Carlo (mismatch): none.

What that leaves open: the loaded FFE figures hold for an ideal enable drive, so what the `ffe_en` cell's own drive of the `vbp` bases costs the de-emphasis is not in them; the CTLE peaking is what ideal resistors give, so the spread of real resistors is not in these numbers; and no figure here is a distribution over mismatch. The per-corner extrema bound the HBT family, supply and temperature only, and nothing on an omitted axis is graded.

## Pins

- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0, tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc` (sim/pdk.json)
- klt: `0.10.13.dev142+g6772c82548e1` (`6772c82548e191e09cc6cb1dc7f7cee1e33225f5`), from the report provenance
- `f4_ffe_pulse_typ`: staged deck sha256 `a17fe46d6cb1bfb148ee581721f4ae2fc8f9516049fe642dc40d40e67a97131e`
- `f4_ffe_pulse_bcs`: staged deck sha256 `0b957afc68d7471e56f6fca78b5977ddf53de71973db23172afedfcb9c0a4a76`
- `f4_ffe_pulse_wcs`: staged deck sha256 `2b6c8fe8974b5d274157e6f29db1bbcaa8235fc3048107da613876fcedbb115d`
- `f4_ctle_ac_dense`: staged deck sha256 `f2bcf6b514ba07e06d7a8688f50fe8ee7f3c68f48d2e97b48e2b10e74c3d8e67`
- Input `20261226-105239-43fbdc0-f4-ffe-ctle/batch-set.json`: sha256 `983d247a0ac9cdb83c90724d8c124a9885d23ac17b9dd15bc179f2f68f9c7e21`
- Input `20261226-105239-43fbdc0-f4-ffe-ctle/inputs/sim/bench/f4_ctle_ac_dense.request.json`: sha256 `b9e069d9291c43f7d88ccb8aeae835975a16e6bb1c694094ccfac8151456ed24`
- Input `20261226-105239-43fbdc0-f4-ffe-ctle/members/f4_ctle_ac_dense/report.json`: sha256 `553663c6d354020112fdbec9b78776c83844f5ce3f5fd196b86e0c07a3d5dc39`
- Input `20261226-111622-43fbdc0-f4-ffe-ctle/batch-set.json`: sha256 `05470e378edde76f6c430530f1fe32c386e7d12d0fc719ef0182f6ba886b9688`
- Input `20261226-111622-43fbdc0-f4-ffe-ctle/inputs/sim/bench/f4_ffe_pulse_bcs.request.json`: sha256 `7aff74e847b559cef62a8c85e2461137473adb0ea2f9ee703a93056c44799b07`
- Input `20261226-111622-43fbdc0-f4-ffe-ctle/inputs/sim/bench/f4_ffe_pulse_typ.request.json`: sha256 `0913a1c4b090476d9161bf0c160f97c385279a2379ca6f86ff3245877fc5273c`
- Input `20261226-111622-43fbdc0-f4-ffe-ctle/inputs/sim/bench/f4_ffe_pulse_wcs.request.json`: sha256 `02a038a19c865daf02655f7be748cb0135f70f1edc84ee46e74fbb89a7b15958`
- Input `20261226-111622-43fbdc0-f4-ffe-ctle/members/f4_ffe_pulse_bcs/report.json`: sha256 `ed3e8b4ec107db08e0b094a752a2901a9ed9c61561ab622dff421ea02c2f8af7`
- Input `20261226-111622-43fbdc0-f4-ffe-ctle/members/f4_ffe_pulse_typ/report.json`: sha256 `f6a7c461862975d011a163f83f74c65200b8e51ce25b5d1872c6b5ee7ab01e48`
- Input `20261226-111622-43fbdc0-f4-ffe-ctle/members/f4_ffe_pulse_wcs/report.json`: sha256 `d6c50dfb5543e34bf52be0ca6bc1f7dcd3988ba43c0dd4969dff00bb440671d8`

## Runs

- Runner: `sim/bench/run_f4.sh`. The set envelope is `batch-set.json` (four members, up to four in flight, 600 s capacity wait per pass). Capacity re-submits per request in this run: `f4_ffe_pulse_typ` 2, `f4_ffe_pulse_bcs` 2, `f4_ffe_pulse_wcs` 0, `f4_ctle_ac_dense` 0.
- f4_ffe_pulse_typ: status **pass** (9/9 corners pass, 0 fail, 0 error), backend job `klt-sim-d973abf5af85`
- f4_ffe_pulse_bcs: status **pass** (9/9 corners pass, 0 fail, 0 error), backend job `klt-sim-6453acdecd2a`
- f4_ffe_pulse_wcs: status **pass** (9/9 corners pass, 0 fail, 0 error), backend job `klt-sim-72b3864c2f37`
- f4_ctle_ac_dense: status **pass** (27/27 corners pass, 0 fail, 0 error), backend job `klt-sim-23e1b1d739a5`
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
| hbt_typ/1.080V/-40C | 2 / 0 | 32 | 7.3 | 0.172 | 0.045 | 0.409 | 0.656 | 0.656 | 0.409 |
| hbt_typ/1.080V/27C | 2 / 0 | 32 | 12.1 | 0.185 | 0.025 | 0.399 | 0.686 | 0.686 | 0.399 |
| hbt_typ/1.080V/125C | 2 / 0 | 32 | 16.9 | 0.189 | 0.027 | 0.394 | 0.671 | 0.671 | 0.394 |
| hbt_typ/1.200V/-40C | 2 / 0 | 32 | 19.1 | 0.185 | 0.015 | 0.386 | 0.697 | 0.697 | 0.386 |
| hbt_typ/1.200V/27C | 2 / 0 | 32 | 22.2 | 0.192 | 0.022 | 0.406 | 0.698 | 0.698 | 0.406 |
| hbt_typ/1.200V/125C | 2 / 0 | 32 | 25.5 | 0.186 | 0.015 | 0.380 | 0.680 | 0.680 | 0.380 |
| hbt_typ/1.320V/-40C | 2 / 0 | 32 | 29.7 | 0.193 | 0.022 | 0.407 | 0.703 | 0.703 | 0.407 |
| hbt_typ/1.320V/27C | 2 / 0 | 32 | 32.0 | 0.190 | 0.015 | 0.398 | 0.702 | 0.702 | 0.398 |
| hbt_typ/1.320V/125C | 2 / 0 | 32 | 34.0 | 0.193 | 0.017 | 0.393 | 0.684 | 0.684 | 0.393 |
| hbt_bcs/1.080V/-40C | 2 / 0 | 32 | 8.4 | 0.175 | 0.030 | 0.392 | 0.673 | 0.673 | 0.392 |
| hbt_bcs/1.080V/27C | 2 / 0 | 32 | 13.7 | 0.188 | 0.025 | 0.402 | 0.690 | 0.690 | 0.402 |
| hbt_bcs/1.080V/125C | 2 / 0 | 32 | 19.1 | 0.194 | 0.030 | 0.402 | 0.674 | 0.674 | 0.402 |
| hbt_bcs/1.200V/-40C | 2 / 0 | 32 | 21.2 | 0.187 | 0.018 | 0.393 | 0.697 | 0.697 | 0.393 |
| hbt_bcs/1.200V/27C | 2 / 0 | 32 | 24.7 | 0.185 | 0.015 | 0.385 | 0.700 | 0.700 | 0.385 |
| hbt_bcs/1.200V/125C | 2 / 0 | 32 | 28.7 | 0.190 | 0.020 | 0.391 | 0.681 | 0.681 | 0.391 |
| hbt_bcs/1.320V/-40C | 2 / 0 | 32 | 32.8 | 0.185 | 0.015 | 0.386 | 0.703 | 0.703 | 0.386 |
| hbt_bcs/1.320V/27C | 2 / 0 | 32 | 35.5 | 0.194 | 0.020 | 0.409 | 0.704 | 0.704 | 0.409 |
| hbt_bcs/1.320V/125C | 2 / 0 | 32 | 38.1 | 0.197 | 0.019 | 0.399 | 0.687 | 0.687 | 0.399 |
| hbt_wcs/1.080V/-40C | 2 / 0 | 32 | 6.3 | 0.168 | 0.075 | 0.439 | 0.621 | 0.621 | 0.439 |
| hbt_wcs/1.080V/27C | 2 / 0 | 32 | 10.6 | 0.182 | 0.028 | 0.399 | 0.678 | 0.678 | 0.399 |
| hbt_wcs/1.080V/125C | 2 / 0 | 32 | 14.8 | 0.185 | 0.025 | 0.388 | 0.667 | 0.667 | 0.388 |
| hbt_wcs/1.200V/-40C | 2 / 0 | 32 | 17.1 | 0.193 | 0.027 | 0.410 | 0.696 | 0.696 | 0.410 |
| hbt_wcs/1.200V/27C | 2 / 0 | 32 | 19.7 | 0.189 | 0.019 | 0.397 | 0.695 | 0.695 | 0.397 |
| hbt_wcs/1.200V/125C | 2 / 0 | 32 | 22.4 | 0.193 | 0.026 | 0.402 | 0.677 | 0.677 | 0.402 |
| hbt_wcs/1.320V/-40C | 2 / 0 | 32 | 26.9 | 0.190 | 0.017 | 0.398 | 0.703 | 0.703 | 0.398 |
| hbt_wcs/1.320V/27C | 2 / 0 | 32 | 28.6 | 0.186 | 0.015 | 0.387 | 0.700 | 0.700 | 0.387 |
| hbt_wcs/1.320V/125C | 2 / 0 | 32 | 30.0 | 0.190 | 0.015 | 0.386 | 0.681 | 0.681 | 0.386 |

Setting pairs accounted for: all 32 (4 FFE x 8 CTLE) are composed at 27 of 27 corners.

Cursors of the chosen pair (normalised to the main cursor), -3..+6 UI:

| corner | -3 | -2 | -1 | 0 | +1 | +2 | +3 | +4 | +5 | +6 |
|---|---|---|---|---|---|---|---|---|---|---|
| hbt_typ/1.080V/-40C | 0.023 | 0.048 | 0.172 | 1.000 | -0.045 | 0.011 | 0.016 | 0.011 | 0.008 | 0.006 |
| hbt_typ/1.080V/27C | 0.024 | 0.050 | 0.185 | 1.000 | -0.025 | 0.007 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_typ/1.080V/125C | 0.024 | 0.050 | 0.189 | 1.000 | -0.027 | 0.004 | 0.013 | 0.009 | 0.006 | 0.005 |
| hbt_typ/1.200V/-40C | 0.024 | 0.050 | 0.185 | 1.000 | -0.015 | 0.006 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_typ/1.200V/27C | 0.024 | 0.051 | 0.192 | 1.000 | -0.022 | 0.007 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_typ/1.200V/125C | 0.024 | 0.050 | 0.186 | 1.000 | -0.015 | 0.004 | 0.013 | 0.009 | 0.007 | 0.005 |
| hbt_typ/1.320V/-40C | 0.024 | 0.051 | 0.193 | 1.000 | -0.022 | 0.007 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_typ/1.320V/27C | 0.024 | 0.051 | 0.190 | 1.000 | -0.015 | 0.007 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_typ/1.320V/125C | 0.024 | 0.051 | 0.193 | 1.000 | -0.017 | 0.005 | 0.013 | 0.010 | 0.007 | 0.005 |
| hbt_bcs/1.080V/-40C | 0.023 | 0.048 | 0.175 | 1.000 | -0.030 | 0.008 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_bcs/1.080V/27C | 0.024 | 0.050 | 0.188 | 1.000 | -0.025 | 0.007 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_bcs/1.080V/125C | 0.024 | 0.051 | 0.194 | 1.000 | -0.030 | 0.004 | 0.013 | 0.009 | 0.006 | 0.005 |
| hbt_bcs/1.200V/-40C | 0.024 | 0.050 | 0.187 | 1.000 | -0.018 | 0.006 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_bcs/1.200V/27C | 0.024 | 0.050 | 0.185 | 1.000 | -0.011 | 0.006 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_bcs/1.200V/125C | 0.024 | 0.051 | 0.190 | 1.000 | -0.020 | 0.004 | 0.013 | 0.009 | 0.007 | 0.005 |
| hbt_bcs/1.320V/-40C | 0.024 | 0.050 | 0.185 | 1.000 | -0.012 | 0.006 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_bcs/1.320V/27C | 0.024 | 0.051 | 0.194 | 1.000 | -0.020 | 0.008 | 0.016 | 0.011 | 0.008 | 0.006 |
| hbt_bcs/1.320V/125C | 0.024 | 0.052 | 0.197 | 1.000 | -0.019 | 0.005 | 0.013 | 0.009 | 0.007 | 0.005 |
| hbt_wcs/1.080V/-40C | 0.022 | 0.047 | 0.168 | 1.000 | -0.075 | 0.016 | 0.016 | 0.012 | 0.008 | 0.006 |
| hbt_wcs/1.080V/27C | 0.024 | 0.049 | 0.182 | 1.000 | -0.028 | 0.009 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_wcs/1.080V/125C | 0.024 | 0.050 | 0.185 | 1.000 | -0.025 | 0.005 | 0.013 | 0.009 | 0.007 | 0.005 |
| hbt_wcs/1.200V/-40C | 0.024 | 0.051 | 0.193 | 1.000 | -0.027 | 0.007 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_wcs/1.200V/27C | 0.024 | 0.051 | 0.189 | 1.000 | -0.019 | 0.007 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_wcs/1.200V/125C | 0.024 | 0.051 | 0.193 | 1.000 | -0.026 | 0.006 | 0.013 | 0.009 | 0.007 | 0.005 |
| hbt_wcs/1.320V/-40C | 0.024 | 0.051 | 0.190 | 1.000 | -0.017 | 0.006 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_wcs/1.320V/27C | 0.024 | 0.050 | 0.186 | 1.000 | -0.011 | 0.007 | 0.015 | 0.011 | 0.008 | 0.006 |
| hbt_wcs/1.320V/125C | 0.024 | 0.051 | 0.190 | 1.000 | -0.015 | 0.005 | 0.013 | 0.009 | 0.007 | 0.005 |

ISI grid of one corner (rows FFE code, columns CTLE code): hbt_bcs/1.200V/27C.

| FFE \ CTLE | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| 0 | 0.700 | 0.743 | 0.894 | 0.982 | 1.039 | 1.080 | 1.115 | 1.144 |
| 1 | 0.536 | 0.627 | 0.822 | 0.947 | 1.028 | 1.083 | 1.123 | 1.154 |
| 2 | 0.385 | 0.697 | 0.893 | 1.004 | 1.075 | 1.124 | 1.160 | 1.187 |
| 3 | 0.501 | 0.799 | 0.968 | 1.038 | 1.100 | 1.142 | 1.173 | 1.196 |

Per-corner numbers, the full cursor sets and the ISI grid of every corner are in `grade.json`, with `pairs` and `excluded_pairs` (FFE code, CTLE code, reason) accounting for all 32 setting pairs.

## Limits missed

- R10: 14 of 27 graded corners miss the grade (listed above). The row is not relaxed; any re-sizing is proposed in its own issue.
- R5: 0 of 27 graded corners miss the grade (listed above). The row is not relaxed; any re-sizing is proposed in its own issue.
- Neither run is PVT-full (see the corner set above).

## Not simulated

- The `ffe_en` CMOS cell loaded by the `vbp` tail bases (`tx_mos_ffe_en` covers its unloaded bias only).
- Bondwire, package, pad-to-pad coupling and a channel with reflections or dispersion; a fitted sampler, offset or noise (no Monte Carlo record exists, DR-002).
- Resistor corners on the CTLE, MOS corners anywhere in these decks, mismatch.
- Post-layout parasitics: every deck is a schematic bench.
