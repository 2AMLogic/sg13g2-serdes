# TX R4 swing-shortfall sweep record 20261228-041658-1a04151d-r4sweep-wcs-local

Local ngspice 47 with klt 0.10.0, backend `local-parallel`, four workers and the pinned SG13G2 v0.3.0 PDK. Raw reports are gzip compressed. See the [comparison and reproduction command](../20261126-r4sweep-verdict/verdict.md#erratum-2026-12-28).

**Sizing evidence, not a spec result and not a measurement.** Issue #286. Nothing here is measured, no `spec/` row is graded and R3/R4 are not edited. The tested range bounds the tested designs only.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- Repository klt pin: `9152898a2cde84ba0ec2d95b1053ba3274053108`. Executed versions are in report provenance.
- Input source: Git `1a04151d4e4320b81ac1f45fe7d7d13e7fd6a2c2`. Circuit: PR #270 series load return. RT1/RT2 = 50 ohm typical at RT scale 1.
- generator `sim/tx/make_sweep_r4.py` sha256 `b458ed4e83c55d7f24459feb37a847030535d77efa1413fa9d7f1dec837bd0a2`, candidates `sim/tx/r4sweep_candidates.json` sha256 `7ef527d2b5f99a85d49733e6d79aa613ac6e786278564b5bb7f0c38879e2fa4a`
- `r4sweep_ctl_wcs.sp` sha256 `fc6c0939b9832aac2133bd2c681a63f888c304893011de4c380d85f73c41b8d3`, `r4sweep_ctl_wcs.request.json` sha256 `fffc79df603c81fa9bd2ddafa89333df3d428cb40824d9fba0cc1bc43f032fe8`
- `r4sweep_dvb_m40_wcs.sp` sha256 `0f607fcff7981a660a5236ce826ca7072b08353264bfab4098c7ead605fe7b23`, `r4sweep_dvb_m40_wcs.request.json` sha256 `916bb54825f4eff1ac41a2152847d589f8e40dc7f1fe5341092293b1bfaa50c9`
- `r4sweep_dvb_p40_wcs.sp` sha256 `79b75503ddcc8d6d01a47bf02fd8b625a7eee77fccc4004996f96720dfd3798f`, `r4sweep_dvb_p40_wcs.request.json` sha256 `82a6fb99733dbae8ed2bfb855a0782a008ad0dd1fe925e2beed5a660c29779a8`
- `r4sweep_dvb_p80_wcs.sp` sha256 `65becce9e575a7f3ddaaa496af08e3f1ec9c2b11e856e809d70c533e569846d5`, `r4sweep_dvb_p80_wcs.request.json` sha256 `0d8d8ad9d829a2a9129ac7d12fe8872b4f430a1a1e1126d550bbd50e33ea7903`
- `r4sweep_dvb_p120_wcs.sp` sha256 `120d09f830fd9b6bd051489547eec012b54abf15b4aae46194a64cf8da332d3a`, `r4sweep_dvb_p120_wcs.request.json` sha256 `7bde3fbe78d19ad85eb18c1154ef0097d6efa6fe2c3e0fc8d61692a710440a85`
- `r4sweep_rtk_125_wcs.sp` sha256 `2bad4dc8c108d7daf117930885272edb4acb53a035145961d5a0754cd1bf09a0`, `r4sweep_rtk_125_wcs.request.json` sha256 `26b92b3dd5b4e9c51fd63b574ff3d0758538695c5c2dd0671e05cba4cbe3d37a`
- `r4sweep_rtk_150_wcs.sp` sha256 `5a414fc5d2bac79b8dd5e0defe29ce4392837c8a74bd3b410d6e71635ca818a8`, `r4sweep_rtk_150_wcs.request.json` sha256 `8ab10a1670e6d6cb62e868daa7c330081917c83cdf7b9b841af7e90429826e3e`
- `r4sweep_rtk_200_wcs.sp` sha256 `8538f314930827d3b1e00014fc96561ea41690b6789552c5c5fbae66daf2f153`, `r4sweep_rtk_200_wcs.request.json` sha256 `75028d66800be0c066ee61ea9dd682821748d86f1aac1c5a526682f6c965fea3`
- `r4sweep_c_p80_r200_wcs.sp` sha256 `9d91e9abcdef5a908445c8780a7701faa0e5ff18d4170b0a5d2dc6962eb3a0a1`, `r4sweep_c_p80_r200_wcs.request.json` sha256 `6d0f45821ac6d02c62e91e15ac065fa188a38cc5e3e10ffba45e1e7fc4fad153`
- `r4sweep_c_p80_r300_wcs.sp` sha256 `9ca0e88123d38973ac7004fd2987c4f04820c1136613f4848bd094e169510bbc`, `r4sweep_c_p80_r300_wcs.request.json` sha256 `65793551df68be2255ffc8381c82940830252be6d0a8e2dc5892eb7ebcdb2b3e`
- `r4sweep_c_p120_r300_wcs.sp` sha256 `558300bfa95d5cc5a48a7fea82b749df9afa589fb861c051c72cb2010bcb4171`, `r4sweep_c_p120_r300_wcs.request.json` sha256 `cfc2912f4c5a754b5ada547552cb87d611d8b2bf9f732b8fa8bf49ed5f705644`
- `r4sweep_c_p80_r400_wcs.sp` sha256 `53b89773d02113a7fe2633b2852b7ce8200a8d398627f8cf65674c40a457610c`, `r4sweep_c_p80_r400_wcs.request.json` sha256 `30c9536f80b2ec7ac6fce814511850efb9d1e72498ec49ac75f878fba13d272c`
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
| ctl | +0 | 1.00 | 194.1 | 193.8 | 199.8 | 4.30 / 4.31 | 96.3 | 0.769 | 8.8/8.8 | -305.9 | -105.9 |
| dvb_m40 | -40 | 1.00 | 126.3 | 125.7 | 134.3 | 2.79 / 2.79 | 118.1 | 0.803 | 18.9/18.7 | -373.7 | -173.7 |
| dvb_p40 | +40 | 1.00 | 224.0 | 223.8 | 231.7 | 4.98 / 5.04 | 86.9 | 0.752 | 7.5/7.4 | -276.0 | -76.0 |
| dvb_p80 | +80 | 1.00 | 237.8 | 237.5 | 243.6 | 5.38 / 5.56 | 82.1 | 0.740 | 7.1/7.1 | -262.2 | -62.2 |
| dvb_p120 | +120 | 1.00 | 233.9 | 233.5 | 237.2 | 5.67 / 6.04 | 81.6 | 0.731 | 7.4/7.3 | -266.1 | -66.1 |
| rtk_125 | +0 | 1.25 | 217.5 | 217.1 | 223.5 | 4.30 / 4.31 | 96.0 | 0.738 | 8.0/7.9 | -282.5 | -82.5 |
| rtk_150 | +0 | 1.50 | 236.5 | 236.1 | 242.7 | 4.30 / 4.31 | 95.7 | 0.709 | 7.5/7.5 | -263.5 | -63.5 |
| rtk_200 | +0 | 2.00 | 265.7 | 265.2 | 272.2 | 4.30 / 4.31 | 95.4 | 0.653 | 6.9/6.9 | -234.3 | -34.3 |
| c_p80_r200 | +80 | 2.00 | 324.9 | 324.5 | 331.6 | 5.37 / 5.56 | 81.3 | 0.595 | 5.8/5.7 | -175.1 | 24.9 |
| c_p80_r300 | +80 | 3.00 | 370.0 | 369.6 | 377.2 | 5.37 / 5.55 | 80.8 | 0.462 | 5.5/5.4 | -130.0 | 70.0 |
| c_p120_r300 | +120 | 3.00 | 363.5 | 362.9 | 367.2 | 5.65 / 6.02 | 80.6 | 0.443 | 5.7/5.6 | -136.5 | 63.5 |
| c_p80_r400 | +80 | 4.00 | 397.4 | 397.0 | 404.9 | 5.36 / 5.54 | 80.4 | 0.336 | 5.3/5.3 | -102.6 | 97.4 |
| c_p80_r600 | +80 | 6.00 | 410.6 | 410.3 | 417.1 | 5.19 / 5.38 | 79.8 | 0.126 | 5.3/5.3 | -89.4 | 110.6 |

## R3 stress over the wcs corners (3 supplies x 3 temperatures, includes 1.32 V)

Extrema use available measurements. Gaps are listed below.

| candidate | corners pass/fail/error/missing | smallest driver_ffe R3 margin V (card, corner) | smallest predriver/bias R3 margin V (card, corner) | min static mVppd (corner) | wcs 1.20 V / 27 C static mVppd |
|---|---|---|---|---|---|
| ctl | 8/0/1/0 | 0.025 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.009 (vc_max_pre_main_outn, wcs/1.320V/-40C) | 194.1 (wcs/1.080V/-40C) | 367.0 |
| dvb_m40 | 8/0/1/0 | 0.008 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.008 (vc_max_pre_main_outn, wcs/1.320V/-40C) | 126.3 (wcs/1.080V/-40C) | 276.8 |
| dvb_p40 | 8/0/1/0 | 0.053 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.009 (vc_max_pre_main_outn, wcs/1.320V/-40C) | 224.0 (wcs/1.080V/-40C) | 425.0 |
| dvb_p80 | 9/0/0/0 | 0.091 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.009 (vc_max_pre_main_outn, wcs/1.320V/-40C) | 237.8 (wcs/1.080V/-40C) | 461.4 |
| dvb_p120 | 8/0/1/0 | 0.121 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.009 (vc_max_pre_main_outn, wcs/1.320V/-40C) | 233.9 (wcs/1.080V/-40C) | 483.9 |
| rtk_125 | 8/0/1/0 | 0.033 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.009 (vc_max_pre_main_outn, wcs/1.320V/-40C) | 217.5 (wcs/1.080V/-40C) | 405.9 |
| rtk_150 | 9/0/0/0 | 0.042 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.009 (vc_max_pre_main_outn, wcs/1.320V/-40C) | 236.5 (wcs/1.080V/-40C) | 436.9 |
| rtk_200 | 8/0/1/0 | 0.061 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.009 (vc_max_pre_main_outn, wcs/1.320V/-40C) | 265.7 (wcs/1.080V/-40C) | 483.0 |
| c_p80_r200 | 9/0/0/0 | 0.213 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.009 (vc_max_pre_main_outn, wcs/1.320V/-40C) | 324.9 (wcs/1.080V/-40C) | 604.2 |
| c_p80_r300 | 8/0/1/0 | 0.344 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.009 (vc_max_pre_main_outn, wcs/1.320V/-40C) | 370.0 (wcs/1.080V/-40C) | 593.0 |
| c_p120_r300 | 9/0/0/0 | 0.495 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.009 (vc_max_pre_main_outn, wcs/1.320V/-40C) | 363.5 (wcs/1.080V/-40C) | 583.6 |
| c_p80_r400 | 9/0/0/0 | 0.480 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.009 (vc_max_pre_main_outn, wcs/1.320V/-40C) | 344.0 (wcs/1.080V/125C) | 512.2 |
| c_p80_r600 | 8/0/1/0 | 0.803 (vc_max_drv_out_n, wcs/1.320V/-40C) | 0.010 (vc_max_pre_post_outn, wcs/1.320V/-40C) | 137.0 (wcs/1.200V/125C) | 295.1 |

## Failing, errored or missing data

- ctl wcs/1.320V/125C: error (analysis_aborted, nonconvergence, timestep_too_small).
- dvb_m40 wcs/1.080V/125C: error (analysis_aborted, nonconvergence, timestep_too_small).
- dvb_p40 wcs/1.200V/125C: error (analysis_aborted, nonconvergence, timestep_too_small).
- dvb_p120 wcs/1.200V/125C: error (analysis_aborted, nonconvergence, timestep_too_small).
- rtk_125 wcs/1.080V/125C: error (analysis_aborted, nonconvergence, timestep_too_small).
- rtk_200 wcs/1.320V/125C: error (analysis_aborted, nonconvergence, timestep_too_small).
- c_p80_r300 wcs/1.320V/125C: error (analysis_aborted, nonconvergence, timestep_too_small).
- c_p80_r600 wcs/1.320V/27C: error (analysis_aborted, dc_homotopy_recovery, timestep_too_small).

## Control cross-check

Baseline: [`20261123-211956-ee22e3c-vce`](../20261123-211956-ee22e3c-vce/record.md) (PR #270 series load return).
The three TX cell hashes match the baseline record.

| set | corner | recorded static mVppd (hi - lo) | this record, `ctl` | delta mVppd |
|---|---|---:|---:|---:|
| tx_sizing_ffe0_wcs | wcs/1.080V/-40C | 194.138 | 194.138 | 0.000 |
| tx_sizing_ffe1_wcs | wcs/1.080V/-40C | 123.788 | n/a | n/a |
| tx_sizing_ffe0_typ | typ/1.200V/27C | 402.155 | n/a | n/a |
| tx_sizing_ffe1_typ | typ/1.200V/27C | 257.268 | n/a | n/a |

## Run
- r4sweep_c_p120_r300_wcs exit=0
- r4sweep_c_p80_r200_wcs exit=0
- r4sweep_c_p80_r300_wcs exit=4
- r4sweep_c_p80_r400_wcs exit=0
- r4sweep_c_p80_r600_wcs exit=4
- r4sweep_ctl_wcs exit=4
- r4sweep_dvb_m40_wcs exit=4
- r4sweep_dvb_p120_wcs exit=4
- r4sweep_dvb_p40_wcs exit=4
- r4sweep_dvb_p80_wcs exit=0
- r4sweep_rtk_125_wcs exit=4
- r4sweep_rtk_150_wcs exit=0
- r4sweep_rtk_200_wcs exit=4
