# RX MOS-cell sizing record 20261211-035025-3e290fe-mos-local

**Sizing evidence, not a spec result and not a measurement.** Simulated with schematic netlists, ideal clock and data sources,
and an assumed lumped output load. No `spec/` row is graded here. The limits in the request are
first-look bounds that grade this record only. DR-008 item 3 leaves the requirement open.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- klt: `5dbbad05ff42265c92a6f3d2f20d1bbcd2957d49` (layout/toolchain.json)
- `sim/rx/lvl_cml2cmos.sp` deck sha256 `f3f42be897411843b862c2f304d1064151069d99239a6f8c69ecfa31cddf6769`. Request in this checkout: `lvl_cml2cmos.request.json` sha256 `ebdba186bc30f197e35b136e53ff29166d123d247216356dc690daf84ef7104a`
- netlists, via `.include`: `design/rx/netlists/latch_cml.spice` sha256 `f829d16d83c2bc026d5aff9b7edc14206956a1c73b31df5d29fc2ca1b368166a`, `design/rx/netlists/clk_buf_quad.spice` sha256 `95f3356809f3bff3f6d1c25738b3faa73182ce099689abf19f7417e2018ed148`, `design/rx/netlists/lvl_cml2cmos.spice` sha256 `bf35af1ab41c1963d609a56333486401e582b6fdbfc6b15d0d7bd05072ebed35`
- Circuit: the `latch_regen` deck (clock buffer + `latch_cml`) with one `lvl_cml2cmos` on `qp`/`qn`, as `Xlvl_d0` sits on `Xlat_d0` in `design/rx/netlists/rx_top.spice`. At lock, `d180` samples the alternate eye centre. The Alexander edge samplers `e90/e270` close near zero differential on a transition. Under equal loading the settled `d0` input gives an optimistic upper bound on decision swing and settling margin at the crossings. Only `d0` was simulated.
- Input stimulus: ideal 5 GHz quadrature clock, ±150 mV per phase about 0.8333 vdd, 50 % duty. The data legs swing ±10 mV in opposition (±20 mV differential). The 5 Gb/s half-rate input alternates every 200 ps during hold, leaving settled data throughout the next sample aperture. The receiver sees a 100 ps line UI and, for alternating data, about 50 ps from crossing to eye-centre decision. The table gives the half-rate differential swing and single-ended `qp` midpoint.
- Load: 20 fF on `d0` to ground, an assumption (the CMOS deserializer behind the converter does not exist yet); the same lumped load as the TX clock-converter bench.
- Corner set: 5 MOS process corners (tt/ff/ss/fs/sf) x 1.08/1.2/1.32 V x -40/27/125 C = 45 corners. Each MOS corner is ganged with an HBT / CAP / RES section as in `sim/tx/make_tb.py` (tt_typ, ff_bcs, ss_wcs, fs_typ, sf_typ), a 45-point subset of the 135-point mixed-stage PVT-full grid. Mismatch and Monte Carlo are not run.
- Models: MOS is PSP103 through `osdi_preload` (psp103, psp103_nqs, r3_cmc, mosvar); the HBT is `npn13G2` from the PDK's HBT section; schematic resistors are ideal `res` elements of `design/rx` (the CAP / RES sections are ganged for the TX pairing and act on nothing here).
- Parasitics source: none. Schematic netlists, lumped load, no extracted or estimated interconnect.
- Applicable requirement: none is defined for this cell (DR-008 item 3; R2 leaves the level conversion open, issue #241). First-look bounds used instead: the output reaches 90 % of vdd high and 10 % of vdd low, within 100 ps of the hold edge that regenerates the bit (half the 5 GHz clock period, the `latch_regen` limit: the time to the next sample phase).

## Run
- command: `cd sim/rx && klt sim --backend local --report-out records/20261211-035025-3e290fe-mos-local/lvl_cml2cmos.report.json lvl_cml2cmos.request.json`
- lvl_cml2cmos exit=4
- [Operating points, design changes and baseline comparison](sizing.md)
- status **error** (28/45 corners pass, 7 fail, 10 error, 15 measurements `not_reached`); engine local, ngspice 47

## lvl_cml2cmos (latch-driven, 5 Gb/s 1010 per wire, 20 fF load)

`tpd` is from the latch differential output `q = v(qp) - v(qn)` crossing zero (which happens during the latch's sample phase) to `d0` crossing vdd/2. `hold->` is from the clock edge that closes the sample phase (`ck` falling, the edge the `latch_regen` record measures from) to `d0` reaching 90 % (LH) or 10 % (HL) of vdd; those two carry the 100 ps first-look limit. `tr`/`tf` are the 10 %-90 % output edges and `high`/`low` the time `d0` spends above and below vdd/2 for one bit (200 ps each at the input). `q swing` is the peak-to-peak differential latch output. `qp midpoint` averages the maximum and minimum of `v(qp)` over 2–3 ns. The pair's common mode requires simultaneous samples of `qp` and `qn`. `Idd` is the converter's own supply current (through `Vddc`), averaged over 2-3 ns. An n/a timing has no valid edge delay.

| corner | q swing (V) | qp midpoint (V) | out hi (V) | out lo (V) | tpd LH (ps) | tpd HL (ps) | hold->90 % LH (ps) | hold->10 % HL (ps) | tr / tf (ps) | high / low (ps) | Idd (mA) | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ff_bcs/1.080V/-40C | 0.37 | 0.994 | 1.100 | -0.025 | 119.2 | 114.7 | 75.5 | 55.0 | 91.1 / 49.2 | 193.8 / 206.2 | 1.139 | ok |
| ff_bcs/1.080V/125C | 0.54 | 0.927 | 1.082 | -0.039 | 53.4 | 129.3 | 17.4 | 70.2 | -321.6 / 46.2 | 275.5 / 124.4 | 1.309 | ok |
| ff_bcs/1.080V/27C | 0.44 | 0.969 | 1.095 | -0.031 | 81.2 | 119.2 | 41.3 | 57.2 | 86.2 / 45.4 | 237.9 / 162.1 | 1.219 | ok |
| ff_bcs/1.200V/-40C | 0.62 | 1.021 | 1.209 | -0.043 | 45.1 | 108.9 | 5.4 | 51.3 | -340.5 / 35.0 | 261.4 / 138.6 | 1.374 | ok |
| ff_bcs/1.200V/125C | 0.74 | 0.962 | 1.194 | -0.053 | 32.6 | 120.2 | -8.0 | 61.8 | -339.2 / 39.7 | 285.9 / 114.1 | 1.471 | ok |
| ff_bcs/1.200V/27C | 0.67 | 0.995 | 1.204 | -0.048 | 41.5 | 115.3 | -0.8 | 54.0 | -339.0 / 35.5 | 272.0 / 128.0 | 1.411 | ok |
| ff_bcs/1.320V/-40C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| ff_bcs/1.320V/125C | 0.91 | 1.002 | 1.309 | -0.060 | 20.7 | 113.2 | -21.2 | 56.5 | -348.8 / 36.0 | 290.8 / 109.2 | 1.630 | ok |
| ff_bcs/1.320V/27C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| fs_typ/1.080V/-40C | 0.32 | 1.008 | 0.861 | -0.026 | 162.9 | 107.4 | n/a | 53.4 | n/a / n/a | 143.0 / 256.9 | 1.083 | LH edge stops at 0.861 V, under 90 % of vdd |
| fs_typ/1.080V/125C | 0.45 | 0.951 | 1.074 | -0.038 | 91.4 | 138.3 | 71.8 | 83.0 | 120.1 / 52.9 | 246.8 / 153.2 | 1.319 | ok |
| fs_typ/1.080V/27C | 0.37 | 0.987 | 1.065 | -0.034 | 128.3 | 124.0 | 103.7 | 65.2 | 124.8 / 54.8 | 195.4 / 204.6 | 1.207 | hold edge to 90 % LH 103.7 ps > 100 ps |
| fs_typ/1.200V/-40C | 0.53 | 1.049 | 1.211 | -0.044 | 76.4 | 113.6 | 49.2 | 56.3 | 90.5 / 37.0 | 235.4 / 164.6 | 1.373 | ok |
| fs_typ/1.200V/125C | 0.62 | 0.997 | 1.191 | -0.054 | 60.0 | 128.9 | 38.1 | 71.9 | -302.1 / 44.3 | 267.8 / 132.1 | 1.480 | ok |
| fs_typ/1.200V/27C | 0.57 | 1.027 | 1.205 | -0.050 | 71.6 | 121.3 | 43.8 | 60.9 | 94.7 / 38.3 | 248.6 / 151.3 | 1.416 | ok |
| fs_typ/1.320V/-40C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| fs_typ/1.320V/125C | 0.77 | 1.047 | 1.300 | -0.062 | 43.8 | 121.7 | 18.0 | 64.7 | -316.7 / 39.3 | 276.5 / 123.5 | 1.631 | ok |
| fs_typ/1.320V/27C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| sf_typ/1.080V/-40C | 0.32 | 1.008 | 1.083 | -0.029 | 138.5 | 127.8 | 106.1 | 74.8 | 100.7 / 52.5 | 187.8 / 212.2 | 1.102 | hold edge to 90 % LH 106.1 ps > 100 ps |
| sf_typ/1.080V/125C | 0.45 | 0.951 | 1.087 | -0.019 | 61.7 | 148.6 | 32.2 | 97.0 | -308.8 / 58.8 | 286.9 / 113.1 | 1.305 | ok |
| sf_typ/1.080V/27C | 0.37 | 0.986 | 1.098 | -0.034 | 104.0 | 135.0 | 65.9 | 79.1 | 102.0 / 52.7 | 230.7 / 169.2 | 1.203 | ok |
| sf_typ/1.200V/-40C | 0.53 | 1.049 | 1.222 | -0.045 | 58.5 | 120.0 | 24.1 | 64.7 | 72.4 / 40.8 | 259.8 / 140.2 | 1.364 | ok |
| sf_typ/1.200V/125C | 0.62 | 0.997 | 1.206 | -0.046 | 41.4 | 136.7 | 4.2 | 82.2 | -330.1 / 48.8 | 294.4 / 105.6 | 1.461 | ok |
| sf_typ/1.200V/27C | 0.57 | 1.027 | 1.225 | -0.049 | 52.6 | 128.0 | 15.4 | 69.7 | -327.3 / 42.3 | 274.3 / 125.6 | 1.404 | ok |
| sf_typ/1.320V/-40C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| sf_typ/1.320V/125C | 0.77 | 1.047 | 1.324 | -0.055 | 29.6 | 128.2 | -10.4 | 73.1 | -340.9 / 43.0 | 297.3 / 102.7 | 1.605 | ok |
| sf_typ/1.320V/27C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| ss_wcs/1.080V/-40C | 0.26 | 1.020 | 0.507 | -0.031 | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | 1.011 | no high level: out hi 0.507 V < vdd/2; raw 10 % crossing 57.2 ps without a valid high level |
| ss_wcs/1.080V/125C | 0.37 | 0.972 | 1.075 | 0.108 | 92.8 | 164.9 | 91.4 | n/a | n/a / n/a | 272.3 / 127.6 | 1.310 | HL timing unavailable |
| ss_wcs/1.080V/27C | 0.31 | 1.002 | 0.873 | -0.040 | 162.1 | 132.7 | n/a | 83.4 | n/a / n/a | 170.3 / 229.6 | 1.172 | LH edge stops at 0.873 V, under 90 % of vdd |
| ss_wcs/1.200V/-40C | 0.45 | 1.075 | 1.227 | -0.050 | 100.0 | 127.1 | 77.9 | 72.7 | 109.9 / 45.0 | 226.0 / 173.9 | 1.366 | ok |
| ss_wcs/1.200V/125C | 0.51 | 1.032 | 1.202 | -0.023 | 72.1 | 151.9 | 56.1 | 101.8 | -285.4 / 59.1 | 279.5 / 120.4 | 1.485 | hold edge to 10 % HL 101.8 ps > 100 ps |
| ss_wcs/1.200V/27C | 0.47 | 1.060 | 1.225 | -0.052 | 91.4 | 137.8 | 70.1 | 81.9 | 114.4 / 48.3 | 246.1 / 153.9 | 1.419 | ok |
| ss_wcs/1.320V/-40C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| ss_wcs/1.320V/125C | 0.63 | 1.088 | 1.317 | -0.049 | 56.0 | 142.5 | 33.3 | 89.8 | -304.0 / 51.9 | 286.2 / 113.8 | 1.631 | ok |
| ss_wcs/1.320V/27C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| tt_typ/1.080V/-40C | 0.32 | 1.008 | 1.014 | -0.028 | 149.4 | 119.9 | 123.8 | 65.7 | 96.7 / 76.9 | 169.0 / 231.0 | 1.097 | hold edge to 90 % LH 123.8 ps > 100 ps |
| tt_typ/1.080V/125C | 0.45 | 0.951 | 1.084 | -0.032 | 74.5 | 143.3 | 50.1 | 89.7 | 103.9 / 55.3 | 268.7 / 131.3 | 1.312 | ok |
| tt_typ/1.080V/27C | 0.37 | 0.987 | 1.092 | -0.035 | 115.4 | 129.9 | 82.6 | 72.3 | 112.1 / 51.0 | 214.2 / 185.8 | 1.206 | ok |
| tt_typ/1.200V/-40C | 0.53 | 1.049 | 1.212 | -0.045 | 66.5 | 116.9 | 35.6 | 60.5 | 80.6 / 38.8 | 248.6 / 151.3 | 1.369 | ok |
| tt_typ/1.200V/125C | 0.62 | 0.997 | 1.197 | -0.051 | 49.5 | 132.6 | 19.9 | 76.7 | -317.1 / 46.2 | 282.2 / 117.8 | 1.470 | ok |
| tt_typ/1.200V/27C | 0.57 | 1.027 | 1.216 | -0.049 | 60.8 | 124.6 | 28.6 | 65.2 | -317.0 / 40.1 | 262.7 / 137.3 | 1.410 | ok |
| tt_typ/1.320V/-40C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |
| tt_typ/1.320V/125C | 0.77 | 1.047 | 1.313 | -0.059 | 35.8 | 124.8 | 2.9 | 68.6 | -329.6 / 40.9 | 287.6 / 112.4 | 1.618 | ok |
| tt_typ/1.320V/27C | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a / n/a | n/a / n/a | n/a | error (see diagnostics below) |

## Reading the grid

- Corners where `d0` never rose above vdd/2 in the window (the converter did not switch high): **1** -- ss_wcs/1.080V/-40C.
- Corners where `d0` crossed vdd/2 but the LH edge stopped under 90 % of vdd: **2** -- fs_typ/1.080V/-40C, ss_wcs/1.080V/27C.
- Corners whose HL edge never came down to 10 % of vdd: **0**.
- Corners over the 100 ps first-look limit, hold edge to 90 % LH: **3** -- fs_typ/1.080V/27C, sf_typ/1.080V/-40C, tt_typ/1.080V/-40C.
- Corners over the 100 ps first-look limit, hold edge to 10 % HL: **1** -- ss_wcs/1.200V/125C.
- Corners inside both first-look limits with full levels: **27 of 34 graded corners** -- ff_bcs/1.080V/-40C, ff_bcs/1.080V/125C, ff_bcs/1.080V/27C, ff_bcs/1.200V/-40C, ff_bcs/1.200V/125C, ff_bcs/1.200V/27C, ff_bcs/1.320V/125C, fs_typ/1.080V/125C, fs_typ/1.200V/-40C, fs_typ/1.200V/125C, fs_typ/1.200V/27C, fs_typ/1.320V/125C, sf_typ/1.080V/125C, sf_typ/1.080V/27C, sf_typ/1.200V/-40C, sf_typ/1.200V/125C, sf_typ/1.200V/27C, sf_typ/1.320V/125C, ss_wcs/1.200V/-40C, ss_wcs/1.200V/27C, ss_wcs/1.320V/125C, tt_typ/1.080V/125C, tt_typ/1.080V/27C, tt_typ/1.200V/-40C, tt_typ/1.200V/125C, tt_typ/1.200V/27C, tt_typ/1.320V/125C.
- Hold edge to 90 % LH, over the 32 corners that reached it: -21.2 ps (ff_bcs/1.320V/125C) to 123.8 ps (tt_typ/1.080V/-40C).
- Hold edge to 10 % HL, over the 33 corners with a valid high level and falling delay: 51.3 ps (ff_bcs/1.200V/-40C) to 101.8 ps (ss_wcs/1.200V/125C).
- At 1.08 V: 8 of 15 corners inside both first-look limits (14 graded).
- At 1.20 V: 14 of 15 corners inside both first-look limits (15 graded).
- At 1.32 V: 5 of 15 corners inside both first-look limits (5 graded).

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
- fs_typ/1.080V/-40C: fail -- LH edge stops at 0.861 V, under 90 % of vdd
- fs_typ/1.080V/27C: fail -- hold edge to 90 % LH 103.7 ps > 100 ps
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
- sf_typ/1.080V/-40C: fail -- hold edge to 90 % LH 106.1 ps > 100 ps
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
- ss_wcs/1.080V/-40C: fail -- no high level: out hi 0.507 V < vdd/2; raw 10 % crossing 57.2 ps without a valid high level
- ss_wcs/1.080V/27C: fail -- LH edge stops at 0.873 V, under 90 % of vdd
- ss_wcs/1.200V/125C: fail -- hold edge to 10 % HL 101.8 ps > 100 ps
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
- tt_typ/1.080V/-40C: fail -- hold edge to 90 % LH 123.8 ps > 100 ps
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
- 17 of 45 corners are graded other than `pass`; the per-corner cause is the `verdict` column above. Corners graded `pass`: ff_bcs/1.080V/-40C, ff_bcs/1.080V/125C, ff_bcs/1.080V/27C, ff_bcs/1.200V/-40C, ff_bcs/1.200V/125C, ff_bcs/1.200V/27C, ff_bcs/1.320V/125C, fs_typ/1.080V/125C, fs_typ/1.200V/-40C, fs_typ/1.200V/125C, fs_typ/1.200V/27C, fs_typ/1.320V/125C, sf_typ/1.080V/125C, sf_typ/1.080V/27C, sf_typ/1.200V/-40C, sf_typ/1.200V/125C, sf_typ/1.200V/27C, sf_typ/1.320V/125C, ss_wcs/1.080V/125C, ss_wcs/1.200V/-40C, ss_wcs/1.200V/27C, ss_wcs/1.320V/125C, tt_typ/1.080V/125C, tt_typ/1.080V/27C, tt_typ/1.200V/-40C, tt_typ/1.200V/125C, tt_typ/1.200V/27C, tt_typ/1.320V/125C.

## What this record does not establish

- Post-layout timing. The [archived RX layout checks](../../../../layout/analog/rx/records/2026-11-23-9f3e17c/record.md) apply to the reference circuit in that record. The timing bench uses schematic netlists without extracted parasitics, a wire or supply network model, or supply isolation.
- The bench assumes a 20 fF output load. The deserializer that follows `d0`, `d180`, `e90`, `e270` is not implemented, so its input capacitance, its setup time and the valid window it needs are unknown.
- A pass against a requirement. The converter has none; the limits here are first-look bounds, and a corner inside them is not evidence that the converter meets R2 or any other row.
- The latch's own limits. Where the latch does not regenerate enough swing (`latch_regen`, record 20261114-050716-eb34d10: six 1.080 V corners under 0.25 V peak |q|) the converter sees that swing; `q swing` shows it per corner so the cause stays visible.
- Mismatch, Monte Carlo, sampler offset, noise, jitter or data patterns other than 1010 per wire.
