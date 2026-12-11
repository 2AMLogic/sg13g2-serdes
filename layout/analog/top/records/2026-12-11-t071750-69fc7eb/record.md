# Routed analog partition after the PR #387 merge, 2026-12-11

This is the record the committed signoff evidence binds to. [top.request.json](../../lvs/top.request.json) (SHA-256 `f433902552497eafd70a96ee653775f6ae2a2a112c8e938e238bfe8fe40ee11a`) names `serdes_analog_top.gds` here, and [item4.analog.json](../../../../../manifests/evidence/item4.analog.json) records its `layout_sha256`. It supersedes the [2a928b2 assembly record](../2026-12-11-t062542-2a928b2/record.md), which describes a different stream.

Saved GDS SHA-256: `6db85ac894c766cc74b66d411c830eaedd1a775faa1203a6a0884cf7ac3f579f`.

## Assembly inputs

All four are listed with their hashes in [summary.json](summary.json).

| Stream | SHA-256 |
|---|---|
| [tx_core_lib.gds](../../../tx/records/2026-12-11-t062500-2a928b2/tx_core_lib.gds) | `42277e1cf8789386f3282c3cf8749ed484b1d1e99c1c10a70efe093438163362` |
| [rx_core.gds](../../../rx/records/2026-12-11-t071715-69fc7eb/rx_core.gds) | `d152e86fa04b3414fa398c0572f389ea3f03e7fb28086765b2c13417c8aff5af` |
| [pad_esd.gds](../../../pads/records/2026-12-11-t040844-b2863e7/pad_esd.gds) | `85a5487509d2ef661ac6b905d0afbf93990b60f97d7e6ef0d216f6d0e4d20dcd` |
| [rx_term_pad.gds](../../../pads/records/2026-12-11-t040844-b2863e7/rx_term_pad.gds) | `bf41581d8638f20a625c76dda1c9ad2993cb652afacb32354ed4785f1b926f0c` |

The TX stream is unchanged from the 2a928b2 generation. The RX stream is the [regenerated RX record](../../../rx/records/2026-12-11-t071715-69fc7eb/record.md).

## Connectivity

The saved-stream check found one metal component per net: 34 on 34 TX nets, 35 on 35 RX nets, 37 on 37 assembly nets. The summary claims drawn metal connectivity only.

## LVS

The foundry runset reports **mismatch** on the whole partition, as before. Analog item 4 stays unmet and is tracked in #128. After the runset's default simplification the layout and the reference both hold 30 `sg13_lv_pmos` and 43 `sg13_lv_nmos`. The layout also holds 81 `npn13G2`, 65 `rsil`, 17 `rppd`, 7 `cap_cmim` and 4 + 4 ESD diodes. The reference lists 5 `RPPD`, 31 `RSIL` and 46 `IDEAL_RESISTOR`, so the resistor counts differ between layout and reference. The resistor sizing is tracked in #383 and the extracted net aliases in #388. The [LVS record](../../lvs/record.md) has the request history.

## DRC addendum (#389)

The [DRC report](drc.json) records 13 unwaived markers on the GDS identified
above. The curated SG13G2 deck (klayout-tools 0.9.0, KLayout 0.30.14) found
eight `topmetal1.width.1` markers, four in each of the two TX mux capacitor
cores, four `metal2.space.1` markers in `lvl_cml2cmos`, and one
`metal3.space.1` marker in `tx_lvl_cml2cmos`. PR #392 pins this report and
the GDS SHA-256 for `3.analog`, which grades `unmet`.

## Erratum (2026-12-11, issue #128, commit b72c090)

The request digest `f433902552497eafd70a96ee653775f6ae2a2a112c8e938e238bfe8fe40ee11a`
and the 46 ideal reference resistors above describe the [previous comparison](https://github.com/2AMLogic/sg13g2-serdes/blob/d453b92d6fb3ec037b1b2b862fab79d37725615b/manifests/evidence/item4.analog.json).
On this GDS, the revised reference supplies 42 physical RX core resistors
and four ideal pad resistors. Request SHA-256 is now
`b01d133edb0113c6e65c453ba219a00b31a1fd22eac39a65b58ef9e0eaceb3a8`.
The strict foundry comparison pairs 109 of 251 devices and grades analog
item 4 unmet. [Replay and outstanding discrepancies](../../lvs/record.md#erratum-2026-12-11-issue-128-commit-b72c090)
