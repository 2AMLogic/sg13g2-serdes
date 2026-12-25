# RX latch mc48: solver tolerance and timestep probe

Simulated, never measured. One operating point, run locally one setting at a time with
`sim/rx/tools/probe_mc_sample.py`: draw 48 of hbt_bcs/1.320V/125C from
[the Monte Carlo record](../20261215-165326-365d48c-mc/record.md), the largest collector reading
(`latch_xl_qs1_vc_max`) and the only one 0.30 mV over the 1.320 V ceiling. ngspice 47; `r3_cmc.osdi`
sha256 `4fead17b...`, the same binary as the fleet runner. Each deck and log is beside this file.

| Setting | Max step (ps) | Extra `.options` | Peak (V) | Against 1.320 V (mV) |
|---|---:|---|---:|---:|
| base | 0.1 | none | 1.32030 | +0.30 |
| reltol3 | 0.1 | reltol=3e-4 | 1.32029 | +0.29 |
| reltol4 | 0.1 | reltol=1e-4 | 1.32029 | +0.29 |
| step02 | 0.2 | none | 1.32131 | +1.31 |
| step09 | 0.09 | none | 1.32019 | +0.19 |
| step08 | 0.08 | none | 1.32008 | +0.08 |
| step05 | 0.05 | none | aborted | n/s |
| step | 0.025 | none | aborted | n/s |
| tol | 0.1 | reltol=1e-4 vntol=1e-7 abstol=1e-13 chgtol=1e-16 | aborted | n/s |
| both | 0.025 | as `tol` | aborted | n/s |

Aborted runs stop with `Timestep too small` at the start of the transient; the peak their logs print is
the initial point, not a result.

## Reading

- `base` reproduces the fleet reading and the other latch cards of this draw.
- **Tolerance:** tightening `reltol` moves the peak by 0.01 mV. The overage survives that change.
- **Timestep:** the peak falls at each smaller step, by 0.22 mV from 0.1 to 0.08 ps, and has not converged.
  **The 0.30 mV overage is not shown to survive timestep refinement.** No step below 0.08 ps completed, so
  this probe does not show that the converged value is under 1.320 V either.
- The peak is at about 130 ps, during start-up, before the 2 ns window of the regeneration and common-mode cards.
- **Not run:** draws 44 and 96 (0.03 and 0.09 mV over), the six slow decision-level samples, and any sweep of
  the 100-draw mean and sigma. The fleet sweep was refused: `klt sim --list-jobs` reported 3616 vCPU held by
  113 launch reservations (oldest 13 h) against a budget of 224, with no instance running; 12 jobs did not
  launch within 600 s and were cancelled.

R3 is unchanged. The recorded FAIL stays disclosed.
