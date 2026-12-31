# Analog supply connectivity with the wider mux first inverters

`scripts/erc-regen.sh analog` ran the [supply specification](erc.spec.json) against the [assembled layout](../../records/2026-12-31-t075815-30b4148a/record.md), the GDS and top cell that `layout/analog/top/lvs/top.request.json` names. The [ERC report](erc.report.json) returned `clean` with zero findings (`vdd` and `vss` each one island; 2 ties checked). This covers structural connectivity; the specification declares no net roles, so a severed unlabelled rail is not measured, and IR drop and electromigration were not simulated.
