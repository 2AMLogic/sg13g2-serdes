# Latch-driven converter sizing at 523dae8

At the request's 0.5 ps maximum transient step, the revised converter met both 100 ps bounds in 28 of 45 corners. A replay of the original nine-MOS circuit at the same step passed 2 of 45. The comparison uses the same latch, stimulus, 20 fF load and ganged process sections. These are schematic simulations. The [per-corner record](record.md) includes every failure and solver error.

| Supply | Original pass / fail / error | Revised pass / fail / error |
| --- | --- | --- |
| 1.08 V | 0 / 15 / 0 | 8 / 7 / 0 |
| 1.20 V | 0 / 15 / 0 | 15 / 0 / 0 |
| 1.32 V | 2 / 13 / 0 | 5 / 0 / 10 |

## Why the original circuit missed the high level

The table samples the original circuit (`7bc7860`) at the first rising zero of `v(qp)-v(qn)` after 2.25 ns, when the two inputs have the same voltage. All entries are volts. `VDS` and `VDSS` are the PSP103 operating-point outputs for the positive-input device Mn1. The last two columns give extrema over 2–3 ns at the input and output of the first inverter.

| Process / supply / temperature | qp = qn | drain x | drain y | tail | Mn1 VDS | Mn1 VDSS | y max | z min |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ss_wcs / 1.20 V / 27 °C | 1.151 | 0.404 | 0.304 | 0.280 | 0.124 | 0.285 | 0.960 | 0.562 |
| tt_typ / 1.20 V / 27 °C | 1.143 | 0.454 | 0.320 | 0.300 | 0.155 | 0.310 | 1.078 | 0.120 |
| ff_bcs / 1.32 V / 27 °C | 1.217 | 0.581 | 0.347 | 0.345 | 0.236 | 0.366 | 1.336 | −0.015 |

To repeat, run the bench at the indicated process, voltage and temperature with `tran 2p 3n 0 0.5p`. Save `all @n.xlvl.xmn1.nsg13_lv_nmos[vds] @n.xlvl.xmn1.nsg13_lv_nmos[vdss]` before the transient. Use `meas tran ... find <vector> when v(q)=0 rise=1 td=2.25n` for simultaneous samples, and `max v(xlvl.y)` and `min v(xlvl.z)` from 2 to 3 ns for extrema.

Mn1 operates below its saturation voltage at the crossing in both the failing slow corner and the passing fast corner. That observation alone cannot explain the failure. The slow corner has less drain headroom and the mirror output y drives z down to only 0.562 V. The final inverter then delivers at most 0.058 V to d0. At the fast corner z reaches ground, d0 reaches 1.340 V, and the rising and falling edges meet the bounds in 92.5 and 80.2 ps. At the typical corner the output reaches 1.197 V, but takes 165.5 and 107.2 ps. The original [archived batch record](../20261123-025944-cd608e7-mos/record.md) used the simulator's default maximum step and recorded 0.274 V at the slow corner. Its timestep Erratum also documents a marginal fast-corner grade.

A width-only trial kept the original connections, used 3 µm input devices, 6 µm mirrors, 1.2/1.5 µm and 8/4 µm inverter P/N widths, and retained the 2 µm tail. At ss_wcs / 1.20 V / 27 °C the output stayed between 1.161 and 1.218 V. Shifting the inverter trip point could rescue one rail while losing the other.

## Revised circuit and cost

A pair of single-emitter npn13G2 devices shares a 150 Ω emitter resistor. A 33 Ω supply resistor feeds matched 850 Ω collector loads. Increasing qp steers current into the positive-input collector and pulls it down, switching the single 8/5 µm CMOS inverter high. This removes the mirror and one inverter stage. The HBT bases load the latch. At the typical corner simulated differential latch swing falls from 0.670 to 0.571 V peak-to-peak.

- At tt_typ / 1.20 V / 27 °C the hold-to-90% and hold-to-10% delays fall to 35.9 and 57.8 ps. Average converter-only supply current rises from 0.444 to 1.449 mA (0.532 to 1.739 mW). Base drive drawn from the latch supply is outside this current measurement.
- At ss_wcs / 1.20 V / 27 °C d0 reaches 1.208 V and both edges pass at 80.0 and 72.4 ps. At ss_wcs / 1.20 V / 125 °C the edges take 67.9 and 90.8 ps. At ss_wcs / 1.08 V / 125 °C both edges miss, at 115.5 and 104.3 ps. At ss_wcs / 1.08 V / −40 °C the peak is only 0.420 V.
- At 1.32 V all five 125 °C corners passed. All ten cooler corners aborted with a timestep error. This includes both formerly passing fast corners. Additional 150 Ω and 470 Ω series resistors in each input base path also failed to recover those two corners in local probes.
- Three reported passes have a negative rising hold-to-90% time. The bench accepts a target crossing in the sample phase before the hold trigger. These are signed times relative to the clock edge, not negative input-to-output propagation delays.
- The sum of MOS gate W × L falls from 4.25 to 1.69 µm². The new cell also needs two HBTs and four resistors. Without a physical implementation their footprint, matching and interconnect area are unknown. The archived all-MOS layout cannot establish area, LVS or timing for this circuit.

Only the settled d0 data-eye stimulus was simulated. Physical resistor variation, post-layout parasitics, the real deserializer load and its valid window, noise, mismatch and edge-sampler operation remain open. The disposition of the CML-to-CMOS boundary belongs to [issue #253](https://github.com/2AMLogic/sg13g2-serdes/issues/253). The latch and clock buffer here are from `7bc7860`; the proposed latch change in [PR #268](https://github.com/2AMLogic/sg13g2-serdes/pull/268) would require a new simulation.

### Timestep and collector-voltage checks

Supplementary runs at tt_typ, ff_bcs and ss_wcs covered all three temperatures at 1.20 and 1.32 V. They changed the maximum timestep and added maxima of `v(xlvl.cp)` and `v(xlvl.cn)` over 0–3 ns. At ss_wcs / 1.20 V / 125 °C the falling delay changed from 90.8 ps (0.5 ps step) to 97.2 ps (0.25 ps) and 105.6 ps (0.125 ps), crossing the limit. At tt_typ / 1.20 V / 27 °C the two delays were 37.2 and 62.2 ps at 0.25 ps. The 0.125 ps run aborted. The 28 passes therefore describe the requested timestep only.

At ff_bcs / 1.32 V / 125 °C, cn peaked at 1.3252 V at 0.25 ps. This exceeds the proposed 1.32 V collector ceiling. The tighter run aborted. Collector stress across the grid and reverse base-emitter voltage remain unverified.

The [batch submission record](../20261211-034217-523dae8-mos/record.md) records the missing submit profile. The local run used the pinned klt and PDK with ngspice 47. Its ngspice launcher redirected anonymous temporary files to the worker scratch volume. The executable hash in the report identifies that launcher. The ngspice binary behind it had SHA-256 `ac0358a190b4e7349223b0d49eb2e090a5a832275146ff7fa679e878e9ad39eb`.
