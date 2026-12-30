# Routed analog top with the merged TX mux

`layout/analog/top/regen.sh` at `b3c69323` assembled the
[TX core](../../../tx/records/2026-12-29-t232815-b3c69323/record.md) with the RX and pad
streams in [summary.json](summary.json). The two mux instances carry the
6 µm second-inverter NMOS pair and the load-return bypass. GDS SHA-256
`0822676bb5c237a7afbf65393f06bcfef4168f2959dfa286599d9e3bb78b1efb`.

The [curated DRC report](drc.json) at klt 0.10.0 gives zero markers.
The [strict foundry LVS comparison](../../lvs/record.md) at klt 0.10.9
matches 261 devices, 177 nets and 37 pins. The [supply report](../../erc-records/2026-12-29-t234329-b3c6932/record.md)
covers this same stream. These checks cover layout and connectivity.
The bypass interconnect and switching still require electrical verification.
