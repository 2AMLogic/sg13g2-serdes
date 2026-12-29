# RX regeneration after merging main into PR #268, 2026-12-11

`layout/analog/rx/regen.sh` generated this core from the merge of `main`
(PMOS implant, well and tie repair from PR #391, with the PR #387 sizing) into
PR #268 (series load returns `Rsl`, `Rsi1`, `Rsi2`, `Rsq1`, `Rsq2`). It
supersedes the [pre-merge record](../2026-12-11-t073802-437fd65/record.md),
which was generated without the PMOS repair, so it is no longer the record the
signoff evidence binds to.

Saved `rx_core.gds` SHA-256:
`b0cdc1e0bb940ed0c5b6fdc4e4e5a0e427fec883348acd0fe9123fba89523b56`.
[Route and placement checks](summary.json)

`scripts/analog-lvs-regen.sh rx` added per-cell evidence to this record:
`lvl_cml2cmos` reports DRC clean and LVS `match`; `ctle`, `latch_cml` and
`clk_buf_quad` report DRC clean, with LVS `mismatch` held informational because
no engine at the pin extracts `npn13G2`.
