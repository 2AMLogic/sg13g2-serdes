# Routed analog partition LVS, 2026-12-11

## Assembly port names (#405)

Strict SG13G2 LVS pairs all 37 schematic terminals by name on the dated
2026-12-11-t100504-fc4b089 stream with the four diagnostic RX pad resistor cards.
Exchanging only the `rx_c0` and `rx_d0` labels gives two port-name errors.
The production schematic comparison still grades analog item 4 unmet.
The record contains both diagnostic reports, hashes and replay commands.
[Assembly port comparison](../records/2026-12-11-t100504-fc4b089/record.md)

## Earlier routed comparisons

The SG13G2 foundry runset reports **mismatch** on the routed assembly from
#127. Analog item 4 grades **unmet** (`check_failed`). The layout contains
209 devices after the runset's default simplification, the TX/RX schematic
contains 251, and seven devices compare equal.
[Routed GDS record](../records/2026-12-11-t043017-847bf4a/record.md) ·
[Full LVS report](../../../../manifests/evidence/item4.analog.json)

| Device census after simplification | Layout | Reference |
| --- | ---: | ---: |
| npn13G2 | 81 | 81 |
| sg13_lv_nmos | 31 | 43 |
| sg13_lv_pmos | 0 | 30 |
| rsil | 77 | 31 |
| Ideal two-terminal resistor | 0 | 46 |
| rppd | 5 | 5 |
| cap_cmim | 7 | 7 |
| diodevdd_2kv / diodevss_2kv | 4 / 4 | 4 / 4 |

**HBT recognition.** The `device_census` entries are `npn13G2` in the layout
and `NPN13G2` in the reference. Neither spelling appears in
`coverage.declared_not_recognized`. That field lists 35 other classes
declared by the runset, including `npn13G2l` and `npn13G2v`. The report
also records 300 net errors and 172 pin errors. The extracted net paired
with VDD carries several signal labels, including `tx_ckd_cmos` and `rx_d0`.
The HBT census establishes recognition only. The earlier single-device probe
documents the curated deck's HBT gap and the foundry Q-card dialect.
[Recognition probe](../../hbt-recognition/records/2026-11-20-9f98e1e/record.md)

**Physical discrepancies.** In the routed GDS, the TX `XMPi0__ffe_en_XMPi0`
cell has 1.09 µm² of active inside NWell with zero pSD overlap. Adding pSD
to that cell alone in a scratch copy changed the unsimplified foundry PMOS
census from zero to one. On RX, the runset reads 85, 100 and 225 Ω from the
clock-buffer reference for Rti1, RLi1a and RLi2a. The routed tail on `ti1`
and load on `b180` both extract as 2 × 0.42 µm `rsil`. Re-run the comparison
on a new assembly after correcting the leaves. The present report also
retains all other device and connectivity findings.
[PMOS implant #382](https://github.com/2AMLogic/sg13g2-serdes/issues/382) ·
[RX resistor sizing #383](https://github.com/2AMLogic/sg13g2-serdes/issues/383)

## Reference and replay

`gen_reference.py` reads both item-1 top SPICE files. The assembly shares
`vdd` and `vss` and prefixes the other ports by partition. The Q cards
preserve C/B/E/S and `Nx` and supply the standard emitter dimensions
(`we=0.07u le=0.90u`). The generic resistor cards carry their schematic
resistances. The RX schematic identifies `Cpad_p` and `Cpad_n` as pad
parasitic placeholders, so their source lines appear as comments. The PDK
defines the TX bondpad as an empty one-pin electrical subcircuit.
[TX schematic netlist](../../../../design/tx/netlists/tx_top.spice) ·
[RX schematic netlist](../../../../design/rx/netlists/rx_top.spice) ·
[RX pad model](../../../../design/rx/rx_term_pad.sch)

Run the following from the repository root after provisioning the pinned klt
0.9.0 and IHP-Open-PDK v0.3.0. The standalone KLayout application was
0.30.12. The request selects `klayout-runset` with its default port and
device checks. The deck hash matches the entry in
`klt signoff --describe-grader` for PDK commit `5cccb161f749`.

```sh
root=$(pwd)
klt="$root/.venv/bin/klt"
cd layout/analog/top/lvs
python3 -I gen_reference.py | cmp - serdes_analog_top.cir
"$klt" lvs top.request.json --format json > "$root/.cache/analog-lvs-replay.json"
# LVS exits 3 for the observed mismatch. Freshness checks all three input hashes.
"$klt" lvs --check "$root/manifests/evidence/item4.analog.json"
cd "$root"
"$klt" signoff --manifest manifests/sg13g2-serdes.json --tiers-doc manifests/design-evidence-tiers.md
```

**Removed-device control.** From `layout/analog/top/lvs`, with `klt` on PATH,
the following changes only the scratch reference. Both comparisons report
`mismatch` (exit 3). Removing the single TX bias HBT changes its reference
census from 81 to 80 while the layout stays at 81. A clean-to-failing
transition still needs a passing baseline.

```sh
scratch=$(mktemp -d)
sed '/^QQref /d' serdes_analog_top.cir > "$scratch/removed.cir"
jq --arg ref "$scratch/removed.cir" '.reference.netlist = $ref' top.request.json |
  klt lvs - --format json > "$scratch/removed.json"
jq '{status, layout: .device_census.layout.npn13G2,
     reference: .device_census.reference.NPN13G2}' "$scratch/removed.json"
```

**Erratum, 2026-12-11 (PR #385).** A rerun after the PMOS and resistor fixes
also needs to resolve the merged supply, signal and clock nets. The extracted
net paired with VDD has 25 labels, and four extracted net names contain both
`clkp` and `clkn`. A clean physical comparison would still leave a grading
obstacle at klt 0.9.0. Its item 4 grader rejects the 35 unused runset classes
in `declared_not_recognized` and treats `npn13G2` and `NPN13G2` as different
device classes.
To claim `met`, rerun on the corrected assembly and verify signoff with a
toolchain pin that includes the upstream recognition fix. The byte digest in
`top.request.sha256` identifies the request used for this comparison. Record
a new digest alongside the report when rerunning with a changed request.
[Connectivity follow-up #388](https://github.com/2AMLogic/sg13g2-serdes/issues/388) ·
[Grader fix #7050](https://github.com/2AMLogic/klayout-tools/pull/7050) ·
[Correcting PR #385](https://github.com/2AMLogic/sg13g2-serdes/pull/385)

**Erratum, 2026-12-11 (PR #387).** Repeating the foundry comparison on the
[assembled top with sized RX resistors](../records/2026-12-11-t055719-ead173a/record.md)
gives `mismatch` (exit 3). The extracted layout now contains 65 `rsil` and
17 `rppd` devices after simplification. Seven of 209 layout devices match
the 251-device reference. The runset reports 300 unmatched nets and 172
unmatched pins, and analog item 4 remains unmet. The request, its SHA-256
and the [current report](../../../../manifests/evidence/item4.analog.json)
identify the new GDS. The 77 `rsil` and five `rppd` in the table above
belong to the [preceding comparison](https://github.com/2AMLogic/sg13g2-serdes/blob/ac7284951c75fe751816f7ba81675ed0a730ec3a/manifests/evidence/item4.analog.json).

**Erratum, 2026-12-11 (PR #391).** PR #391 regenerated the routed top with
the PMOS implant, well and tie repair and re-ran LVS, which changed
`layout/analog/top/lvs/top.request.json` (its `layout.file` now names the
new routed GDS) and therefore `layout/analog/top/lvs/top.request.sha256`.
The digest cited above, `top.request.sha256` as of this record
(`d2d3a81252aeade8d6d27a0fc6d2feadd829dcc01415f3dab34101fff2c0b35d`),
no longer matches the file in the tree. The file now holds
`29d6dc17e4b6c1f0ce93aa4a7d7b927abfaab81cb6835a90f24619c7e29c7d66`,
measured at the head of PR #391. The 209-device, zero-PMOS figures above
describe the request as committed at `ac72849`, and
`manifests/evidence/item4.analog.json` at that revision is the matching
report; the relative "Full LVS report" link on line 8 now resolves to the
later report and should be read at `ac72849`:
<https://github.com/2AMLogic/sg13g2-serdes/blob/ac7284951c75fe751816f7ba81675ed0a730ec3a/manifests/evidence/item4.analog.json>.
The re-run on the repaired assembly is the
[PMOS repair record](../records/2026-12-11-t062542-2a928b2/record.md).

**Erratum, 2026-12-11 (PR #391, merge with PR #387).** Merging the RX resistor
sizing from PR #387 into the PMOS implant, well and tie repair of PR #391
superseded the request digest in the PR #391 erratum above. The RX cells and
the routed top were regenerated from the merged generators, and
`layout/analog/top/lvs/top.request.json` now names the
[regenerated routed top](../records/2026-12-11-t071750-69fc7eb/summary.json) built
from the [regenerated RX cells](../../rx/records/2026-12-11-t071715-69fc7eb/summary.json).
`top.request.sha256` now holds
`f433902552497eafd70a96ee653775f6ae2a2a112c8e938e238bfe8fe40ee11a`, and
`manifests/evidence/item4.analog.json` is the matching report. The foundry
comparison still reports `mismatch` (exit 3), so analog item 4 remains unmet
(#128). After simplification the extracted layout holds 30 `sg13_lv_pmos` and
43 `sg13_lv_nmos` (both equal to the reference), 81 `npn13G2`, 65 `rsil` and
17 `rppd`. The digests in the two errata above, `d2d3a812…` and `29d6dc17…`,
identify intermediate requests that this merge replaced; the PR #387 erratum's
figures describe its own assembly, which had no PMOS implants.

**Follow-up, 2026-12-11 (PR #390, issue #388).** In the comparison before the
RX resistor update, the merged supply group follows from the unrecognised
PMOS (#382) and the clock groups are schematic aliases. [Merged-label trace](merged-nets.md)

**RX pad sizing, 2026-12-11 (#404).** The current request names the top
assembled with the resized RX pad. Its SHA-256 is
`fd812f74c3de747f98508b9ae09c184d9de554291ca7e36c3e5235b4ddc164aa`
for the request and `fe996ef81703bc4eb1bfdb3f94abe7fd2055991247c812d28302e9e82227870e` for the GDS. The full
comparison reports `mismatch`. The separate unsimplified readback verifies
the four physical RX pad resistors and their VSS substrate.
[Assembly and measured resistances](../records/2026-12-11-t100727-d3594ce/record.md)

**Re-derived on the label-localised top, 2026-12-11 (#404, merge of #405).**
The request now names `../records/2026-12-11-t103428-d3594ce/serdes_analog_top.gds`
(SHA-256 `d063fb3ba23513d54f92b043b90e83e6c4e42988819f2473ba53f7e33928545f`)
and keeps `ignore_top_ports_mismatch=false`; the request SHA-256 is
`a28f660969ac57da1002d2ae8cb1121ecec73588c8ee1ff637ab4a36ff38b791`. The comparison still
reports `mismatch`. This supersedes the request and GDS hashes in the
preceding "RX pad sizing" paragraph, which stays as written.
[Assembly and measured resistances](../records/2026-12-11-t103428-d3594ce/record.md)
