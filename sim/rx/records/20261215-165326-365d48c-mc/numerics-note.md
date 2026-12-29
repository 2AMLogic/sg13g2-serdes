**The largest latch reading, 1.32030 V on mc48, occurred about 130 ps into start-up.**
On mc48 the same collector peaked at 1.31882 V during 2–3 ns. At the binding
corner, no operating reading exceeded 1.320 V in 100 draws at either 0.1 or
0.08 ps. The operating mean + 3 sigma was 1.32002 V and 1.31979 V respectively.
The whole-run start-up excursions remain part of the R3 grade.
The [mc48 refinement](../20261225-152400-mc48-numerics/record.md) moved the whole-run peak
by 1.01 mV between 0.2 and 0.1 ps. It was still falling at 0.08 ps, and 0.05 ps aborted.
The 0.30 mV overage has no converged numerical bound.

The latch used a 0.1 ps maximum step. The driven CTLE used ngspice’s default 2 ps maximum
step (`tran 2p 7.1n`). The archived 2.08 mV hot-typical latch and 3.15 mV cold-weak CTLE
3-sigma margins apply at those settings. See the [paired-window and timestep probes](../20261229-232900-r3-timestep/record.md)
for the selected draws. The tables below describe the archived CTLE revision.
