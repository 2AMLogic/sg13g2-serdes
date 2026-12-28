# Input loading at the reviewed head of PR #486

The 26 µm coupling MIM and 40 Ω bias returns at `d6822ac` lowered the nominal 5 GHz differential pad impedance to 53.984 Ω. Across 27 HBT-family corners, [pad AC](pad_ac.report.json) gives 52.936–55.453 Ω. The current measurements use a 1 V differential drive, so impedance magnitude in ohms is the reciprocal of the reported current in amperes.

The [100 Ω port sweep](r9_sdd11.report.json) confirms an R9 return-loss regression. Across the 27 corners and three ideal resistor multipliers (0.9, 1.0 and 1.1), **0/81** meet the proposed −10 dB limit from 1 MHz through 5 GHz. The worst is −8.45427 dB at hbt_wcs, 1.32 V, 125 °C, multiplier 0.9. All 81 satisfy the −8 dB fallback through 5 GHz.

The simulation used the committed requests, ngspice 47, klt 0.10.0 and the pinned IHP v0.3.0 PDK. The reports identify the root decks and the included CTLE SHA-256 `228843ad51aeb305b9ea23b73c5f1d0a6b0b8b21938d6f1dc560a61c69c39fda`. Reproduce at the reviewed commit by running each request from `sim/rx` with `klt sim --backend local --format json --report-out <output> <name>.request.json`. The SDD11 request exits 3 because the target fails. The [revised circuit and matching runs](../20261227-021607-0f02c15-ctle/record.md) use the same benches.
