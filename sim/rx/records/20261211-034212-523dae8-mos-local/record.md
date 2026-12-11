# RX MOS-cell sizing record 20261211-034212-523dae8-mos-local

**Sizing evidence, not a spec result and not a measurement.** Simulated with schematic netlists, ideal clock and data sources,
and an assumed lumped output load. No `spec/` row is graded here. The limits in the request are
first-look bounds that grade this record only. DR-008 item 3 leaves the requirement open.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- klt: `5dbbad05ff42265c92a6f3d2f20d1bbcd2957d49` (layout/toolchain.json)
- `sim/rx/lvl_cml2cmos.sp` deck sha256 `f3f42be897411843b862c2f304d1064151069d99239a6f8c69ecfa31cddf6769`. Request in this checkout: `lvl_cml2cmos.request.json` sha256 `ebdba186bc30f197e35b136e53ff29166d123d247216356dc690daf84ef7104a`
- netlists, via `.include`: `design/rx/netlists/latch_cml.spice` sha256 `f829d16d83c2bc026d5aff9b7edc14206956a1c73b31df5d29fc2ca1b368166a`, `design/rx/netlists/clk_buf_quad.spice` sha256 `95f3356809f3bff3f6d1c25738b3faa73182ce099689abf19f7417e2018ed148`, `design/rx/netlists/lvl_cml2cmos.spice` sha256 `b5b0683cc7226ce986d4d7b8a151f6ad5dd8de0767b31f7f0fde9f4ea4a9f4d3`
- Circuit: the `latch_regen` deck (clock buffer + `latch_cml`) with one `lvl_cml2cmos` on `qp`/`qn`, as `Xlvl_d0` sits on `Xlat_d0` in `design/rx/netlists/rx_top.spice`. At lock, `d180` samples the alternate eye centre. The Alexander edge samplers `e90/e270` close near zero differential on a transition. Under equal loading the settled `d0` input gives an optimistic upper bound on decision swing and settling margin at the crossings. Only `d0` was simulated.
- Input stimulus: ideal 5 GHz quadrature clock, ±150 mV per phase about 0.8333 vdd, 50 % duty. The data legs swing ±10 mV in opposition (±20 mV differential). The 5 Gb/s half-rate input alternates every 200 ps during hold, leaving settled data throughout the next sample aperture. The receiver sees a 100 ps line UI and, for alternating data, about 50 ps from crossing to eye-centre decision. The table gives the half-rate differential swing and single-ended `qp` midpoint.
- Load: 20 fF on `d0` to ground, an assumption (the CMOS deserializer behind the converter does not exist yet); the same lumped load as the TX clock-converter bench.
- Corner set: 5 MOS process corners (tt/ff/ss/fs/sf) x 1.08/1.2/1.32 V x -40/27/125 C = 45 corners. Each MOS corner is ganged with an HBT / CAP / RES section as in `sim/tx/make_tb.py` (tt_typ, ff_bcs, ss_wcs, fs_typ, sf_typ), a 45-point subset of the 135-point mixed-stage PVT-full grid. Mismatch and Monte Carlo are not run.
- Models: MOS is PSP103 through `osdi_preload` (psp103, psp103_nqs, r3_cmc, mosvar); the HBT is `npn13G2` from the PDK's HBT section; schematic resistors are ideal `res` elements of `design/rx` (the CAP / RES sections are ganged for the TX pairing and act on nothing here).
- Parasitics source: none. Schematic netlists, lumped load, no extracted or estimated interconnect.
- Applicable requirement: none is defined for this cell (DR-008 item 3; R2 leaves the level conversion open, issue #241). First-look bounds used instead: the output reaches 90 % of vdd high and 10 % of vdd low, within 100 ps of the hold edge that regenerates the bit (half the 5 GHz clock period, the `latch_regen` limit: the time to the next sample phase).

## Run
- command: `cd sim/rx && klt sim --backend local --report-out records/20261211-034212-523dae8-mos-local/lvl_cml2cmos.report.json lvl_cml2cmos.request.json`
- lvl_cml2cmos exit=4
- [Operating points, design changes and baseline comparison](sizing.md)
- status **error** (28/45 corners pass, 7 fail, 10 error, 15 measurements `not_reached`); engine local, ngspice 47

## lvl_cml2cmos (latch-driven, 5 Gb/s 1010 per wire, 20 fF load)

`tpd` is from the latch differential output `q = v(qp) - v(qn)` crossing zero (which happens during the latch's sample phase) to `d0` crossing vdd/2. `hold->` is from the clock edge that closes the sample phase (`ck` falling, the edge the `latch_regen` record measures from) to `d0` reaching 90 % (LH) or 10 % (HL) of vdd; those two carry the 100 ps first-look limit. `tr`/`tf` are the 10 %-90 % output edges and `high`/`low` the time `d0` spends above and below vdd/2 for one bit (200 ps each at the input). `q swing` is the peak-to-peak differential latch output. `qp midpoint` averages the maximum and minimum of `v(qp)` over 2–3 ns. The pair's common mode requires simultaneous samples of `qp` and `qn`. `Idd` is the converter's own supply current (through `Vddc`), averaged over 2-3 ns. An n/a timing has no valid edge delay.

| corner | q swing (V) | qp midpoint (V) | out hi (V) | out lo (V) | tpd LH (ps) | tpd HL (ps) | hold->90 % LH (ps) | hold->10 % HL (ps) | tr / tf (ps) | high / low (ps) | Idd (mA) | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ff_bcs/1.080V/-40C | 0.38 | 0.994 | 1.099 | -0.023 | 127.5 | 108.4 | 84.7 | 47.2 | 84.4 / 62.5 | 179.3 / 220.7 | 1.154 | ok |
| ff_bcs/1.080V/125C | 0.54 | 0.927 | 1.082 | -0.040 | 60.2 | 122.8 | 25.7 | 62.1 | -317.0 / 44.6 | 262.3 / 137.7 | 1.346 | ok |
| ff_bcs/1.080V/27C | 0.44 | 0.969 | 1.097 | -0.030 | 96.0 | 111.7 | 50.9 | 48.3 | 90.2 / 61.9 | 215.3 / 184.7 | 1.244 | ok |
| ff_bcs/1.200V/-40C | 0.63 | 1.021 | 1.213 | -0.040 | 51.2 | 102.5 | 12.8 | 43.9 | 62.7 / 34.2 | 249.2 / 150.8 | 1.411 | ok |
| ff_bcs/1.200V/125C | 0.75 | 0.962 | 1.194 | -0.054 | 36.9 | 115.7 | -0.6 | 55.9 | -333.8 / 37.4 | 277.2 / 122.8 | 1.526 | ok |
| ff_bcs/1.200V/27C | 0.68 | 0.995 | 1.205 | -0.046 | 46.5 | 109.9 | 5.3 | 47.5 | -336.1 / 33.8 | 261.8 / 138.2 | 1.453 | ok |
| ff_bcs/1.320V/-40C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| ff_bcs/1.320V/125C | 0.91 | 1.003 | 1.305 | -0.062 | 23.1 | 109.3 | -16.1 | 51.6 | -344.9 / 33.9 | 284.4 / 115.6 | 1.697 | ok |
| ff_bcs/1.320V/27C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| fs_typ/1.080V/-40C | 0.32 | 1.008 | 0.762 | -0.023 | 172.8 | 91.6 | n/a | 42.2 | n/a / n/a | 117.4 / 282.6 | 1.082 | LH edge stops at 0.762 V, under 90 % of vdd |
| fs_typ/1.080V/125C | 0.46 | 0.952 | 1.068 | -0.040 | 104.4 | 130.3 | 82.5 | 73.0 | 124.7 / 51.6 | 225.8 / 174.1 | 1.353 | ok |
| fs_typ/1.080V/27C | 0.38 | 0.987 | 1.029 | -0.032 | 139.6 | 114.5 | 116.2 | 54.4 | 125.8 / 82.7 | 174.3 / 225.6 | 1.222 | hold edge to 90 % LH 116.2 ps > 100 ps |
| fs_typ/1.200V/-40C | 0.53 | 1.050 | 1.216 | -0.039 | 86.2 | 106.9 | 58.0 | 48.4 | 93.8 / 35.9 | 219.1 / 180.9 | 1.405 | ok |
| fs_typ/1.200V/125C | 0.62 | 0.998 | 1.189 | -0.054 | 67.4 | 123.5 | 47.0 | 64.9 | -296.3 / 41.6 | 255.0 / 144.9 | 1.534 | ok |
| fs_typ/1.200V/27C | 0.57 | 1.027 | 1.206 | -0.046 | 79.5 | 115.4 | 51.6 | 53.8 | 98.3 / 36.3 | 235.0 / 165.0 | 1.456 | ok |
| fs_typ/1.320V/-40C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| fs_typ/1.320V/125C | 0.77 | 1.047 | 1.299 | -0.063 | 48.4 | 117.1 | 27.1 | 58.9 | -309.6 / 37.0 | 267.1 / 132.9 | 1.697 | ok |
| fs_typ/1.320V/27C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| sf_typ/1.080V/-40C | 0.32 | 1.008 | 1.044 | -0.027 | 147.6 | 119.2 | 116.2 | 64.1 | 87.8 / 67.0 | 170.1 / 229.9 | 1.108 | hold edge to 90 % LH 116.2 ps > 100 ps |
| sf_typ/1.080V/125C | 0.45 | 0.951 | 1.088 | -0.034 | 71.5 | 140.2 | 42.5 | 85.8 | 95.3 / 54.1 | 268.7 / 131.2 | 1.340 | ok |
| sf_typ/1.080V/27C | 0.37 | 0.987 | 1.099 | -0.034 | 115.5 | 127.2 | 77.0 | 68.9 | 105.3 / 51.2 | 211.2 / 188.8 | 1.222 | ok |
| sf_typ/1.200V/-40C | 0.53 | 1.049 | 1.217 | -0.041 | 66.4 | 113.2 | 32.7 | 56.5 | 76.2 / 38.1 | 245.4 / 154.6 | 1.396 | ok |
| sf_typ/1.200V/125C | 0.62 | 0.998 | 1.201 | -0.050 | 46.4 | 130.7 | 11.9 | 74.1 | -325.1 / 44.9 | 283.3 / 116.7 | 1.514 | ok |
| sf_typ/1.200V/27C | 0.57 | 1.027 | 1.209 | -0.047 | 58.6 | 121.8 | 22.9 | 62.0 | -323.5 / 39.3 | 262.3 / 137.7 | 1.443 | ok |
| sf_typ/1.320V/-40C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| sf_typ/1.320V/125C | 0.77 | 1.047 | 1.318 | -0.058 | 32.6 | 123.2 | -4.9 | 66.5 | -337.1 / 39.8 | 289.1 / 110.9 | 1.669 | ok |
| sf_typ/1.320V/27C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| ss_wcs/1.080V/-40C | 0.26 | 1.020 | 0.420 | -0.026 | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | 1.007 | no high level: out hi 0.420 V < vdd/2; raw 10 % crossing 45.2 ps without a valid high level |
| ss_wcs/1.080V/125C | 0.37 | 0.973 | 1.046 | -0.010 | 124.1 | 152.5 | 115.5 | 104.3 | 153.5 / 66.3 | 228.6 / 171.3 | 1.349 | hold edge to 90 % LH 115.5 ps > 100 ps; hold edge to 10 % HL 104.3 ps > 100 ps |
| ss_wcs/1.080V/27C | 0.31 | 1.002 | 0.761 | -0.038 | 175.5 | 117.3 | n/a | 67.2 | n/a / n/a | 141.1 / 258.8 | 1.175 | LH edge stops at 0.761 V, under 90 % of vdd |
| ss_wcs/1.200V/-40C | 0.45 | 1.075 | 1.215 | -0.046 | 110.4 | 119.7 | 89.4 | 63.4 | 113.9 / 41.8 | 208.2 / 191.8 | 1.393 | ok |
| ss_wcs/1.200V/125C | 0.52 | 1.033 | 1.195 | -0.045 | 83.0 | 143.7 | 67.9 | 90.8 | 120.1 / 53.6 | 260.5 / 139.5 | 1.537 | ok |
| ss_wcs/1.200V/27C | 0.48 | 1.060 | 1.208 | -0.049 | 101.7 | 130.4 | 80.0 | 72.4 | 118.5 / 44.4 | 228.4 / 171.6 | 1.455 | ok |
| ss_wcs/1.320V/-40C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| ss_wcs/1.320V/125C | 0.64 | 1.088 | 1.310 | -0.056 | 62.0 | 135.7 | 42.5 | 80.6 | -297.8 / 47.1 | 273.2 / 126.8 | 1.694 | ok |
| ss_wcs/1.320V/27C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| tt_typ/1.080V/-40C | 0.32 | 1.008 | 0.920 | -0.025 | 158.9 | 108.7 | n/a | 53.6 | n/a / n/a | 148.4 / 251.6 | 1.097 | LH edge stops at 0.920 V, under 90 % of vdd |
| tt_typ/1.080V/125C | 0.45 | 0.952 | 1.083 | -0.038 | 85.2 | 135.2 | 60.0 | 79.2 | 108.0 / 51.8 | 250.0 / 150.0 | 1.347 | ok |
| tt_typ/1.080V/27C | 0.38 | 0.987 | 1.085 | -0.033 | 126.2 | 121.8 | 94.6 | 62.3 | 114.9 / 58.0 | 195.1 / 204.9 | 1.224 | ok |
| tt_typ/1.200V/-40C | 0.53 | 1.049 | 1.217 | -0.040 | 75.0 | 110.1 | 44.2 | 52.5 | 84.1 / 36.7 | 233.6 / 166.4 | 1.401 | ok |
| tt_typ/1.200V/125C | 0.62 | 0.998 | 1.196 | -0.052 | 55.4 | 126.9 | 28.6 | 69.2 | -311.3 / 42.9 | 270.6 / 129.4 | 1.524 | ok |
| tt_typ/1.200V/27C | 0.57 | 1.027 | 1.208 | -0.047 | 67.6 | 118.6 | 35.9 | 57.8 | 86.4 / 37.6 | 250.0 / 150.0 | 1.449 | ok |
| tt_typ/1.320V/-40C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| tt_typ/1.320V/125C | 0.77 | 1.047 | 1.308 | -0.060 | 39.4 | 120.0 | 8.4 | 62.4 | -325.8 / 38.1 | 279.1 / 120.9 | 1.683 | ok |
| tt_typ/1.320V/27C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |

## Reading the grid

- Corners where `d0` never rose above vdd/2 in the window (the converter did not switch high): **1** -- ss_wcs/1.080V/-40C.
- Corners where `d0` crossed vdd/2 but the LH edge stopped under 90 % of vdd: **3** -- fs_typ/1.080V/-40C, ss_wcs/1.080V/27C, tt_typ/1.080V/-40C.
- Corners whose HL edge never came down to 10 % of vdd: **0**.
- Corners over the 100 ps first-look limit, hold edge to 90 % LH: **3** -- fs_typ/1.080V/27C, sf_typ/1.080V/-40C, ss_wcs/1.080V/125C.
- Corners over the 100 ps first-look limit, hold edge to 10 % HL: **1** -- ss_wcs/1.080V/125C.
- Corners inside both first-look limits with full levels: **28 of 35 graded corners** -- ff_bcs/1.080V/-40C, ff_bcs/1.080V/125C, ff_bcs/1.080V/27C, ff_bcs/1.200V/-40C, ff_bcs/1.200V/125C, ff_bcs/1.200V/27C, ff_bcs/1.320V/125C, fs_typ/1.080V/125C, fs_typ/1.200V/-40C, fs_typ/1.200V/125C, fs_typ/1.200V/27C, fs_typ/1.320V/125C, sf_typ/1.080V/125C, sf_typ/1.080V/27C, sf_typ/1.200V/-40C, sf_typ/1.200V/125C, sf_typ/1.200V/27C, sf_typ/1.320V/125C, ss_wcs/1.200V/-40C, ss_wcs/1.200V/125C, ss_wcs/1.200V/27C, ss_wcs/1.320V/125C, tt_typ/1.080V/125C, tt_typ/1.080V/27C, tt_typ/1.200V/-40C, tt_typ/1.200V/125C, tt_typ/1.200V/27C, tt_typ/1.320V/125C.
- Hold edge to 90 % LH, over the 31 corners that reached it: -16.1 ps (ff_bcs/1.320V/125C) to 116.2 ps (fs_typ/1.080V/27C).
- Hold edge to 10 % HL, over the 34 corners with a valid high level and falling delay: 42.2 ps (fs_typ/1.080V/-40C) to 104.3 ps (ss_wcs/1.080V/125C).
- At 1.08 V: 8 of 15 corners inside both first-look limits.
- At 1.20 V: 15 of 15 corners inside both first-look limits.
- At 1.32 V: 5 of 5 corners inside both first-look limits.

## Failing or erroring corners (kept, not dropped)

- ff_bcs/1.320V/-40C: error
  - timestep_too_small ngspice aborted the transient: timestep too small; no results exist past the abort, so measurements beyond it produce no value (engine log: doAnalyses: TRAN:  Timestep too small; initial timepoint: trouble with xclk.xqq2b:npn13g2_nx_vbic-instance q.xclk.xqq2b.qnpn13g2).
  - measurement measurement 'lvl_t_q_rise_s' produced no value
  - measurement measurement 'lvl_t_q_fall_s' produced no value
  - measurement measurement 'lvl_t_q_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise_s' produced no value
  - measurement measurement 'lvl_t_out_fall_s' produced no value
  - measurement measurement 'lvl_t_out_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise10_s' produced no value
  - measurement measurement 'lvl_t_out_hi90_s' produced no value
  - measurement measurement 'lvl_t_out_fall90_s' produced no value
  - measurement measurement 'lvl_t_out_lo10_s' produced no value
  - measurement measurement 'lvl_tck_lh90_s' produced no value
  - measurement measurement 'lvl_tck_hl10_s' produced no value
  - measurement measurement 'lvl_out_hi_v' produced no value
  - measurement measurement 'lvl_out_lo_v' produced no value
  - measurement measurement 'lvl_hi_margin_v' produced no value
  - measurement measurement 'lvl_lo_margin_v' produced no value
  - measurement measurement 'lvl_q_max_v' produced no value
  - measurement measurement 'lvl_q_min_v' produced no value
  - measurement measurement 'lvl_qp_hi_v' produced no value
  - measurement measurement 'lvl_qp_lo_v' produced no value
  - measurement measurement 'lvl_idd_avg' produced no value
  - analysis_aborted analysis aborted by the engine: tran simulation(s) aborted
- ff_bcs/1.320V/27C: error
  - timestep_too_small ngspice aborted the transient: timestep too small; no results exist past the abort, so measurements beyond it produce no value (engine log: doAnalyses: TRAN:  Timestep too small; initial timepoint: trouble with xclk.xqq1a:npn13g2_nx_vbic-instance q.xclk.xqq1a.qnpn13g2).
  - measurement measurement 'lvl_t_q_rise_s' produced no value
  - measurement measurement 'lvl_t_q_fall_s' produced no value
  - measurement measurement 'lvl_t_q_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise_s' produced no value
  - measurement measurement 'lvl_t_out_fall_s' produced no value
  - measurement measurement 'lvl_t_out_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise10_s' produced no value
  - measurement measurement 'lvl_t_out_hi90_s' produced no value
  - measurement measurement 'lvl_t_out_fall90_s' produced no value
  - measurement measurement 'lvl_t_out_lo10_s' produced no value
  - measurement measurement 'lvl_tck_lh90_s' produced no value
  - measurement measurement 'lvl_tck_hl10_s' produced no value
  - measurement measurement 'lvl_out_hi_v' produced no value
  - measurement measurement 'lvl_out_lo_v' produced no value
  - measurement measurement 'lvl_hi_margin_v' produced no value
  - measurement measurement 'lvl_lo_margin_v' produced no value
  - measurement measurement 'lvl_q_max_v' produced no value
  - measurement measurement 'lvl_q_min_v' produced no value
  - measurement measurement 'lvl_qp_hi_v' produced no value
  - measurement measurement 'lvl_qp_lo_v' produced no value
  - measurement measurement 'lvl_idd_avg' produced no value
  - analysis_aborted analysis aborted by the engine: tran simulation(s) aborted
- fs_typ/1.080V/-40C: fail -- LH edge stops at 0.762 V, under 90 % of vdd
- fs_typ/1.080V/27C: fail -- hold edge to 90 % LH 116.2 ps > 100 ps
- fs_typ/1.320V/-40C: error
  - timestep_too_small ngspice aborted the transient: timestep too small; no results exist past the abort, so measurements beyond it produce no value (engine log: doAnalyses: TRAN:  Timestep too small; initial timepoint: trouble with xclk.xqq2b:npn13g2_nx_vbic-instance q.xclk.xqq2b.qnpn13g2).
  - measurement measurement 'lvl_t_q_rise_s' produced no value
  - measurement measurement 'lvl_t_q_fall_s' produced no value
  - measurement measurement 'lvl_t_q_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise_s' produced no value
  - measurement measurement 'lvl_t_out_fall_s' produced no value
  - measurement measurement 'lvl_t_out_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise10_s' produced no value
  - measurement measurement 'lvl_t_out_hi90_s' produced no value
  - measurement measurement 'lvl_t_out_fall90_s' produced no value
  - measurement measurement 'lvl_t_out_lo10_s' produced no value
  - measurement measurement 'lvl_tck_lh90_s' produced no value
  - measurement measurement 'lvl_tck_hl10_s' produced no value
  - measurement measurement 'lvl_out_hi_v' produced no value
  - measurement measurement 'lvl_out_lo_v' produced no value
  - measurement measurement 'lvl_hi_margin_v' produced no value
  - measurement measurement 'lvl_lo_margin_v' produced no value
  - measurement measurement 'lvl_q_max_v' produced no value
  - measurement measurement 'lvl_q_min_v' produced no value
  - measurement measurement 'lvl_qp_hi_v' produced no value
  - measurement measurement 'lvl_qp_lo_v' produced no value
  - measurement measurement 'lvl_idd_avg' produced no value
  - analysis_aborted analysis aborted by the engine: tran simulation(s) aborted
- fs_typ/1.320V/27C: error
  - timestep_too_small ngspice aborted the transient: timestep too small; no results exist past the abort, so measurements beyond it produce no value (engine log: doAnalyses: TRAN:  Timestep too small; initial timepoint: trouble with xclk.xqq1a:npn13g2_nx_vbic-instance q.xclk.xqq1a.qnpn13g2).
  - measurement measurement 'lvl_t_q_rise_s' produced no value
  - measurement measurement 'lvl_t_q_fall_s' produced no value
  - measurement measurement 'lvl_t_q_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise_s' produced no value
  - measurement measurement 'lvl_t_out_fall_s' produced no value
  - measurement measurement 'lvl_t_out_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise10_s' produced no value
  - measurement measurement 'lvl_t_out_hi90_s' produced no value
  - measurement measurement 'lvl_t_out_fall90_s' produced no value
  - measurement measurement 'lvl_t_out_lo10_s' produced no value
  - measurement measurement 'lvl_tck_lh90_s' produced no value
  - measurement measurement 'lvl_tck_hl10_s' produced no value
  - measurement measurement 'lvl_out_hi_v' produced no value
  - measurement measurement 'lvl_out_lo_v' produced no value
  - measurement measurement 'lvl_hi_margin_v' produced no value
  - measurement measurement 'lvl_lo_margin_v' produced no value
  - measurement measurement 'lvl_q_max_v' produced no value
  - measurement measurement 'lvl_q_min_v' produced no value
  - measurement measurement 'lvl_qp_hi_v' produced no value
  - measurement measurement 'lvl_qp_lo_v' produced no value
  - measurement measurement 'lvl_idd_avg' produced no value
  - analysis_aborted analysis aborted by the engine: tran simulation(s) aborted
- sf_typ/1.080V/-40C: fail -- hold edge to 90 % LH 116.2 ps > 100 ps
- sf_typ/1.320V/-40C: error
  - timestep_too_small ngspice aborted the transient: timestep too small; no results exist past the abort, so measurements beyond it produce no value (engine log: doAnalyses: TRAN:  Timestep too small; initial timepoint: trouble with xclk.xqq2b:npn13g2_nx_vbic-instance q.xclk.xqq2b.qnpn13g2).
  - measurement measurement 'lvl_t_q_rise_s' produced no value
  - measurement measurement 'lvl_t_q_fall_s' produced no value
  - measurement measurement 'lvl_t_q_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise_s' produced no value
  - measurement measurement 'lvl_t_out_fall_s' produced no value
  - measurement measurement 'lvl_t_out_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise10_s' produced no value
  - measurement measurement 'lvl_t_out_hi90_s' produced no value
  - measurement measurement 'lvl_t_out_fall90_s' produced no value
  - measurement measurement 'lvl_t_out_lo10_s' produced no value
  - measurement measurement 'lvl_tck_lh90_s' produced no value
  - measurement measurement 'lvl_tck_hl10_s' produced no value
  - measurement measurement 'lvl_out_hi_v' produced no value
  - measurement measurement 'lvl_out_lo_v' produced no value
  - measurement measurement 'lvl_hi_margin_v' produced no value
  - measurement measurement 'lvl_lo_margin_v' produced no value
  - measurement measurement 'lvl_q_max_v' produced no value
  - measurement measurement 'lvl_q_min_v' produced no value
  - measurement measurement 'lvl_qp_hi_v' produced no value
  - measurement measurement 'lvl_qp_lo_v' produced no value
  - measurement measurement 'lvl_idd_avg' produced no value
  - analysis_aborted analysis aborted by the engine: tran simulation(s) aborted
- sf_typ/1.320V/27C: error
  - timestep_too_small ngspice aborted the transient: timestep too small; no results exist past the abort, so measurements beyond it produce no value (engine log: doAnalyses: TRAN:  Timestep too small; initial timepoint: trouble with xclk.xqq1a:npn13g2_nx_vbic-instance q.xclk.xqq1a.qnpn13g2).
  - measurement measurement 'lvl_t_q_rise_s' produced no value
  - measurement measurement 'lvl_t_q_fall_s' produced no value
  - measurement measurement 'lvl_t_q_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise_s' produced no value
  - measurement measurement 'lvl_t_out_fall_s' produced no value
  - measurement measurement 'lvl_t_out_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise10_s' produced no value
  - measurement measurement 'lvl_t_out_hi90_s' produced no value
  - measurement measurement 'lvl_t_out_fall90_s' produced no value
  - measurement measurement 'lvl_t_out_lo10_s' produced no value
  - measurement measurement 'lvl_tck_lh90_s' produced no value
  - measurement measurement 'lvl_tck_hl10_s' produced no value
  - measurement measurement 'lvl_out_hi_v' produced no value
  - measurement measurement 'lvl_out_lo_v' produced no value
  - measurement measurement 'lvl_hi_margin_v' produced no value
  - measurement measurement 'lvl_lo_margin_v' produced no value
  - measurement measurement 'lvl_q_max_v' produced no value
  - measurement measurement 'lvl_q_min_v' produced no value
  - measurement measurement 'lvl_qp_hi_v' produced no value
  - measurement measurement 'lvl_qp_lo_v' produced no value
  - measurement measurement 'lvl_idd_avg' produced no value
  - analysis_aborted analysis aborted by the engine: tran simulation(s) aborted
- ss_wcs/1.080V/-40C: fail -- no high level: out hi 0.420 V < vdd/2; raw 10 % crossing 45.2 ps without a valid high level
- ss_wcs/1.080V/125C: fail -- hold edge to 90 % LH 115.5 ps > 100 ps; hold edge to 10 % HL 104.3 ps > 100 ps
- ss_wcs/1.080V/27C: fail -- LH edge stops at 0.761 V, under 90 % of vdd
- ss_wcs/1.320V/-40C: error
  - timestep_too_small ngspice aborted the transient: timestep too small; no results exist past the abort, so measurements beyond it produce no value (engine log: doAnalyses: TRAN:  Timestep too small; initial timepoint: trouble with xclk.xqq2b:npn13g2_nx_vbic-instance q.xclk.xqq2b.qnpn13g2).
  - measurement measurement 'lvl_t_q_rise_s' produced no value
  - measurement measurement 'lvl_t_q_fall_s' produced no value
  - measurement measurement 'lvl_t_q_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise_s' produced no value
  - measurement measurement 'lvl_t_out_fall_s' produced no value
  - measurement measurement 'lvl_t_out_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise10_s' produced no value
  - measurement measurement 'lvl_t_out_hi90_s' produced no value
  - measurement measurement 'lvl_t_out_fall90_s' produced no value
  - measurement measurement 'lvl_t_out_lo10_s' produced no value
  - measurement measurement 'lvl_tck_lh90_s' produced no value
  - measurement measurement 'lvl_tck_hl10_s' produced no value
  - measurement measurement 'lvl_out_hi_v' produced no value
  - measurement measurement 'lvl_out_lo_v' produced no value
  - measurement measurement 'lvl_hi_margin_v' produced no value
  - measurement measurement 'lvl_lo_margin_v' produced no value
  - measurement measurement 'lvl_q_max_v' produced no value
  - measurement measurement 'lvl_q_min_v' produced no value
  - measurement measurement 'lvl_qp_hi_v' produced no value
  - measurement measurement 'lvl_qp_lo_v' produced no value
  - measurement measurement 'lvl_idd_avg' produced no value
  - analysis_aborted analysis aborted by the engine: tran simulation(s) aborted
- ss_wcs/1.320V/27C: error
  - timestep_too_small ngspice aborted the transient: timestep too small; no results exist past the abort, so measurements beyond it produce no value (engine log: doAnalyses: TRAN:  Timestep too small; initial timepoint: trouble with xclk.xqq2b:npn13g2_nx_vbic-instance q.xclk.xqq2b.qnpn13g2).
  - measurement measurement 'lvl_t_q_rise_s' produced no value
  - measurement measurement 'lvl_t_q_fall_s' produced no value
  - measurement measurement 'lvl_t_q_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise_s' produced no value
  - measurement measurement 'lvl_t_out_fall_s' produced no value
  - measurement measurement 'lvl_t_out_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise10_s' produced no value
  - measurement measurement 'lvl_t_out_hi90_s' produced no value
  - measurement measurement 'lvl_t_out_fall90_s' produced no value
  - measurement measurement 'lvl_t_out_lo10_s' produced no value
  - measurement measurement 'lvl_tck_lh90_s' produced no value
  - measurement measurement 'lvl_tck_hl10_s' produced no value
  - measurement measurement 'lvl_out_hi_v' produced no value
  - measurement measurement 'lvl_out_lo_v' produced no value
  - measurement measurement 'lvl_hi_margin_v' produced no value
  - measurement measurement 'lvl_lo_margin_v' produced no value
  - measurement measurement 'lvl_q_max_v' produced no value
  - measurement measurement 'lvl_q_min_v' produced no value
  - measurement measurement 'lvl_qp_hi_v' produced no value
  - measurement measurement 'lvl_qp_lo_v' produced no value
  - measurement measurement 'lvl_idd_avg' produced no value
  - analysis_aborted analysis aborted by the engine: tran simulation(s) aborted
- tt_typ/1.080V/-40C: fail -- LH edge stops at 0.920 V, under 90 % of vdd
- tt_typ/1.320V/-40C: error
  - timestep_too_small ngspice aborted the transient: timestep too small; no results exist past the abort, so measurements beyond it produce no value (engine log: doAnalyses: TRAN:  Timestep too small; initial timepoint: trouble with xclk.xqq2b:npn13g2_nx_vbic-instance q.xclk.xqq2b.qnpn13g2).
  - measurement measurement 'lvl_t_q_rise_s' produced no value
  - measurement measurement 'lvl_t_q_fall_s' produced no value
  - measurement measurement 'lvl_t_q_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise_s' produced no value
  - measurement measurement 'lvl_t_out_fall_s' produced no value
  - measurement measurement 'lvl_t_out_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise10_s' produced no value
  - measurement measurement 'lvl_t_out_hi90_s' produced no value
  - measurement measurement 'lvl_t_out_fall90_s' produced no value
  - measurement measurement 'lvl_t_out_lo10_s' produced no value
  - measurement measurement 'lvl_tck_lh90_s' produced no value
  - measurement measurement 'lvl_tck_hl10_s' produced no value
  - measurement measurement 'lvl_out_hi_v' produced no value
  - measurement measurement 'lvl_out_lo_v' produced no value
  - measurement measurement 'lvl_hi_margin_v' produced no value
  - measurement measurement 'lvl_lo_margin_v' produced no value
  - measurement measurement 'lvl_q_max_v' produced no value
  - measurement measurement 'lvl_q_min_v' produced no value
  - measurement measurement 'lvl_qp_hi_v' produced no value
  - measurement measurement 'lvl_qp_lo_v' produced no value
  - measurement measurement 'lvl_idd_avg' produced no value
  - analysis_aborted analysis aborted by the engine: tran simulation(s) aborted
- tt_typ/1.320V/27C: error
  - timestep_too_small ngspice aborted the transient: timestep too small; no results exist past the abort, so measurements beyond it produce no value (engine log: doAnalyses: TRAN:  Timestep too small; initial timepoint: trouble with xclk.xqq1a:npn13g2_nx_vbic-instance q.xclk.xqq1a.qnpn13g2).
  - measurement measurement 'lvl_t_q_rise_s' produced no value
  - measurement measurement 'lvl_t_q_fall_s' produced no value
  - measurement measurement 'lvl_t_q_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise_s' produced no value
  - measurement measurement 'lvl_t_out_fall_s' produced no value
  - measurement measurement 'lvl_t_out_rise2_s' produced no value
  - measurement measurement 'lvl_t_out_rise10_s' produced no value
  - measurement measurement 'lvl_t_out_hi90_s' produced no value
  - measurement measurement 'lvl_t_out_fall90_s' produced no value
  - measurement measurement 'lvl_t_out_lo10_s' produced no value
  - measurement measurement 'lvl_tck_lh90_s' produced no value
  - measurement measurement 'lvl_tck_hl10_s' produced no value
  - measurement measurement 'lvl_out_hi_v' produced no value
  - measurement measurement 'lvl_out_lo_v' produced no value
  - measurement measurement 'lvl_hi_margin_v' produced no value
  - measurement measurement 'lvl_lo_margin_v' produced no value
  - measurement measurement 'lvl_q_max_v' produced no value
  - measurement measurement 'lvl_q_min_v' produced no value
  - measurement measurement 'lvl_qp_hi_v' produced no value
  - measurement measurement 'lvl_qp_lo_v' produced no value
  - measurement measurement 'lvl_idd_avg' produced no value
  - analysis_aborted analysis aborted by the engine: tran simulation(s) aborted
- 17 of 45 corners are graded other than `pass`; the per-corner cause is the `verdict` column above. Corners graded `pass`: ff_bcs/1.080V/-40C, ff_bcs/1.080V/125C, ff_bcs/1.080V/27C, ff_bcs/1.200V/-40C, ff_bcs/1.200V/125C, ff_bcs/1.200V/27C, ff_bcs/1.320V/125C, fs_typ/1.080V/125C, fs_typ/1.200V/-40C, fs_typ/1.200V/125C, fs_typ/1.200V/27C, fs_typ/1.320V/125C, sf_typ/1.080V/125C, sf_typ/1.080V/27C, sf_typ/1.200V/-40C, sf_typ/1.200V/125C, sf_typ/1.200V/27C, sf_typ/1.320V/125C, ss_wcs/1.200V/-40C, ss_wcs/1.200V/125C, ss_wcs/1.200V/27C, ss_wcs/1.320V/125C, tt_typ/1.080V/125C, tt_typ/1.080V/27C, tt_typ/1.200V/-40C, tt_typ/1.200V/125C, tt_typ/1.200V/27C, tt_typ/1.320V/125C.

## What this record does not establish

- Post-layout timing. The [archived RX layout checks](../../../../layout/analog/rx/records/2026-11-23-9f3e17c/record.md) apply to the reference circuit in that record. The timing bench uses schematic netlists without extracted parasitics, a wire or supply network model, or supply isolation.
- The bench assumes a 20 fF output load. The deserializer that follows `d0`, `d180`, `e90`, `e270` is not implemented, so its input capacitance, its setup time and the valid window it needs are unknown.
- A pass against a requirement. The converter has none; the limits here are first-look bounds, and a corner inside them is not evidence that the converter meets R2 or any other row.
- The latch's own limits. Where the latch does not regenerate enough swing (`latch_regen`, record 20261114-050716-eb34d10: six 1.080 V corners under 0.25 V peak |q|) the converter sees that swing; `q swing` shows it per corner so the cause stays visible.
- Mismatch, Monte Carlo, sampler offset, noise, jitter or data patterns other than 1010 per wire.


**Erratum (2026-12-11, commit 3e290fe).** This record pins `design/rx/netlists/lvl_cml2cmos.spice` at SHA-256 `b5b0683cc7226ce986d4d7b8a151f6ad5dd8de0767b31f7f0fde9f4ea4a9f4d3`. The revised converter at `3e290fe` has SHA-256 `bf35af1ab41c1963d609a56333486401e582b6fdbfc6b15d0d7bd05072ebed35`. The run above used the 33 Ω collector-supply resistor. See [the 68 Ω sizing record](../20261211-035025-3e290fe-mos-local/record.md) for the revised schematic.
