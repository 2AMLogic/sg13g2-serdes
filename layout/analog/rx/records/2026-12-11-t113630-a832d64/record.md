# RX regeneration after merging main into PR #268 (RX resistor module), 2026-12-11

`layout/analog/rx/regen.sh` generated this core from the merge of `main`
(PR #408: `physical_resistor` moved to `layout/analog/rx_resistors.py`, pad
resistor sizing) into PR #268 (series load returns `Rsl`, `Rsi1`, `Rsi2`,
`Rsq1`, `Rsq2`). The 3 µm stripe for returns whose two ends alone exceed the
target is ported into `rx_resistors.py`. It supersedes
[`2026-12-11-t084914-a12ce51`](../2026-12-11-t084914-a12ce51/record.md), which
predates the merge; that record is unchanged.

Saved `rx_core.gds` SHA-256:
`110f058aeacded8b33e7219574687eaccedbec46d54cbd623f53d67f58fe8e76`.
[Route and placement checks](summary.json)

`scripts/analog-lvs-regen.sh rx`: `lvl_cml2cmos` DRC clean and LVS `match`;
`ctle`, `latch_cml` and `clk_buf_quad` DRC clean, LVS `mismatch` held
informational (no engine at the pin extracts `npn13G2`).
`check_resistors.py --scope core` on `rx_core.gds` exits 0. Extracted and
simulated, not measured.
