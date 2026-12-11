# Converter sizing with a 68 Ω collector-supply resistor

This run grades the exported circuit at `3e290fe`. The [operating-point comparison and first sizing trial](../20261211-034212-523dae8-mos-local/sizing.md) document the original MOS circuit, the HBT alternative and the measured reason for increasing the collector-supply resistor from 33 to 68 Ω. The cell uses the same 150 Ω emitter degeneration, two 850 Ω loads and 8/5 µm CMOS output inverter. The latch-driven bench and 20 fF load are identical in both runs.

| Supply | Original pass / fail / error | Revised pass / fail / error |
| --- | --- | --- |
| 1.08 V | 0 / 15 / 0 | 9 / 6 / 0 |
| 1.20 V | 0 / 15 / 0 | 14 / 1 / 0 |
| 1.32 V | 2 / 13 / 0 | 5 / 0 / 10 |

At the requested 0.5 ps step, 28 of 45 simulated corners meet both limits, up from 2 of 45 on the original circuit at the same step. Seven failed. Ten aborted at initialization at 1.32 V, covering all five processes at −40 and 27 °C, including the two former passes. Four passing corners have rising 90% crossings before the hold edge. The request accepts these signed delays for the settled 1010 pattern. See the [full report](record.md).

At tt_typ / 1.20 V / 27 °C the two delays improve from 165.5/107.2 to 28.6/65.2 ps. The HBT bases reduce differential latch swing from 0.670 to 0.566 V peak-to-peak. Converter-only current through Vddc increases from 0.444 to 1.410 mA (0.532 to 1.692 mW). This excludes base drive from the latch. MOS gate area falls from 4.25 to 1.69 µm². Two single-emitter HBTs and four resistors require additional area that needs a layout to quantify.

At ss_wcs / 1.20 V / 27 °C the original d0 peak was 0.058 V. The revision reaches 1.225 V with delays of 70.1/81.9 ps. At 125 °C on that rail the falling delay is 101.8 ps. At ss_wcs / 1.08 V / −40 °C the output peaks at 0.507 V, below half supply.

The [supplementary runs](supplemental.csv) added two measurements, `max v(xlvl.cp)` and `max v(xlvl.cn)` over 0–3 ns, with the same circuit and models. At the 0.5 ps step the largest observed collector voltage among the 35 completed transients is 1.30224 V. At ff_bcs / 1.32 V / 125 °C the 0.25 ps run gives 1.29014 V, down from 1.32518 V with 33 Ω. The 0.125 ps run aborted there. The incomplete grid and unmeasured reverse base-emitter voltages leave R3 open.

At 0.25 ps the typical room-temperature edges are 30.0/69.6 ps. At ss_wcs / 1.20 V / 125 °C the falling delay is 107.6 ps, and at 0.125 ps the falling crossing is missing. The 0.125 ps solver also aborts at several previously passing corners. The 28 passes apply to the specified step only. The supplementary CSV leaves values blank where the solver or crossing yielded none.

The [batch submission](../20261211-035042-3e290fe-mos/record.md) stopped before upload because the worker lacks the `batch-runner-submit` profile. The local backend and executable are documented in the [first trial](../20261211-034212-523dae8-mos-local/sizing.md). The old layout covers the nine-MOS circuit. Post-layout behavior, the real deserializer load and valid window, resistor variation, mismatch, noise, jitter and the edge samplers remain unverified. The receiver boundary decision remains with [#253](https://github.com/2AMLogic/sg13g2-serdes/issues/253).

**Erratum (2026-12-11, PR #372).** In four of the 28 passing corners, `d0` crossed 90% of supply 0.8–21.2 ps before the hold edge. Those crossings show that the output reached the high level during sampling on the settled 1010 pattern. They cannot establish how long the latch takes to regenerate a newly captured bit after that edge.
