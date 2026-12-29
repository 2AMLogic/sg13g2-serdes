# Routed analog top for the higher-impedance CTLE

`layout/analog/top/regen.sh` at `0f02c15` assembled the [revised RX cells](../../../rx/records/2026-12-27-t021607-0f02c15/record.md) with the TX and pad records identified in [summary.json](summary.json). The routed GDS SHA-256 is `71cc646c395ca2d2450db8e17bfa09d423d3bf77684374ebc2ff99e252762f4f`.

The curated SG13G2 DRC deck returned [zero violations](drc.json). Strict foundry-runset LVS matched 259 devices, 177 nets and 37 pins. The [resistor readback](rx-pad-resistors.csv) identifies the four assembled pad resistors. The [ERC supply report](../../erc-records/2026-12-27-t021815-0f02c15/record.md) covers this GDS. The foundry DRC deck and extracted CTLE frequency response are outside these checks.

## Erratum (2026-12-27, issue #336, PR #491, commit 4997700d)

The manifest (`2.analog`, `3.analog`, `4.analog`, `11.analog`), the strict LVS request and the layout attestation now bind the [routed top with the 6 µm mux second-inverter NMOS](../2026-12-27-t193109-5689840b/record.md). The GDS hash and results above describe this assembly as it was generated at `0f02c15`, with the 8 µm `XMN2a` / `XMN2b`; the new top differs from it only in that cell.
