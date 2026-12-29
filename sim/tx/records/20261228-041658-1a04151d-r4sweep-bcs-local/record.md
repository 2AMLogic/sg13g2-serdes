# TX R4 swing-shortfall sweep record 20261228-041658-1a04151d-r4sweep-bcs-local

Local ngspice 47 with klt 0.10.0, backend `local-parallel`, four workers and the pinned SG13G2 v0.3.0 PDK. Raw reports are gzip compressed. See the [comparison and reproduction command](../20261126-r4sweep-verdict/verdict.md#erratum-2026-12-28).

**Sizing evidence, not a spec result and not a measurement.** Issue #286. Nothing here is measured, no `spec/` row is graded and R3/R4 are not edited. The tested range bounds the tested designs only.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- Repository klt pin: `9152898a2cde84ba0ec2d95b1053ba3274053108`. Executed versions are in report provenance.
- Input source: Git `1a04151d4e4320b81ac1f45fe7d7d13e7fd6a2c2`. Circuit: PR #270 series load return. RT1/RT2 = 50 ohm typical at RT scale 1.
- generator `sim/tx/make_sweep_r4.py` sha256 `b458ed4e83c55d7f24459feb37a847030535d77efa1413fa9d7f1dec837bd0a2`, candidates `sim/tx/r4sweep_candidates.json` sha256 `7ef527d2b5f99a85d49733e6d79aa613ac6e786278564b5bb7f0c38879e2fa4a`
- `r4sweep_ctl_bcs.sp` sha256 `c2838bae44779aa75cff3b3c3c91b4f5aaf79f8eb2c40ef876e28073d6cbe00c`, `r4sweep_ctl_bcs.request.json` sha256 `e047be4df90512ac2c1b125dedd78e715834104ea9a65501ab86f0d184df36c1`
- `r4sweep_c_p80_r300_bcs.sp` sha256 `9f0e04824df18782d722f46e86719555708af80b417aada414985c5be828a450`, `r4sweep_c_p80_r300_bcs.request.json` sha256 `f429209fc8e13449104be5cccab5a5f4ee5bae8022b516c18fc2f0ab58183355`
- `r4sweep_c_p80_r400_bcs.sp` sha256 `f07127e059add12def517f9999d4cd1c3802c9f148ea8935c2ffebb68bcec7a5`, `r4sweep_c_p80_r400_bcs.request.json` sha256 `869df025df829f95f49848105a6bd5959d39f50aa58f219b75725b27b6cfcbc2`
- `r4sweep_c_p80_r600_bcs.sp` sha256 `3fbd051d7919c75869207aa2dba0b2040e110b93963614690fc70b5b3d145438`, `r4sweep_c_p80_r600_bcs.request.json` sha256 `665ebb0b51c0af48cbea90c6d6d4b131c718cc90f21a056b61c1cb2dff4ad2a0`
- netlist `design/tx/netlists/bias.spice` sha256 `65855605637769fa33445dfe22c55dedce04b7577ac83a211286d0336e3a47e0`
- netlist `design/tx/netlists/predriver.spice` sha256 `7560c58c40f02776081d1eb27b67d3373c5750c9abd18d81932261b45b32f331`
- netlist `design/tx/netlists/driver_ffe.spice` sha256 `874e0b5eea8d1201873fccbe623c9c2185cb569b2225813c7bcd25992b7064e8`

## Swing quantity

`swing = v(padp) - v(padn)` across the fixed external 100 ohm differential load (`Rload`), behind the R18 pad stand-in per leg (4 ohm series + 70.66 fF extracted pad C + PDK ESD clamp diodes; not the pad_esd cell). Stimulus: the issue #21 stream, a static 12-one preamble, a 12-zero run, a 12-one run, then a 48-bit PRBS-7 slice at 100 ps/bit. FFE off (post-cursor slice bias 0 V).

- `static` = `r4_steady_hi - r4_steady_lo`: v(vd) sampled at 1.35 ns (end of the first 12-one run, ~1.13 ns settled) and 2.55 ns (end of the 12-zero run).
- `PRBS run` = `r4_prbs_run_hi - r4_prbs_run_lo`: v(vd) 10 ps before the end of the longest one run (4 bits, 6.59 ns) and longest zero run (6 bits, 4.39 ns) of the PRBS-7 slice.
- `PRBS p-p` = `r4_prbs_max_v - r4_prbs_min_v` over 3.9..8.8 ns (peak excursion incl. overshoot; an upper bound on a settled level).
- With FFE off the static and PRBS-run levels are the VOD-style quantity comparable with R4. The de-emphasised level (all three slices on) is reported separately in the control table; it is a de-emphasis measurement, not a VOD figure.

## Sweep at the low-supply cold corner `bcs/1.080V/-40C` (process bcs), FFE off

| candidate | dvb mV | RT scale | static mVppd | PRBS run mVppd | PRBS p-p mVppd | XQTM Ic / Ie mA | tail Vce min mV | pair Vce min V | R7 rise/fall ps | vs 500 mV | vs 300 mV |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ctl | +0 | 1.00 | 230.8 | 230.3 | 235.8 | 5.96 / 5.96 | 104.6 | 0.750 | 5.9/5.8 | -269.2 | -69.2 |
| c_p80_r300 | +80 | 3.00 | 502.9 | 502.1 | 511.4 | 7.78 / 7.91 | 81.8 | 0.385 | 3.3/3.3 | 2.9 | 202.9 |
| c_p80_r400 | +80 | 4.00 | 548.3 | 547.4 | 557.4 | 7.77 / 7.90 | 81.0 | 0.243 | 3.3/3.2 | 48.3 | 248.3 |
| c_p80_r600 | +80 | 6.00 | 520.6 | 520.1 | 523.5 | 6.93 / 7.11 | 77.7 | 0.096 | 3.4/3.4 | 20.6 | 220.6 |

## R3 stress over the bcs corners (3 supplies x 3 temperatures, includes 1.32 V)

Extrema use available measurements. Gaps are listed below.

| candidate | corners pass/fail/error/missing | smallest driver_ffe R3 margin V (card, corner) | smallest predriver/bias R3 margin V (card, corner) | min static mVppd (corner) | bcs 1.20 V / 27 C static mVppd |
|---|---|---|---|---|---|
| ctl | 7/0/2/0 | 0.024 (vc_max_drv_out_n, bcs/1.320V/-40C) | 0.011 (vc_max_pre_main_outn, bcs/1.320V/-40C) | 230.8 (bcs/1.080V/-40C) | 438.3 |
| c_p80_r300 | 8/0/1/0 | 0.351 (vc_max_drv_out_n, bcs/1.320V/-40C) | 0.011 (vc_max_pre_main_outn, bcs/1.320V/-40C) | 502.9 (bcs/1.080V/-40C) | 732.2 |
| c_p80_r400 | 7/1/1/0 | 0.502 (vc_max_drv_out_n, bcs/1.320V/-40C) | -0.024 (vc_max_pre_post_outp, bcs/1.320V/-40C) | 442.6 (bcs/1.080V/125C) | 642.3 |
| c_p80_r600 | 7/1/1/0 | 0.744 (vc_max_drv_out_n, bcs/1.320V/-40C) | -0.017 (vc_max_pre_post_outn, bcs/1.320V/-40C) | 204.6 (bcs/1.200V/125C) | 404.1 |

## Failing, errored or missing data

- ctl bcs/1.200V/125C: error (analysis_aborted, nonconvergence, timestep_too_small).
- ctl bcs/1.320V/125C: error (analysis_aborted, nonconvergence, timestep_too_small).
- c_p80_r300 bcs/1.320V/125C: error (analysis_aborted, nonconvergence, timestep_too_small).
- c_p80_r400 bcs/1.320V/-40C: fail (vc_max_pre_post_outp, vc_max_pre_post_outn).
- c_p80_r400 bcs/1.320V/125C: error (analysis_aborted, nonconvergence, timestep_too_small).
- c_p80_r600 bcs/1.320V/-40C: fail (vc_max_pre_post_outp, vc_max_pre_post_outn).
- c_p80_r600 bcs/1.320V/27C: error (analysis_aborted, dc_homotopy_recovery, timestep_too_small).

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
- r4sweep_c_p80_r300_bcs exit=4
- r4sweep_c_p80_r400_bcs exit=4
- r4sweep_c_p80_r600_bcs exit=4
- r4sweep_ctl_bcs exit=4
