# RX regeneration for the re-sized CTLE, 2026-12-27 (#475)

`layout/analog/rx/regen.sh` at `4715a07` regenerated the RX core from the #475
netlist at the `klayout-tools==0.10.0` pin. No generator source changed. It
supersedes [`2026-12-15-t193038-99310ff`](../2026-12-15-t193038-99310ff/record.md),
which is unchanged and describes the earlier CTLE.

Saved `rx_core.gds` SHA-256: `ced71bdf02ac94eafe3c61e93dcb363b77335575d3e47db2a1b372903f4b9e84`.
[Route and placement checks](summary.json)

`scripts/analog-lvs-regen.sh rx`: `lvl_cml2cmos` DRC clean and LVS `match`;
`ctle`, `latch_cml` and `clk_buf_quad` DRC clean, LVS `mismatch` held
informational (the curated `klt extract` engine does not extract `npn13G2`).
`scripts/check-analog-lvs-fresh.sh` reports every cell OK.
`check_resistors.py` reads the drawn CTLE resistors within +0.13 % of the
netlist values (`Ra0`/`Rb0` 510.6 ohm against 510 ohm is the largest).

The F4 CTLE AC response was **not** compared between an extracted cell and the
schematic record; that item of #484 is open. Geometry and connectivity only,
nothing here is measured.
