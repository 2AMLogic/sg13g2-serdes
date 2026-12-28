# TX R4 swing-shortfall sweep record 20261228-041658-1a04151d-r4sweep-typ-local

Local ngspice 47 with klt 0.10.0, backend `local-parallel`, four workers and the pinned SG13G2 v0.3.0 PDK. Raw reports are gzip compressed. See the [comparison and reproduction command](../20261126-r4sweep-verdict/verdict.md#erratum-2026-12-28).

**Sizing evidence, not a spec result and not a measurement.** Issue #286. Nothing here is measured, no `spec/` row is graded and R3/R4 are not edited. The tested range bounds the tested designs only.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- Repository klt pin: `9152898a2cde84ba0ec2d95b1053ba3274053108`. Executed versions are in report provenance.
- Input source: Git `1a04151d4e4320b81ac1f45fe7d7d13e7fd6a2c2`. Circuit: PR #270 series load return. RT1/RT2 = 50 ohm typical at RT scale 1.
- generator `sim/tx/make_sweep_r4.py` sha256 `b458ed4e83c55d7f24459feb37a847030535d77efa1413fa9d7f1dec837bd0a2`, candidates `sim/tx/r4sweep_candidates.json` sha256 `7ef527d2b5f99a85d49733e6d79aa613ac6e786278564b5bb7f0c38879e2fa4a`
- `r4sweep_ctl_typ.sp` sha256 `a8867cfb72c3df8779985f60567fb314b94ee9077c8f3f06efcac9652367c910`, `r4sweep_ctl_typ.request.json` sha256 `32d576a4562d190e7ec8f4723772a9778035949f9db6881d768010de6a0b6ab6`
- `r4sweep_c_p80_r300_typ.sp` sha256 `5f157c82df8c405527b155d982a1262abde4fb0974cc10a643cb151c572b11e3`, `r4sweep_c_p80_r300_typ.request.json` sha256 `ddc48594710681b3e30525b442a58c628d31ef880a89cd3a2e2a891ca9097ade`
- `r4sweep_c_p80_r400_typ.sp` sha256 `e3d3422e85a56949501beccd17f4dab17bb8dd9ef8cdf01c80757570ea22db51`, `r4sweep_c_p80_r400_typ.request.json` sha256 `9d2ba84cc2d6afe3ac9a108b734abbb078fd23c0295de48f5a92ed87bf69c875`
- `r4sweep_c_p80_r600_typ.sp` sha256 `5199ee5678031b7ab1f5bf81162aa4b522628f50a170e3ce928fc645a284eb86`, `r4sweep_c_p80_r600_typ.request.json` sha256 `309c55f64513d0675580342211ddc4803193f89395324c2d78bd9d291f1e08af`
- netlist `design/tx/netlists/bias.spice` sha256 `65855605637769fa33445dfe22c55dedce04b7577ac83a211286d0336e3a47e0`
- netlist `design/tx/netlists/predriver.spice` sha256 `7560c58c40f02776081d1eb27b67d3373c5750c9abd18d81932261b45b32f331`
- netlist `design/tx/netlists/driver_ffe.spice` sha256 `874e0b5eea8d1201873fccbe623c9c2185cb569b2225813c7bcd25992b7064e8`

## Swing quantity

`swing = v(padp) - v(padn)` across the fixed external 100 ohm differential load (`Rload`), behind the R18 pad stand-in per leg (4 ohm series + 70.66 fF extracted pad C + PDK ESD clamp diodes; not the pad_esd cell). Stimulus: the issue #21 stream, a static 12-one preamble, a 12-zero run, a 12-one run, then a 48-bit PRBS-7 slice at 100 ps/bit. FFE off (post-cursor slice bias 0 V).

- `static` = `r4_steady_hi - r4_steady_lo`: v(vd) sampled at 1.35 ns (end of the first 12-one run, ~1.13 ns settled) and 2.55 ns (end of the 12-zero run).
- `PRBS run` = `r4_prbs_run_hi - r4_prbs_run_lo`: v(vd) 10 ps before the end of the longest one run (4 bits, 6.59 ns) and longest zero run (6 bits, 4.39 ns) of the PRBS-7 slice.
- `PRBS p-p` = `r4_prbs_max_v - r4_prbs_min_v` over 3.9..8.8 ns (peak excursion incl. overshoot; an upper bound on a settled level).
- With FFE off the static and PRBS-run levels are the VOD-style quantity comparable with R4. The de-emphasised level (all three slices on) is reported separately in the control table; it is a de-emphasis measurement, not a VOD figure.

## Sweep at the low-supply cold corner `typ/1.080V/-40C` (process typ), FFE off

| candidate | dvb mV | RT scale | static mVppd | PRBS run mVppd | PRBS p-p mVppd | XQTM Ic / Ie mA | tail Vce min mV | pair Vce min V | R7 rise/fall ps | vs 500 mV | vs 300 mV |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ctl | +0 | 1.00 | 212.4 | 212.1 | 218.0 | 5.04 / 5.04 | 100.6 | 0.758 | 7.2/7.1 | -287.6 | -87.6 |
| c_p80_r300 | +80 | 3.00 | 430.2 | 429.7 | 438.1 | 6.39 / 6.55 | 81.5 | 0.426 | 4.3/4.3 | -69.8 | 130.2 |
| c_p80_r400 | +80 | 4.00 | 465.2 | 464.6 | 473.6 | 6.38 / 6.54 | 80.9 | 0.292 | 4.2/4.2 | -34.8 | 165.2 |
| c_p80_r600 | +80 | 6.00 | 461.9 | 461.5 | 466.9 | 5.96 / 6.14 | 79.4 | 0.110 | 4.2/4.2 | -38.1 | 161.9 |

## R3 stress over the typ corners (3 supplies x 3 temperatures, includes 1.32 V)

Extrema use available measurements. Gaps are listed below.

| candidate | corners pass/fail/error/missing | smallest driver_ffe R3 margin V (card, corner) | smallest predriver/bias R3 margin V (card, corner) | min static mVppd (corner) | typ 1.20 V / 27 C static mVppd |
|---|---|---|---|---|---|
| ctl | 9/0/0/0 | 0.025 (vc_max_drv_out_n, typ/1.320V/-40C) | 0.010 (vc_max_pre_main_outn, typ/1.320V/-40C) | 212.4 (typ/1.080V/-40C) | 402.2 |
| c_p80_r300 | 9/0/0/0 | 0.351 (vc_max_drv_out_n, typ/1.320V/-40C) | 0.010 (vc_max_pre_main_outn, typ/1.320V/-40C) | 430.2 (typ/1.080V/-40C) | 656.0 |
| c_p80_r400 | 9/0/0/0 | 0.493 (vc_max_drv_out_n, typ/1.320V/-40C) | 0.010 (vc_max_pre_main_outn, typ/1.320V/-40C) | 389.2 (typ/1.080V/125C) | 571.0 |
| c_p80_r600 | 7/1/1/0 | 0.776 (vc_max_drv_out_n, typ/1.320V/-40C) | -0.003 (vc_max_pre_post_outn, typ/1.320V/-40C) | 168.3 (typ/1.200V/125C) | 344.8 |

## Failing, errored or missing data

- c_p80_r600 typ/1.320V/-40C: fail (vc_max_pre_post_outp, vc_max_pre_post_outn).
- c_p80_r600 typ/1.320V/27C: error (analysis_aborted, dc_homotopy_recovery, timestep_too_small).

## Control cross-check

Baseline: [`20261123-211956-ee22e3c-vce`](../20261123-211956-ee22e3c-vce/record.md) (PR #270 series load return).
The three TX cell hashes match the baseline record.

| set | corner | recorded static mVppd (hi - lo) | this record, `ctl` | delta mVppd |
|---|---|---:|---:|---:|
| tx_sizing_ffe0_wcs | wcs/1.080V/-40C | 194.138 | n/a | n/a |
| tx_sizing_ffe1_wcs | wcs/1.080V/-40C | 123.788 | n/a | n/a |
| tx_sizing_ffe0_typ | typ/1.200V/27C | 402.155 | 402.155 | 0.000 |
| tx_sizing_ffe1_typ | typ/1.200V/27C | 257.268 | n/a | n/a |

## Run
- r4sweep_c_p80_r300_typ exit=0
- r4sweep_c_p80_r400_typ exit=0
- r4sweep_c_p80_r600_typ exit=4
- r4sweep_ctl_typ exit=0
