# TX R4 swing-shortfall sweep record 20261228-053216-5181f54c-r4sweep-wcs-fleet2

**Sizing evidence, not a spec result and not a measurement.** Issue #286. Nothing here is measured, no `spec/` row is graded and R3/R4 are not edited. The tested range bounds the tested designs only.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- Repository klt pin: `9152898a2cde84ba0ec2d95b1053ba3274053108`. Executed versions are in report provenance.
- Input source: Git `1a04151d4e4320b81ac1f45fe7d7d13e7fd6a2c2`. Circuit: PR #270 series load return. RT1/RT2 = 50 ohm typical at RT scale 1.
- generator `sim/tx/make_sweep_r4.py` sha256 `b458ed4e83c55d7f24459feb37a847030535d77efa1413fa9d7f1dec837bd0a2`, candidates `sim/tx/r4sweep_candidates.json` sha256 `7ef527d2b5f99a85d49733e6d79aa613ac6e786278564b5bb7f0c38879e2fa4a`
- `r4sweep_c_p80_r300_wcs.sp` sha256 `9ca0e88123d38973ac7004fd2987c4f04820c1136613f4848bd094e169510bbc`, `r4sweep_c_p80_r300_wcs.request.json` sha256 `65793551df68be2255ffc8381c82940830252be6d0a8e2dc5892eb7ebcdb2b3e`
- `r4sweep_c_p80_r600_wcs.sp` sha256 `2a0f23e78f46f8ff54af396ef19352b8e79397e93e2e41ee61e69201cb795d01`, `r4sweep_c_p80_r600_wcs.request.json` sha256 `bccb617e7d314061ab2691fad36ef217b9c8e0e534986022d5c847ed9d6c4302`
- netlist `design/tx/netlists/bias.spice` sha256 `65855605637769fa33445dfe22c55dedce04b7577ac83a211286d0336e3a47e0`
- netlist `design/tx/netlists/predriver.spice` sha256 `7560c58c40f02776081d1eb27b67d3373c5750c9abd18d81932261b45b32f331`
- netlist `design/tx/netlists/driver_ffe.spice` sha256 `874e0b5eea8d1201873fccbe623c9c2185cb569b2225813c7bcd25992b7064e8`

## Swing quantity

`swing = v(padp) - v(padn)` across the fixed external 100 ohm differential load (`Rload`), behind the R18 pad stand-in per leg (4 ohm series + 70.66 fF extracted pad C + PDK ESD clamp diodes; not the pad_esd cell). Stimulus: the issue #21 stream, a static 12-one preamble, a 12-zero run, a 12-one run, then a 48-bit PRBS-7 slice at 100 ps/bit. FFE off (post-cursor slice bias 0 V).

- `static` = `r4_steady_hi - r4_steady_lo`: v(vd) sampled at 1.35 ns (end of the first 12-one run, ~1.13 ns settled) and 2.55 ns (end of the 12-zero run).
- `PRBS run` = `r4_prbs_run_hi - r4_prbs_run_lo`: v(vd) 10 ps before the end of the longest one run (4 bits, 6.59 ns) and longest zero run (6 bits, 4.39 ns) of the PRBS-7 slice.
- `PRBS p-p` = `r4_prbs_max_v - r4_prbs_min_v` over 3.9..8.8 ns (peak excursion incl. overshoot; an upper bound on a settled level).
- With FFE off the static and PRBS-run levels are the VOD-style quantity comparable with R4. The de-emphasised level (all three slices on) is reported separately in the control table; it is a de-emphasis measurement, not a VOD figure.

## Sweep at the low-supply cold corner `wcs/1.080V/-40C` (process wcs), FFE off

| candidate | dvb mV | RT scale | static mVppd | PRBS run mVppd | PRBS p-p mVppd | XQTM Ic / Ie mA | tail Vce min mV | pair Vce min V | R7 rise/fall ps | vs 500 mV | vs 300 mV |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| c_p80_r300 | +80 | 3.00 | 370.0 | 369.6 | 377.2 | 5.37 / 5.55 | 80.8 | 0.462 | 5.5/5.4 | -130.0 | 70.0 |
| c_p80_r600 | +80 | 6.00 | 410.6 | 410.3 | 417.1 | 5.19 / 5.38 | 79.8 | 0.126 | 5.3/5.3 | -89.4 | 110.6 |

## R3 stress over the wcs corners (3 supplies x 3 temperatures, includes 1.32 V)

Extrema use available measurements. Gaps are listed below.

| candidate | corners pass/fail/error/missing | smallest driver_ffe R3 margin V (card, corner) | smallest predriver/bias R3 margin V (card, corner) | min static mVppd (corner) | wcs 1.20 V / 27 C static mVppd |
|---|---|---|---|---|---|
| c_p80_r300 | 8/0/1/0 | 0.344 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.009 (vc_max_pre_main_outn, wcs/1.320V/-40C) | 370.0 (wcs/1.080V/-40C) | 593.0 |
| c_p80_r600 | 8/0/1/0 | 0.803 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.010 (vc_max_pre_post_outn, wcs/1.320V/-40C) | 137.0 (wcs/1.200V/125C) | 295.1 |

## Failing, errored or missing data

- c_p80_r300 wcs/1.320V/125C: error (analysis_aborted, nonconvergence, timestep_too_small).
- c_p80_r600 wcs/1.320V/27C: error (analysis_aborted, dc_homotopy_recovery, timestep_too_small).

## Control cross-check

Baseline: [`20261123-211956-ee22e3c-vce`](../20261123-211956-ee22e3c-vce/record.md) (PR #270 series load return).
The three TX cell hashes match the baseline record.

| set | corner | recorded static mVppd (hi - lo) | this record, `ctl` | delta mVppd |
|---|---|---:|---:|---:|
| tx_sizing_ffe0_wcs | wcs/1.080V/-40C | 194.138 | n/a | n/a |
| tx_sizing_ffe1_wcs | wcs/1.080V/-40C | 123.788 | n/a | n/a |
| tx_sizing_ffe0_typ | typ/1.200V/27C | 402.155 | n/a | n/a |
| tx_sizing_ffe1_typ | typ/1.200V/27C | 257.268 | n/a | n/a |

## Run
- batch-set exit=4
