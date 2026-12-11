# Routed analog partition LVS, 2026-12-11

The current production request points to the [combined PR #268 / #405 assembly](../records/2026-12-11-t103501-2988822/record.md).
Its rerun retains strict port comparison and still reports a mismatch. The
records below retain their original inputs and results.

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

**Erratum, 2026-12-11 (PR #268).** Regenerating the TX/RX reference adds
four 5 Ω clock-buffer returns (`Rsi1`, `Rsi2`, `Rsq1`, `Rsq2`) and one 95 Ω
return (`Rsl`) in each of the four latch instances. The reference now has
54 ideal resistors (previously 46). The pinned foundry runset compared it
against the same [routed GDS](../records/2026-12-11-t055719-ead173a/record.md)
and reported `mismatch` (exit 3). Seven layout devices matched out of 209
extracted and 259 reference devices. The run reported 308 unmatched nets
and 172 unmatched pins. Analog item 4 remains unmet.
[Updated LVS report](../../../../manifests/evidence/item4.analog.json) ·
[PR #387 comparison](https://github.com/2AMLogic/sg13g2-serdes/blob/b7e0c24936c5c4dc4a8f33cff52972fd92b27c25/manifests/evidence/item4.analog.json) ·
[RX layout follow-up #278](https://github.com/2AMLogic/sg13g2-serdes/issues/278)

**Erratum, 2026-12-11 (PR #268, merge with main).** Merging `main` (PRs #387,
#391 and #392) into PR #268 superseded the request digests in the errata above.
The RX cells and the routed top were regenerated from the merged generators, and
`layout/analog/top/lvs/top.request.json` now names the
[regenerated routed top](../records/2026-12-11-t084949-a12ce51/record.md) built
from the [regenerated RX cells](../../rx/records/2026-12-11-t084914-a12ce51/record.md).
`top.request.sha256` now holds
`7b3ee994edc34d74200c323f2c7a19529203e0d1c3db2312e5359733992ed3bc`, and
`manifests/evidence/item4.analog.json` is the matching report. The foundry
comparison still reports `mismatch` (exit 3), so analog item 4 remains unmet
(#128). After simplification the layout holds 30 `sg13_lv_pmos` and 43
`sg13_lv_nmos` (both equal to the reference), 81 `npn13G2`, 73 `rsil` and 17
`rppd`, against 54 ideal resistors, 31 `RSIL` and 5 `RPPD` in the reference. The
figures in the PR #268 erratum above describe its own, pre-merge assembly.
