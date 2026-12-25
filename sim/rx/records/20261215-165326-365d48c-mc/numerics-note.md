**Numerical repeatability of the latch overage is not established.** A
[one-draw probe](../20261225-152400-mc48-numerics/record.md) of mc48 keeps the overage under tighter `reltol`
(1.32029 V), but the peak falls with the timestep (1.32030 V at 0.1 ps, 1.32008 V at 0.08 ps) without converging,
and steps of 0.05 ps and below abort. The R3 FAIL above is the reading at the campaign settings.
