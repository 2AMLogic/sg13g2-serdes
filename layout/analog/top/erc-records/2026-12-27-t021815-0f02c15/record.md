# Analog supply connectivity for the revised CTLE layout

`scripts/erc-regen.sh analog` ran the [supply specification](erc.spec.json) against the [assembled layout](../../records/2026-12-27-t021727-0f02c15/record.md) from `0f02c15`. The [ERC report](erc.report.json) returned `clean` with zero findings. This covers structural connectivity. IR drop and electromigration were not simulated.

## Erratum (2026-12-27, issue #336, PR #491, commit 4997700d)

`11.analog` now cites the [ERC record of the routed top with the 6 µm mux second-inverter NMOS](../2026-12-27-t193303-5689840/record.md), the GDS `layout/analog/top/lvs/top.request.json` now names. This report stays the reading of the `0f02c15` assembly's GDS.
