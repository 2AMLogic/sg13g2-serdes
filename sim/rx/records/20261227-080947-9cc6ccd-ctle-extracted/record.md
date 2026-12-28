# Extracted CTLE AC response against the schematic

**Simulated, never measured; not a signoff.** R10 is a PROPOSED row of `spec/target-spec.md` (issue #2, not ratified), graded here with the F4 rules of `sim/bench/make_record_f4.py`. This record puts the drawn devices and extracted connectivity of the routed `ctle` leaf into the F4 CTLE AC bench and compares the result with the schematic record [`20261227-021607-0f02c15-ctle`](../20261227-021607-0f02c15-ctle/record.md), which it leaves unchanged.

**The change is material.** At 27 °C the two responses agree within 0.71 dB and 6.3° at every code and frequency. At −40 °C and 125 °C the peaking moves by -3.02 to +2.29 dB, 8 corners change their R10 outcome, each on the code-0 peaking limit only (1.05 to 1.57 dB), and the CTLE-contributes verdict of the composed response changes at 7 corners. Section [Materiality](#materiality) states the criteria.

## Source, extractor and simulator input

- Leaf: `layout/analog/rx/records/2026-12-27-t021607-0f02c15/ctle.gds`, SHA-256 `b88b82d71c0e186e2b0a12cb04b62f6420e2438245d12eb04f3edcb11555dbc4` (the `0f02c15` layout of PR #486).
- Extractor: IHP-Open-PDK v0.3.0 `run_lvs.py --layout ctle.gds --topcell ctle --net_only --no_simplify`, KLayout 0.30.12; `run_lvs.py` SHA-256 `1962fea8dcd8a96b7b353760f153cd734b7491e20b0d3acf6a45f5711915499b`, deck `sg13g2.lvs` `e01bcb1ec5858e8069bade8f7fd7ec28c1026fc2fd0590e8f611d3398a5bbbd7`. Raw extraction [ctle_extracted.cir](ctle_extracted.cir) `957f60862a97dcf45cd34afbebb26ca3cc6a0889dfbbab484932b6efb2d9129d`, whose `.SUBCKT ctle` has an empty port list; runner log [run_lvs.log](run_lvs.log). The original log was omitted from the commit. This log comes from a repeat extraction of the same GDS with the pinned runner and deck. Only the timestamp in the raw netlist header differed.
- Interconnect parasitics: None extracted (--net_only extracts devices and connectivity only): no interconnect resistance or capacitance is extracted or added. The drawn `rsil` and `rppd` subcircuits carry their own end resistance and substrate capacitance (`rz`, `ca`, `cp` of `r3_cmc`), which the schematic's ideal resistors do not; the HBT and MIM cards are the schematic's models.
- Simulator adapter [ctle_extracted.spice](ctle_extracted.spice) `393593e2e7ce00c6606cebc34b85c5833db0ef8a9b8bb6caddbaab10426d1127`: `Q$n -> XQn, R$n -> XRn, C$n -> XCn: subcircuit calls of the pinned ngspice models; nodes and parameters unchanged`.
- Deck [f4_ctle_ac_extracted.sp](f4_ctle_ac_extracted.sp) `e1e694bcc5a8e34c1dc6cc7998616bd9423b75dbe528de0a7866fa42d6fafa3e`: `sim/bench/f4_ctle_ac.sp` with `.include ../../design/rx/netlists/ctle.spice -> .include ctle_extracted.spice`; excitation, bias, controls, load and frequency samples are the dense bench's.
- Request [f4_ctle_ac_extracted.request.json](f4_ctle_ac_extracted.request.json) `2cdfa9dead86b05343a430f7a91323eac8a615f2ee9ec291d40f492fbbe8ec34`: `sim/bench/f4_ctle_ac_dense.request.json` with netlist renamed; cornerRES.lib section res_typ/bcs/wcs ganged to hbt_typ/bcs/wcs; options.osdi_preload r3_cmc.osdi.
- Model sections added for the extracted devices: `cornerRES.lib` `res_typ`/`res_bcs`/`res_wcs` ganged to `hbt_typ`/`hbt_bcs`/`hbt_wcs` as `spec/target-spec.md` proposes (SHA-256 `2c18502104146804444a567abfe7d00520752bf75426809f9d79f40198fe9c1e`), and the `r3_cmc.osdi` preload the resistor models need (`4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350`). The HBT, CAP and DIO sections are the dense request's.
- Run: `klt sim --backend batch --wait-for-capacity 600`, klt 0.10.0 job `klt-sim-e9f4c636b4f6` on runner klt 0.10.0, ngspice 47. Status **pass**: 27 of 27 corners pass, 0 fail, 0 error; 9 info diagnostics (dc_homotopy_recovery). Report: [f4_ctle_ac_extracted.report.json](f4_ctle_ac_extracted.report.json).

## Device accounting

The adapter accounts for every card: 13 ports bound to the schematic's port order (`inp`, `inn`, `vcm`, `vdd`, `vss`, `c0`, `c0b`, `c1`, `c1b`, `c2`, `c2b`, `outp`, `outn`), 31 nets (18 internal), 22 HBT terminal groups with 60 unit fingers against the 22 schematic HBTs and their `Nx`, 14 resistors and 2 MIMs. The foundry reports one `Nx=1` card per drawn finger, so a schematic `Nx=n` instance appears as `n` parallel unit devices.

| HBT | C / B / E / substrate | schematic Nx | extracted fingers | cards |
|---|---|---:|---:|---|
| XQ1 | outn / inp / e1 / vss | 2 | 2 | XQ1, XQ2 |
| XQ2 | outp / inn / e2 / vss | 2 | 2 | XQ3, XQ4 |
| XQfa | outn / hpp / efa / vss | 7 | 7 | XQ5, XQ6… |
| XQfb | outp / hpn / efb / vss | 7 | 7 | XQ12, XQ13… |
| XQa0 | ca0 / hpp / ea0 / vss | 1 | 1 | XQ19 |
| XQb0 | cb0 / hpn / eb0 / vss | 1 | 1 | XQ21 |
| XSpa0 | outn / c0 / ca0 / vss | 1 | 1 | XQ20 |
| XSna0 | outp / c0b / ca0 / vss | 1 | 1 | XQ22 |
| XSpb0 | outp / c0 / cb0 / vss | 1 | 1 | XQ23 |
| XSnb0 | outn / c0b / cb0 / vss | 1 | 1 | XQ24 |
| XQa1 | ca1 / hpp / ea1 / vss | 2 | 2 | XQ25, XQ26 |
| XQb1 | cb1 / hpn / eb1 / vss | 2 | 2 | XQ27, XQ28 |
| XSpa1 | outn / c1 / ca1 / vss | 2 | 2 | XQ29, XQ30 |
| XSna1 | outp / c1b / ca1 / vss | 2 | 2 | XQ33, XQ34 |
| XSpb1 | outp / c1 / cb1 / vss | 2 | 2 | XQ31, XQ32 |
| XSnb1 | outn / c1b / cb1 / vss | 2 | 2 | XQ35, XQ36 |
| XQa2 | ca2 / hpp / ea2 / vss | 4 | 4 | XQ37, XQ38… |
| XQb2 | cb2 / hpn / eb2 / vss | 4 | 4 | XQ41, XQ42… |
| XSpa2 | outn / c2 / ca2 / vss | 4 | 4 | XQ45, XQ46… |
| XSna2 | outp / c2b / ca2 / vss | 4 | 4 | XQ53, XQ54… |
| XSpb2 | outp / c2 / cb2 / vss | 4 | 4 | XQ49, XQ50… |
| XSnb2 | outn / c2b / cb2 / vss | 4 | 4 | XQ57, XQ58… |

| Resistor | nets | schematic (Ω) | model | w × l | extracted |
|---|---|---:|---|---|---|
| Rt1a | e1 – vss | 300 | rppd | 1u × 0.895u | XR69 |
| Rt1b | e2 – vss | 300 | rppd | 1u × 0.895u | XR70 |
| RLa | vdd – outn | 60 | rsil | 0.5u × 3.12u | XR61 |
| RLb | vdd – outp | 60 | rsil | 0.5u × 3.12u | XR62 |
| Rca | hpp – vcm | 450 | rppd | 1u × 1.48u | XR67 |
| Rcb | hpn – vcm | 450 | rppd | 1u × 1.48u | XR68 |
| Rfa | efa – vss | 62.86 | rsil | 0.5u × 3.33u | XR63 |
| Rfb | efb – vss | 62.86 | rsil | 0.5u × 3.33u | XR64 |
| Ra0 | ea0 – vss | 440 | rppd | 1u × 1.44u | XR71 |
| Rb0 | eb0 – vss | 440 | rppd | 1u × 1.44u | XR72 |
| Ra1 | ea1 – vss | 220 | rppd | 1u × 0.585u | XR73 |
| Rb1 | eb1 – vss | 220 | rppd | 1u × 0.585u | XR74 |
| Ra2 | ea2 – vss | 110 | rsil | 0.5u × 6.835u | XR65 |
| Rb2 | eb2 – vss | 110 | rsil | 0.5u × 6.835u | XR66 |

| MIM | nets | model | w × l | extracted |
|---|---|---|---|---|
| XCca | inp – hpp | cap_cmim | 8u × 8u | XC75 |
| XCcb | inn – hpn | cap_cmim | 8u × 8u | XC76 |

Every resistor substrate is `vss`. [extraction.json](extraction.json) carries the census and every hash.

## R10 grades

- R10 on the schematic verdict: **27 of 27 graded corners** meet the grade.
- R10 on the extracted cell verdict: **19 of 27 graded corners** meet the grade.

Outcome changes: 8 corner(s): hbt_typ/1.080V/-40C, hbt_typ/1.200V/-40C, hbt_typ/1.320V/-40C, hbt_bcs/1.200V/-40C, hbt_bcs/1.320V/-40C, hbt_wcs/1.080V/-40C, hbt_wcs/1.200V/-40C, hbt_wcs/1.320V/-40C. Each cell below is the extracted peaking minus the schematic peaking at that code (dB), from the 0.1 and 5 GHz `vdb` measurements the rule reads.

| corner | c0 | c1 | c2 | c3 | c4 | c5 | c6 | c7 | schematic grade | extracted grade |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| hbt_typ/1.080V/-40C | +1.624 | +0.986 | +0.675 | +0.543 | +1.407 | +1.203 | +1.035 | +0.923 | ok | c0 1.05 dB > 1.0 |
| hbt_typ/1.080V/27C | -0.013 | -0.026 | -0.037 | -0.038 | -0.035 | -0.036 | -0.039 | -0.039 | ok | ok |
| hbt_typ/1.080V/125C | -2.612 | -1.563 | -1.098 | -0.930 | -2.286 | -1.936 | -1.662 | -1.496 | ok | ok |
| hbt_typ/1.200V/-40C | +2.205 | +1.338 | +0.928 | +0.752 | +1.850 | +1.583 | +1.369 | +1.224 | ok | c0 1.46 dB > 1.0 |
| hbt_typ/1.200V/27C | -0.003 | -0.016 | -0.027 | -0.029 | -0.024 | -0.026 | -0.029 | -0.029 | ok | ok |
| hbt_typ/1.200V/125C | -2.657 | -1.627 | -1.158 | -0.993 | -2.373 | -2.020 | -1.745 | -1.581 | ok | ok |
| hbt_typ/1.320V/-40C | +2.272 | +1.393 | +0.970 | +0.790 | +1.914 | +1.640 | +1.422 | +1.274 | ok | c0 1.57 dB > 1.0 |
| hbt_typ/1.320V/27C | +0.005 | -0.010 | -0.021 | -0.023 | -0.018 | -0.020 | -0.023 | -0.024 | ok | ok |
| hbt_typ/1.320V/125C | -2.774 | -1.832 | -1.397 | -1.269 | -2.640 | -2.345 | -2.145 | -2.069 | ok | ok |
| hbt_bcs/1.080V/-40C | +1.618 | +0.935 | +0.554 | +0.432 | +1.542 | +1.318 | +1.116 | +1.002 | ok | ok |
| hbt_bcs/1.080V/27C | +0.034 | -0.071 | -0.173 | -0.159 | +0.091 | +0.066 | +0.020 | +0.018 | ok | ok |
| hbt_bcs/1.080V/125C | -2.309 | -1.532 | -1.187 | -1.010 | -2.148 | -1.834 | -1.613 | -1.451 | ok | ok |
| hbt_bcs/1.200V/-40C | +2.145 | +1.272 | +0.782 | +0.624 | +2.017 | +1.731 | +1.479 | +1.333 | ok | c0 1.45 dB > 1.0 |
| hbt_bcs/1.200V/27C | +0.065 | -0.058 | -0.169 | -0.153 | +0.114 | +0.086 | +0.038 | +0.035 | ok | ok |
| hbt_bcs/1.200V/125C | -2.301 | -1.575 | -1.237 | -1.065 | -2.223 | -1.908 | -1.689 | -1.530 | ok | ok |
| hbt_bcs/1.320V/-40C | +2.200 | +1.319 | +0.816 | +0.656 | +2.083 | +1.790 | +1.533 | +1.385 | ok | c0 1.56 dB > 1.0 |
| hbt_bcs/1.320V/27C | +0.078 | -0.051 | -0.164 | -0.148 | +0.123 | +0.095 | +0.046 | +0.044 | ok | ok |
| hbt_bcs/1.320V/125C | -2.492 | -1.795 | -1.484 | -1.353 | -2.511 | -2.267 | -2.137 | -2.087 | ok | ok |
| hbt_wcs/1.080V/-40C | +1.609 | +0.993 | +0.725 | +0.577 | +1.227 | +1.037 | +0.893 | +0.778 | ok | c0 1.47 dB > 1.0 |
| hbt_wcs/1.080V/27C | -0.032 | -0.028 | +0.024 | +0.004 | -0.190 | -0.175 | -0.146 | -0.150 | ok | ok |
| hbt_wcs/1.080V/125C | -2.797 | -1.631 | -1.082 | -0.927 | -2.454 | -2.078 | -1.762 | -1.595 | ok | ok |
| hbt_wcs/1.200V/-40C | +2.211 | +1.342 | +0.996 | +0.801 | +1.657 | +1.402 | +1.215 | +1.066 | ok | c0 1.44 dB > 1.0 |
| hbt_wcs/1.200V/27C | -0.077 | -0.031 | +0.035 | +0.015 | -0.192 | -0.174 | -0.143 | -0.146 | ok | ok |
| hbt_wcs/1.200V/125C | -2.940 | -1.721 | -1.153 | -0.996 | -2.554 | -2.170 | -1.849 | -1.683 | ok | ok |
| hbt_wcs/1.320V/-40C | +2.286 | +1.402 | +1.046 | +0.845 | +1.722 | +1.460 | +1.269 | +1.117 | ok | c0 1.54 dB > 1.0 |
| hbt_wcs/1.320V/27C | -0.084 | -0.028 | +0.042 | +0.022 | -0.187 | -0.170 | -0.138 | -0.141 | ok | ok |
| hbt_wcs/1.320V/125C | -3.016 | -1.893 | -1.357 | -1.228 | -2.774 | -2.425 | -2.152 | -2.037 | ok | ok |

Failed or missing runs: none.

## Gain and phase differences

Extracted minus schematic over 8 codes at 27 corners on the 23 dense frequencies from 10 MHz to 15 GHz. The 0.1 and 5 GHz gains and the peaking are `vdb` differences; the extrema range over all codes and frequencies of the complex response. `20 log10|H|` agrees with `vdb` at the two R10 frequencies to within 8.0e-05 dB.

| corner | c0 Δ0.1 GHz | c0 Δ5 GHz | c0 Δpeaking | c7 Δ0.1 GHz | c7 Δ5 GHz | c7 Δpeaking | max |Δgain| dB (code, GHz) | max |Δphase| ° (code, GHz) |
|---|---:|---:|---:|---:|---:|---:|---|---|
| hbt_typ/1.080V/-40C | -2.047 | -0.423 | +1.624 | -1.971 | -1.048 | +0.923 | 2.047 (c0, 0.1) | 6.785 (c0, 2.5) |
| hbt_typ/1.080V/27C | +0.006 | -0.006 | -0.013 | +0.005 | -0.034 | -0.039 | 0.178 (c4, 15) | 1.960 (c6, 15) |
| hbt_typ/1.080V/125C | +2.371 | -0.240 | -2.612 | +2.287 | +0.791 | -1.496 | 2.382 (c0, 0.03) | 12.393 (c0, 3) |
| hbt_typ/1.200V/-40C | -2.055 | +0.150 | +2.205 | -1.945 | -0.721 | +1.224 | 2.055 (c0, 0.1) | 9.161 (c0, 2.5) |
| hbt_typ/1.200V/27C | +0.006 | +0.003 | -0.003 | +0.004 | -0.025 | -0.029 | 0.160 (c3, 15) | 1.791 (c4, 15) |
| hbt_typ/1.200V/125C | +2.370 | -0.287 | -2.657 | +2.283 | +0.702 | -1.581 | 2.373 (c3, 0.01) | 13.456 (c0, 3.5) |
| hbt_typ/1.320V/-40C | -2.058 | +0.214 | +2.272 | -1.944 | -0.670 | +1.274 | 2.058 (c0, 0.1) | 9.613 (c0, 2.5) |
| hbt_typ/1.320V/27C | +0.003 | +0.009 | +0.005 | +0.002 | -0.021 | -0.024 | 0.159 (c2, 15) | 1.722 (c4, 15) |
| hbt_typ/1.320V/125C | +2.257 | -0.517 | -2.774 | +2.167 | +0.099 | -2.069 | 2.257 (c0, 0.1) | 15.457 (c0, 4.5) |
| hbt_bcs/1.080V/-40C | -2.419 | -0.801 | +1.618 | -2.397 | -1.394 | +1.002 | 2.459 (c3, 0.7) | 9.927 (c5, 15) |
| hbt_bcs/1.080V/27C | -0.279 | -0.245 | +0.034 | -0.317 | -0.299 | +0.018 | 0.709 (c7, 1) | 2.551 (c5, 15) |
| hbt_bcs/1.080V/125C | +2.127 | -0.182 | -2.309 | +2.025 | +0.574 | -1.451 | 2.136 (c0, 0.03) | 11.879 (c0, 3.5) |
| hbt_bcs/1.200V/-40C | -2.325 | -0.180 | +2.145 | -2.277 | -0.944 | +1.333 | 2.329 (c3, 0.1) | 10.177 (c0, 3) |
| hbt_bcs/1.200V/27C | -0.247 | -0.182 | +0.065 | -0.284 | -0.249 | +0.035 | 0.677 (c3, 1.5) | 2.548 (c5, 15) |
| hbt_bcs/1.200V/125C | +2.139 | -0.161 | -2.301 | +2.036 | +0.506 | -1.530 | 2.139 (c0, 0.1) | 12.630 (c0, 4) |
| hbt_bcs/1.320V/-40C | -2.316 | -0.116 | +2.200 | -2.263 | -0.879 | +1.385 | 2.319 (c3, 0.1) | 10.738 (c0, 3.5) |
| hbt_bcs/1.320V/27C | -0.240 | -0.163 | +0.078 | -0.277 | -0.234 | +0.044 | 0.669 (c3, 1.5) | 2.558 (c5, 15) |
| hbt_bcs/1.320V/125C | +1.994 | -0.499 | -2.492 | +1.886 | -0.201 | -2.087 | 2.130 (c0, 15) | 14.289 (c0, 4.5) |
| hbt_wcs/1.080V/-40C | -1.683 | -0.074 | +1.609 | -1.534 | -0.756 | +0.778 | 1.683 (c0, 0.1) | 6.283 (c0, 2) |
| hbt_wcs/1.080V/27C | +0.273 | +0.241 | -0.032 | +0.326 | +0.176 | -0.150 | 0.676 (c7, 0.7) | 6.286 (c6, 15) |
| hbt_wcs/1.080V/125C | +2.595 | -0.203 | -2.797 | +2.544 | +0.949 | -1.595 | 2.611 (c3, 0.01) | 16.745 (c4, 15) |
| hbt_wcs/1.200V/-40C | -1.807 | +0.404 | +2.211 | -1.614 | -0.549 | +1.066 | 1.807 (c0, 0.1) | 8.356 (c0, 2) |
| hbt_wcs/1.200V/27C | +0.235 | +0.158 | -0.077 | +0.288 | +0.142 | -0.146 | 0.634 (c7, 0.7) | 5.872 (c6, 15) |
| hbt_wcs/1.200V/125C | +2.579 | -0.361 | -2.940 | +2.526 | +0.843 | -1.683 | 2.589 (c7, 0.01) | 16.827 (c4, 15) |
| hbt_wcs/1.320V/-40C | -1.824 | +0.463 | +2.286 | -1.626 | -0.510 | +1.117 | 1.824 (c0, 0.1) | 8.738 (c0, 2) |
| hbt_wcs/1.320V/27C | +0.224 | +0.140 | -0.084 | +0.276 | +0.135 | -0.141 | 0.626 (c7, 0.7) | 5.720 (c4, 15) |
| hbt_wcs/1.320V/125C | +2.511 | -0.506 | -3.016 | +2.457 | +0.420 | -2.037 | 2.515 (c3, 0.2) | 18.568 (c4, 15) |

Largest gain difference 2.611 dB at hbt_wcs/1.080V/125C code 3, 0.01 GHz; largest phase difference 18.568° at hbt_wcs/1.320V/125C code 4, 15 GHz. Over all corners and codes the 0.1 GHz gain moves -2.425 to +2.599 dB, the 5 GHz gain -1.992 to +1.673 dB and the peaking -3.016 to +2.286 dB. Per-code, per-frequency arrays are in [comparison.json](comparison.json).

The differences follow temperature, not process or supply. The `rsil` model carries a first-order temperature coefficient of 3100 ppm/°C that the schematic's ideal resistors do not; on its own resistance that is -2.01 dB at −40 °C and +2.32 dB at 125 °C. The simulated code-0 gain at 0.1 GHz moves -2.42 to -1.68 dB over the nine corners at −40 °C and +1.99 to +2.59 dB at 125 °C, against -0.28 to +0.27 dB at 27 °C, where the coefficient does not act and the two responses differ only by the drawn devices' own effects. The 60 Ω loads, the 62.86 Ω flat-pair returns and the 110 Ω code-2 returns are `rsil`; the 300 Ω input-pair returns, the 450 Ω bias returns and the 440 Ω and 220 Ω returns are `rppd` (170 ppm/°C). A colder `rsil` lowers the flat gain through the loads and raises the boost through the flat pair's return, so the peaking rises while the gain falls; a warmer one does the reverse.

## Materiality

The criteria were fixed before the sweep was run:

- Any change in a corner's R10 reasons or completeness is material (issue #484).
- Gain: material if the extracted-minus-schematic gain exceeds this in magnitude at any code and any of the 23 sweep frequencies (1.0 dB). R10's own tolerance (make_record_f4.R10_LOW_TOL_DB), applied over the whole sweep rather than at its two frequencies; 1.0 dB is 12.2% of the complex response.
- Phase: material if the extracted-minus-schematic phase exceeds this in magnitude at any code and any of the 23 sweep frequencies (5.0°). 5° is 8.7% of the complex response at any frequency (2 sin 2.5°), below the 12.2% the gain tolerance allows; at Nyquist it is 2.8 ps, under the 3.125 ps sample step of the F4 single-bit record.
- the CH-A composition is published for both responses whatever the verdict, so the link-level effect of a change the criteria call immaterial is on record.

**Verdict: material.** R10 outcome changed at 8 corner(s); Gain difference 2.611 dB exceeds 1.0 at hbt_wcs/1.080V/125C code 3; Phase difference 18.568 ° exceeds 5.0 at hbt_wcs/1.320V/125C code 4.

## Composed CH-A response

Both CTLE responses composed with the same archived TX pulses ([`20261226-221150-5f06a9b-f4-ffe-ctle`](../../../bench/records/20261226-221150-5f06a9b-f4-ffe-ctle/record.md)) through CH-A by the F4 grader. The recomputed schematic grade matches `f4-grade.json` with exact input hashes and decisions. Replay allows an absolute difference of 1e-12 in floating-point values for CPU rounding. ISI is the sum of absolute off-cursor amplitudes over the main cursor; CTLE-0 ISI is the least ISI of any pair with CTLE code 0.

| corner | best pair (sch / ext) | residual ISI (sch / ext) | CTLE-0 ISI (sch / ext) | main cursor mV (sch / ext) |
|---|---|---:|---:|---:|
| hbt_typ/1.080V/-40C | FFE 0 / CTLE 1 / FFE 0 / CTLE 1 | 0.3776 / 0.3917 | 0.4203 / 0.4148 | 7.912 / 6.735 |
| hbt_typ/1.080V/27C | FFE 0 / CTLE 1 / FFE 0 / CTLE 1 | 0.3737 / 0.3763 | 0.4147 / 0.4170 | 12.991 / 12.981 |
| hbt_typ/1.080V/125C | FFE 0 / CTLE 1 / FFE 1 / CTLE 1 | 0.3779 / 0.3932 | 0.3993 / 0.4025 | 17.712 / 20.487 |
| hbt_typ/1.200V/-40C | FFE 0 / CTLE 1 / FFE 1 / CTLE 0 | 0.3814 / 0.3890 | 0.4007 / 0.3890 | 20.580 / 12.940 |
| hbt_typ/1.200V/27C | FFE 0 / CTLE 1 / FFE 0 / CTLE 1 | 0.3708 / 0.3686 | 0.4040 / 0.4045 | 23.740 / 23.739 |
| hbt_typ/1.200V/125C | FFE 0 / CTLE 1 / FFE 3 / CTLE 0 | 0.3763 / 0.4081 | 0.4053 / 0.4081 | 26.704 / 20.765 |
| hbt_typ/1.320V/-40C | FFE 0 / CTLE 1 / FFE 1 / CTLE 0 | 0.3870 / 0.3773 | 0.3943 / 0.3773 | 32.022 / 20.215 |
| hbt_typ/1.320V/27C | FFE 0 / CTLE 1 / FFE 0 / CTLE 1 | 0.3735 / 0.3712 | 0.4013 / 0.4007 | 34.267 / 34.274 |
| hbt_typ/1.320V/125C | FFE 0 / CTLE 1 / FFE 1 / CTLE 1 | 0.3836 / 0.4109 | 0.3957 / 0.4212 | 35.519 / 40.001 |
| hbt_bcs/1.080V/-40C | FFE 0 / CTLE 1 / FFE 0 / CTLE 1 | 0.3662 / 0.3954 | 0.4168 / 0.4081 | 9.006 / 7.240 |
| hbt_bcs/1.080V/27C | FFE 0 / CTLE 1 / FFE 0 / CTLE 1 | 0.3624 / 0.3580 | 0.4058 / 0.4030 | 14.448 / 13.822 |
| hbt_bcs/1.080V/125C | FFE 0 / CTLE 1 / FFE 1 / CTLE 1 | 0.3663 / 0.3930 | 0.3941 / 0.4082 | 19.717 / 22.136 |
| hbt_bcs/1.200V/-40C | FFE 0 / CTLE 1 / FFE 1 / CTLE 0 | 0.3611 / 0.3962 | 0.4001 / 0.3962 | 22.443 / 13.778 |
| hbt_bcs/1.200V/27C | FFE 0 / CTLE 1 / FFE 0 / CTLE 1 | 0.3547 / 0.3529 | 0.3968 / 0.3985 | 26.004 / 24.989 |
| hbt_bcs/1.200V/125C | FFE 0 / CTLE 1 / FFE 1 / CTLE 1 | 0.3656 / 0.3874 | 0.3928 / 0.4279 | 29.566 / 33.105 |
| hbt_bcs/1.320V/-40C | FFE 0 / CTLE 1 / FFE 1 / CTLE 0 | 0.3656 / 0.3869 | 0.3965 / 0.3869 | 34.699 / 21.410 |
| hbt_bcs/1.320V/27C | FFE 0 / CTLE 1 / FFE 0 / CTLE 1 | 0.3541 / 0.3553 | 0.3952 / 0.3956 | 37.414 / 35.998 |
| hbt_bcs/1.320V/125C | FFE 0 / CTLE 1 / FFE 1 / CTLE 1 | 0.3710 / 0.4068 | 0.3979 / 0.4207 | 39.195 / 42.715 |
| hbt_wcs/1.080V/-40C | FFE 0 / CTLE 1 / FFE 0 / CTLE 1 | 0.3793 / 0.4094 | 0.4109 / 0.4355 | 6.745 / 6.051 |
| hbt_wcs/1.080V/27C | FFE 0 / CTLE 1 / FFE 0 / CTLE 1 | 0.3845 / 0.4025 | 0.4214 / 0.4280 | 11.428 / 11.878 |
| hbt_wcs/1.080V/125C | FFE 0 / CTLE 1 / FFE 1 / CTLE 1 | 0.3888 / 0.3884 | 0.4036 / 0.4243 | 15.573 / 18.503 |
| hbt_wcs/1.200V/-40C | FFE 0 / CTLE 1 / FFE 1 / CTLE 0 | 0.3769 / 0.3864 | 0.4091 / 0.3864 | 18.723 / 12.020 |
| hbt_wcs/1.200V/27C | FFE 0 / CTLE 1 / FFE 0 / CTLE 1 | 0.3859 / 0.3955 | 0.4109 / 0.4181 | 21.422 / 22.179 |
| hbt_wcs/1.200V/125C | FFE 0 / CTLE 1 / FFE 1 / CTLE 1 | 0.3870 / 0.4093 | 0.4001 / 0.4268 | 23.734 / 27.999 |
| hbt_wcs/1.320V/-40C | FFE 0 / CTLE 1 / FFE 1 / CTLE 0 | 0.3798 / 0.3723 | 0.4016 / 0.3723 | 29.440 / 18.953 |
| hbt_wcs/1.320V/27C | FFE 0 / CTLE 1 / FFE 0 / CTLE 1 | 0.3895 / 0.3919 | 0.4069 / 0.4127 | 31.120 / 32.193 |
| hbt_wcs/1.320V/125C | FFE 0 / CTLE 1 / FFE 1 / CTLE 1 | 0.3899 / 0.4122 | 0.3973 / 0.4290 | 31.744 / 36.867 |

The CTLE-contributes verdict (the least-ISI pair uses a nonzero code and beats every CTLE-code-0 pair) is different at hbt_typ/1.200V/-40C, hbt_typ/1.200V/125C, hbt_typ/1.320V/-40C, hbt_bcs/1.200V/-40C, hbt_bcs/1.320V/-40C, hbt_wcs/1.200V/-40C, hbt_wcs/1.320V/-40C. Every corner with a composed response carries 32 pairs on both sides.

## Reproduction

At a revision carrying `sim/bench/extract_ctle.py`, source `scripts/env.sh` after provisioning the pinned PDK and OSDI models, then from the repository root:

```bash
out=$(mktemp -d)
.venv/bin/python -I sim/bench/extract_ctle.py --gds layout/analog/rx/records/2026-12-27-t021607-0f02c15/ctle.gds --out "$out"
(cd "$out" && klt sim --backend batch --wait-for-capacity 600 --format json \
    --report-out "$out/f4_ctle_ac_extracted.report.json" f4_ctle_ac_extracted.request.json 2> "$out/f4_ctle_ac_extracted.stderr.txt")
mv "$out/.klt/sim/batch-receipt.json" "$out/f4_ctle_ac_extracted.batch-receipt.json" && rmdir "$out/.klt/sim" "$out/.klt"
python3 -I sim/bench/compare_f4_extracted.py "$out"
```

`compare_f4_extracted.py` verifies an existing record instead of rewriting it, and [replay.py](replay.py) in this directory runs it on this record. The extraction step needs `PDK_ROOT`; the comparison replays from the archived files without it.
