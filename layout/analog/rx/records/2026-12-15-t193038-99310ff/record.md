# RX regeneration at klayout-tools 0.10.0, 2026-12-15 (#425)

`layout/analog/rx/regen.sh` regenerated the RX core with the generators and
curated deck of the `klayout-tools==0.10.0` pin (#425). It supersedes
[`2026-12-11-t113630-a832d64`](../2026-12-11-t113630-a832d64/record.md), whose
`lvl_cml2cmos/lvs.report.json` was produced at 0.9.0 and no longer passes
`klt lvs --check` under the 0.10.0 deck (`provenance.deck.content_hash`
drifted). That record is unchanged. The TX partition keeps its 0.9.0 evidence;
refreshing it is tracked by #427.

Saved `rx_core.gds` SHA-256: `1655106aed424f24a5a801059b892ba195a89775e133082885022d9a0f4c05f5`.
[Route and placement checks](summary.json)

`scripts/analog-lvs-regen.sh rx`: `lvl_cml2cmos` DRC clean and LVS `match`;
`ctle`, `latch_cml` and `clk_buf_quad` DRC clean, LVS `mismatch` held
informational (the curated `klt extract` engine does not extract `npn13G2`).
`scripts/check-analog-lvs-fresh.sh` reports every RX cell OK; its TX
`tx_lvl_cml2cmos` and `ffe_en` entries stay STALE until #427. Extracted and
simulated, not measured.
