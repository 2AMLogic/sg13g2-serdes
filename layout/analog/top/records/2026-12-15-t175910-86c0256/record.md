# Routed analog top with the mux load-return bypass, 2026-12-15

`layout/analog/top/regen.sh` assembled `serdes_analog_top.gds` (SHA-256
`a2399ce2ef797fde5e3a11d7088d90bdb0da065032991875ad7563ef895820d7`) at `86c0256` from the TX
record [`2026-12-15-t175257-86c0256`](../../../tx/records/2026-12-15-t175257-86c0256/record.md),
whose `mux2to1_cml` now carries `XCvlm`, the 58 x 58 um MiM bypass on the load return (issue
#249), the RX record `2026-12-11-t113630-a832d64` and the pad record
`2026-12-11-t114105-f595801`, the last two unchanged. It supersedes
`2026-12-11-t120604-6820176`. [Assembly sources and connectivity](summary.json)

The two mux instances place at 141.7 x 160.6 um each (was 141.7 x 95.8). The connectivity
check found 34 distinct components on 34 TX nets, 35 on 35 RX nets, and 37 on 37 assembly
nets, as before.

`klt drc --deck sg13g2` (klayout-tools 0.9.0) reports the same 13 markers with the same
source cells as the superseded record (8 `topmetal1.width.1` on the mux coupling
capacitors' `XCca`/`XCcb` landing pads, 4 `metal2.space.1` on `lvl_cml2cmos`, 1
`metal3.space.1` on `tx_lvl_cml2cmos`); the new plate adds none. Analog item 3 stays
unmet. [DRC report](drc.json)

The foundry runset (klayout-tools 0.10.0) again reports **mismatch**, with the same 28
mismatches and 24 errors in the same categories as the superseded comparison; its device
census now carries 9 `cap_cmim` on each side (was 7), the two instances of the new plate
paired with their schematic cards. Analog item 4 stays unmet. [Full LVS report](https://github.com/2AMLogic/sg13g2-serdes/blob/a1e1f3a96163782b1e2ebe1677c704650470f6ff/manifests/evidence/item4.analog.json)

## Replay

```sh
.venv/bin/python -I layout/analog/top/gen_analog_top.py --check \
  layout/analog/top/records/2026-12-15-t175910-86c0256/serdes_analog_top.gds
(cd layout/analog/top/lvs && python3 -I gen_reference.py | cmp - serdes_analog_top.cir \
  && klt lvs top.request.json --format json)
```

The last command exits 3 for the observed mismatch.

**Erratum, 2026-12-16.** Replaying the last command at klt 0.10.0 with
the corrected RX pad reference from #128 now exits 0 on this GDS. Strict
LVS matches 261 devices, including the two mux bypass capacitors, along with
177 nets and 37 pins. The source-device census gap keeps analog item 4 unmet.
[Combined LVS result and negative control](../../lvs/record.md#combined-tx-bypass-and-rx-pad-reference-2026-12-16)
