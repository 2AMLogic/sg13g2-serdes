# TX mux at 0.400 Vpp per clock input with MOS, HBT and resistor sections untied 20261231-063000-607c0c14-mux-unganged

**Simulated, not measured. Schematic only.** This answers EE-key finding F1 on PR #315. **The adopted 6 um mux misses the switching screen at five slow-MOS cold points with 20 ps edges, and at all nine with a sinusoid.** It supersedes the 45-corner pass of `../20261227-162959-0ad7e272-mux-w6-pvt/` as a statement about the interface; that record's 45 results are unchanged.

## Method
- Deck: `w6.sp` of the December 27 record. `trap.sp` is it byte for byte (sha256 `205c22fb...`). `sine.sp` changes only the two clock sources to `sin(0.6 +-0.2 5e9)`.
- Grid: 5 MOS x 3 HBT x 3 RES x 3 supply x 3 temperature = 405 units per waveform. **CAP stays tied to RES** (`res_bcs` with `cap_bcs`, and so on), so their effects are not separated. No DIO section (the mux has no diodes). No mismatch, Monte Carlo or extracted parasitics.
- Requests: `python3 -I make_requests.py <December 27 record dir> <outdir>`, with `<outdir>/trap` and `<outdir>/sine` existing. Both waveforms use the same request.
- Run: `klt sim w6.request.json --backend batch --wait-for-capacity 600`, client klt 0.10.0, fleet runner klt 0.10.9 (`runner_compatibility` `match`), ngspice-47. Jobs `klt-sim-2db0971bd91f` (trap) and `klt-sim-77590d83da4e` (sine). Both exit 4 because some units miss.
- Screen: smallest of max and -min of `v(mp)-v(mn)` over 20 cycles (6 to 10 ns) against 33 mV.
- Files: `reports.zip` (both reports), `switching.csv` (all 810 units), stderr and exit codes.

## Result
| Waveform | Units at 20/20 cycles | Missing points (all `mos_ss`, 1.08 V, -40 C) |
|---|---|---|
| 20 ps linear edges | 400 of 405 | 5 |
| 5 GHz sinusoid | 396 of 405 | 9 |

Worst peak (mV) at `mos_ss`, 1.08 V, -40 C:

| HBT / RES | trap | sine |
|---|---:|---:|
| typ / typ | 32.58 (miss) | 19.66 (miss) |
| typ / bcs | 26.97 (miss) | 16.27 (miss) |
| typ / wcs | 37.88 | 22.83 (miss) |
| bcs / typ | 33.08 | 19.93 (miss) |
| bcs / bcs | 27.37 (miss) | 16.48 (miss) |
| bcs / wcs | 38.53 | 23.16 (miss) |
| wcs / typ | 31.99 (miss) | 19.35 (miss) |
| wcs / bcs | 26.50 (miss) | 16.03 (miss) |
| wcs / wcs | 37.17 (= December 27) | 22.47 (miss) |

The largest collector peak over all 810 units is 1.30212 V and the largest Vce is 0.979 V. The switching follow-up is issue #520.
