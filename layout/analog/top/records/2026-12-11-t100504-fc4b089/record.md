# Strict assembly port comparison, 2026-12-11

On the production GDS, strict foundry LVS paired **37 of 37 ports by their schematic names** using the diagnostic reference. All 251 devices and 169 nets paired. The 37 pin rows in `net_correspondence` have a single layout name equal to the reference in SPICE's case-insensitive spelling. [Full comparison](ports.lvs.json)

| GDS with the same diagnostic reference | Strict LVS | Port-name errors |
| --- | --- | ---: |
| Previous routed assembly, 221 nested datatype-25 labels | mismatch (exit 3) | 35 |
| Saved assembly in this record | match (exit 0) | 0 |
| Scratch copy with `rx_c0` and `rx_d0` exchanged | mismatch (exit 3) | 2 |

The control exchanged the name on an RX CTLE control input with the name on a recovered-data output. The foundry runset paired `rx_c0` with `RX_D0` and `rx_d0` with `RX_C0`. The two GDS files differ at exactly those two character bytes. All devices and nets still paired. [Swapped comparison](swapped.lvs.json)

## Layout and reference

The production generator wrote this record at `fc4b089`. The flat IHP runset connects each metal's datatype-25 text to its conductor. The generator keeps the 37 assembly names there and moves the 221 nested names in 35 cells to datatype 1 (`Metal*.label`) on their original metal layers. A KLayout hierarchy comparison at zero coordinate tolerance matched the previous stream after restoring those labels to datatype 25 in memory. The saved-stream check found 34 distinct TX components across nine instances, 35 RX components across eleven instances, and 37 assembly port components. [Leaf streams, placements and connectivity](summary.json)

The diagnostic netlist uses the #128 physical-core schematic reference at `91317d32`. Exactly four cards differ. `Rtp` and `Rtn` use the drawn 7.143 × 1 µm rsil dimensions and `Rsp` and `Rsn` use 4.571 × 8 µm. Each retains its two schematic signal connections and adds the VSS substrate. #404 owns the independent pad sizing rule. [Diagnostic netlist](diagnostic.cir) · [Source reference](https://github.com/2AMLogic/sg13g2-serdes/blob/91317d327b08d123d843e1a7179034c97729f0e1/layout/analog/top/lvs/serdes_analog_top.cir)

| Input | SHA-256 |
| --- | --- |
| Saved GDS | `74e6a706e809e28e403c799b7d2a1bf55dd322fc0194c2a5226293b9af6bff88` |
| Swapped GDS | `103cce83fcfb8212093b594643992a1b8c384be5bd22d4b3a272eed20b8940aa` |
| Previous GDS | `6db85ac894c766cc74b66d411c830eaedd1a775faa1203a6a0884cf7ac3f579f` |
| #128 reference before four substitutions | `e0f696a6737e995e02581203ae2c07b057f1797b0df82a8820ff067f4a2ae7f0` |
| Diagnostic reference | `7d9eabf4564a438a9a8d22fa027c644a78c9b9fad1345aae31e29e89c96b8f35` |
| IHP v0.3.0 `sg13g2.lvs` | `e01bcb1ec5858e8069bade8f7fd7ec28c1026fc2fd0590e8f611d3398a5bbbd7` |
| Production request | `bc90903841083bf8203003ef2c708eb4fff9336d93ee2dec2250449c55c796b2` |
| Production reference at this revision | `33eb478bacda87fd5f5cf7eefc4880b96dac117e4230e8b3d3729f60d2ef1a6d` |

The diagnostic runs used klt 0.10.0, KLayout application 0.30.12, Python bindings 0.30.14 and `klayout-runset` with `ignore_top_ports_mismatch=false`. The production comparison used the repository's pinned klt 0.9.0 and its generated reference. It reported `mismatch` with 85/251 devices paired. Analog item 4 grades `unmet/check_failed` under #128. The curated DRC reports 13 markers. [Production LVS](../../../../../manifests/evidence/item4.analog.json) · [DRC](drc.json)

## Replay

From the repository root, provision the pinned PDK as described in the [LVS record](../../lvs/record.md). Use the saved GDS for the comparison. To generate a fresh dated record, run `layout/analog/top/regen.sh`.

```sh
record=layout/analog/top/records/2026-12-11-t100504-fc4b089
gds="$record/serdes_analog_top.gds"
.venv/bin/python -I layout/analog/top/gen_analog_top.py --check "$gds"
.venv/bin/python -m unittest discover -s layout/analog/top -p test_gen_analog_top.py
mkdir -p .cache/ports
python3 - "$gds" <<'PY'
from pathlib import Path
import sys

data = Path(sys.argv[1]).read_bytes()
# GDS STRING records with a five-letter name and NUL padding.
a, b = b"\x00\x0a\x19\x06rx_c0\x00", b"\x00\x0a\x19\x06rx_d0\x00"
assert data.count(a) == data.count(b) == 1
i, j = data.index(a), data.index(b)
swapped = bytearray(data)
swapped[i:i+len(a)], swapped[j:j+len(b)] = b, a
assert sum(x != y for x, y in zip(swapped, data)) == 2
Path(".cache/ports/swapped.gds").write_bytes(swapped)
PY
```

Use the production request template for both runs. The first returns 0. The swapped comparison returns 3. The final two commands verify the committed input hashes and reproduce each recorded verdict.

```sh
run_lvs() {
  jq --arg gds "$1" --arg ref "$record/diagnostic.cir" '
    .layout.file = $gds | .reference.netlist = $ref |
    .deck_file |= ltrimstr("../../../../")
  ' layout/analog/top/lvs/top.request.json |
    uvx --from klayout-tools==0.10.0 --with klayout==0.30.14 klt lvs - --format json
}
run_lvs "$gds" > .cache/ports/positive.json
run_lvs .cache/ports/swapped.gds > .cache/ports/negative.json || test "$?" -eq 3
jq -e '[.net_correspondence[] | select(.pin)] as $pins |
  .status == "match" and .error_count == 0 and .provenance.runset.strict_top_port_mode and
  ($pins | length) == 37 and all($pins[]; (.layout | ascii_upcase) == .reference)' .cache/ports/positive.json
jq -e '.error_count == 2 and .category_error_counts["port.name_mismatch"] == 2' .cache/ports/negative.json
uvx --from klayout-tools==0.10.0 --with klayout==0.30.14 klt lvs --check "$record/ports.lvs.json" --rerun
uvx --from klayout-tools==0.10.0 --with klayout==0.30.14 klt lvs --check "$record/swapped.lvs.json" --rerun
```

## Erratum (2026-12-11, PR #406)

The 85/251 production result above used reference `33eb478b…`.
With the physical RX core reference `e0f696a6…`, strict foundry LVS
pairs 243/251 devices, 163/169 nets and 35/37 pins on this GDS.
Analog item 4 grades `unmet/check_failed`. The 37/37 port result used
the four pad substitutions in `diagnostic.cir`.
[Production replay and input hashes](../../lvs/record.md#erratum-2026-12-11-pr-406-routed-assembly-from-407)
