# Routed analog partition with the RX series returns and strict port labels, 2026-12-11

This assembly combines the RX cells from the [PR #268 RX record](../../../rx/records/2026-12-11-t084914-a12ce51/record.md)
with main's #405 generator, which keeps the assembly's port labels on the
foundry runset's text datatype and moves the nested labels off it. No leaf
stream was regenerated. The [assembly summary](summary.json) identifies all
four source streams and records 34 TX, 35 RX and 37 assembly components.

The saved GDS SHA-256 is
`f6c3d0f6d963c0ffb4f9fd7f130f6e15b50b47cee9f4a6b105b642a2f1d642f7`.
The [production request](../../lvs/top.request.json) uses
`ignore_top_ports_mismatch=false` and the [schematic reference](../../lvs/serdes_analog_top.cir).
Pinned klt 0.9.0 and the IHP v0.3.0 foundry runset report **mismatch**
(exit 3, 600 errors). This is the production comparison, not #405's
diagnostic comparison with adjusted resistor cards. Analog item 4 remains
unmet (#128). The [curated DRC report](drc.json) has the same 13 unwaived
markers as the preceding assembly, leaving analog item 3 unmet.

The [layout attestation](../../../../../manifests/evidence/item2.analog-top.json)
records only stream readability, a nonempty top cell and grid alignment.
It does not attest DRC, LVS or electrical performance.
