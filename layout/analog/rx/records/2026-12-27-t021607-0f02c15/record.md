# RX layout for the higher-impedance CTLE

Generated from `0f02c15` for PR #486 with `layout/analog/rx/regen.sh`. The 8 µm MIM and revised emitter and bias resistors implement the sizing in the CTLE netlist. The topology and port names match the preceding RX layout.

All four RX cells passed curated DRC. The CML-to-CMOS converter matched its LVS reference. The individual CTLE, latch and clock-buffer comparisons report a mismatch because this engine does not extract their HBTs. The [foundry-runset comparison of the top](../../../top/records/2026-12-27-t021727-0f02c15/record.md) covers those devices. [Placement and routing checks](summary.json)
