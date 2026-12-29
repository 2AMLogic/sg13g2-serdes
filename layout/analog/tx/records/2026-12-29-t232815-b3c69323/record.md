# TX core with the 6 µm mux and load-return bypass

Generated from the merged `tx_top.spice` at `b3c69323` with
`layout/analog/tx/scripts/tx-core-regen.sh` using klt 0.10.0 and KLayout
Python 0.30.14. The mux has both 6 µm second-inverter NMOS devices (#336)
and the 58 µm square `Cvlm` (#249). Its bounding box is 137.625 × 157.78 µm.
The [compose report](mux2to1_cml/compose.response.json) records the
terminal checks and the three bypass legs, 45.21, 5.40 and 162.03 µm.
The route uses 0.2 µm Metal3. See [DR-005](../../../../../spec/decisions/DR-005-tx-collector-ceiling-at-plus-10pct-supply.md)
for the wiring estimate and simulation scope.

`scripts/analog-lvs-regen.sh tx` checks the six routed leaves. The curated
DRC reports are clean. The two MOS cells match under curated LVS. The HBT
cells have informational mismatches because the curated engine lacks
`npn13G2` extraction. The strict foundry comparison covers the
[assembled top](../../../top/records/2026-12-29-t234107-b3c69323/record.md).
