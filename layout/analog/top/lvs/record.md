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

## Erratum (2026-12-11, issue #128, commit b72c090)

**The strict foundry LVS on the latest routed assembly reports `mismatch`.**
The run pairs 109 of 251 devices, 77 of 169 nets and 20 of 37 reference
pins. The reproducible analog item 4 grade is `unmet/check_failed`.
[Current LVS report](../../../../manifests/evidence/item4.analog.json) ·
[Graded manifest](../../../../manifests/sg13g2-serdes.signoff.json)

| Input | SHA-256 |
| --- | --- |
| Routed `serdes_analog_top.gds` | `6db85ac894c766cc74b66d411c830eaedd1a775faa1203a6a0884cf7ac3f579f` |
| Generated `serdes_analog_top.cir` | `e0f696a6737e995e02581203ae2c07b057f1797b0df82a8820ff067f4a2ae7f0` |
| IHP v0.3.0 `sg13g2.lvs` | `e01bcb1ec5858e8069bade8f7fd7ec28c1026fc2fd0590e8f611d3398a5bbbd7` |
| Strict `top.request.json` | `b01d133edb0113c6e65c453ba219a00b31a1fd22eac39a65b58ef9e0eaceb3a8` |

At `d453b92`, the same GDS used request `f4339025…` and reference
`33eb478b…`. The 13-device match and 46 ideal resistors belong to that
comparison. [Previous report](https://github.com/2AMLogic/sg13g2-serdes/blob/d453b92d6fb3ec037b1b2b862fab79d37725615b/manifests/evidence/item4.analog.json)

The reference now applies the nominal sizing rule to 30 RX core definitions,
giving 42 instantiated resistors with A/B terminals and VSS substrate.
The TX FFE enable resistors and mux XRSm follow the documented per-stripe
5 nm rounding. HBT cards use the PDK xschem symbol's LVS convention
`m=Nx`, with four terminals and 0.07 × 0.90 µm unit emitters.
[RX sizing rule](../../rx/resistor-sizing.md) ·
[TX grid rule](../../tx/records/2026-12-11-t043242-c1456fd/record.md)

| Simplified device class | Layout | Schematic |
| --- | ---: | ---: |
| npn13G2 | 81 | 81 |
| NMOS / PMOS | 43 / 30 | 43 / 30 |
| rsil / rppd | 65 / 17 | 61 / 17 |
| Ideal RX pad resistors | 0 | 4 |
| cap_cmim | 7 | 7 |
| diodevdd_2kv / diodevss_2kv | 4 / 4 | 4 / 4 |

The engine is `klayout-runset` at klt 0.10.0, with KLayout application
0.30.12 and Python bindings 0.30.14. The report discloses 35 unused runset
classes. Its independent `device_census.reference_source` is null. The
source reader rejects the PDK's three-terminal D card for either ESD clamp.
On a matching scratch comparison this produced the separate item 4 refusal
`runset_unrecognised_device`. [Grader reproduction](https://github.com/2AMLogic/klayout-tools/issues/9814)

### RX pads and strict port names

Foundry extraction of the RX pad and ngspice V/I at 1 mV, 27 °C and
`res_typ` gave the following values for each leg. Both measurements use
the v0.3.0 `r3_cmc` model and ngspice 47. The production reference retains
the schematic targets pending a verified physical pad sizing rule.
[Pad sizing issue](https://github.com/2AMLogic/sg13g2-serdes/issues/404)

| Devices | Schematic | Extracted rsil L × W (µm) | Simulated |
| --- | ---: | ---: | ---: |
| Rtp / Rtn | 50 Ω | 7.143 × 1 | 58.020588 Ω |
| Rsp / Rsn | 4 Ω | 4.571 × 8 | 5.114651 Ω |

In a diagnostic reference only, assigning these four resistors their
documented drawn sizes and VSS substrate paired all 251 devices and all
169 nets on the routed GDS. The foundry runset still reported 35 strict
port-name errors, including `c0,rx_c0` against `RX_C0`. Removing the 221
nested datatype-25 text labels in a scratch GDS produced a strict match
with 37/37 ports. Removing only the TX bias Q card from that diagnostic
pair changed the verdict to `mismatch` (exit 3, 81 layout and 80 reference
HBTs). Removing it from the production reference also gave 81/80 and exit
3. The production clean-to-failing control remains open.
[Port-label issue](https://github.com/2AMLogic/sg13g2-serdes/issues/405)

### Replay from the repository root

Provision the PDK with `scripts/setup-env.sh`. The shell below reads the
same LVS and grading pin as CI. The comparison exits 3 on this record.
Both input-hash verification and full replay of the saved verdict exit 0.

```sh
pin=$(jq -er .klt_signoff_install layout/toolchain.json)
(
  cd layout/analog/top/lvs || exit 1
  python3 -I gen_reference.py | cmp - serdes_analog_top.cir || exit 1
  sha256sum -c top.request.sha256 || exit 1
  uvx --from "$pin" klt lvs top.request.json --format json > ../../../../.cache/analog-lvs.json
  test "$?" -eq 3 || exit 1
  report=../../../../manifests/evidence/item4.analog.json
  uvx --from "$pin" klt lvs --check "$report" &&
    uvx --from "$pin" klt lvs --check "$report" --rerun
)
scripts/check-ci.sh fresh
scripts/check-ci.sh signoff
```

## Erratum (2026-12-11, PR #406, routed assembly from #407)

Strict foundry LVS pairs 243 of 251 devices, 163 of 169 nets and 35 of 37
pins on the 10:05 assembly. The production verdict is `mismatch` (exit 3).
The 109-device result above used the 07:17 GDS. On the 10:05 GDS, the
earlier reference used by #407 paired 85 devices.
[07:17 report with physical core cards](https://github.com/2AMLogic/sg13g2-serdes/blob/6f288762106ef74b5bdbb17b8871a46b7f638bb8/manifests/evidence/item4.analog.json) ·
[10:05 report before the reference update](https://github.com/2AMLogic/sg13g2-serdes/blob/adf799230af84ba3a1703f741b32cad71a348aa5/manifests/evidence/item4.analog.json)

| Production input | SHA-256 |
| --- | --- |
| Routed `2026-12-11-t100504-fc4b089/serdes_analog_top.gds` | `74e6a706e809e28e403c799b7d2a1bf55dd322fc0194c2a5226293b9af6bff88` |
| Generated `serdes_analog_top.cir` | `e0f696a6737e995e02581203ae2c07b057f1797b0df82a8820ff067f4a2ae7f0` |
| IHP v0.3.0 `sg13g2.lvs` | `e01bcb1ec5858e8069bade8f7fd7ec28c1026fc2fd0590e8f611d3398a5bbbd7` |
| Strict `top.request.json` | `bc90903841083bf8203003ef2c708eb4fff9336d93ee2dec2250449c55c796b2` |

The report counts 81 HBTs on each side. Four RX pad resistors and four ESD
clamps on each side remain unpaired. The report assigns its 24 errors to
devices (16) and nets (8). The four unmatched pin entries are warnings
on the two RX pad signals. The separate diagnostic reference with drawn
pad sizes pairs all 37 ports on this stream. The independent pad-sizing
work remains open in #404.
[Production report](../../../../manifests/evidence/item4.analog.json) ·
[Diagnostic port comparison](../records/2026-12-11-t100504-fc4b089/ports.lvs.json)

With klt 0.10.0, both `klt lvs --check` and `--check --rerun` returned 0.
All 13 freshness checks passed. Signoff reproduced 11/22 items met and
graded analog item 4 `unmet/check_failed`. The replay commands above use
the updated request.
[Signoff record](../../../../manifests/sg13g2-serdes.signoff.json)

## Erratum (2026-12-11, PR #268, merge with main at 828fff9)

Merging PR #406 into PR #268 superseded the reference and the report of both
branches. The reference was regenerated with `gen_reference.py` from this PR's
latch and clock-buffer netlists. It now carries the 5 Ω clock-buffer returns
`Rsi1`, `Rsi2`, `Rsq1` and `Rsq2` and the 95 Ω latch return `Rsl`, each as
physical `rsil` cards. Strict production LVS was replayed with klt 0.10.0 on
this PR's routed assembly `2026-12-11-t103501-2988822`. The production verdict
is `mismatch` (exit 3); analog item 4 remains unmet (#128).

| Production input | SHA-256 |
| --- | --- |
| Routed `2026-12-11-t103501-2988822/serdes_analog_top.gds` | `f6c3d0f6d963c0ffb4f9fd7f130f6e15b50b47cee9f4a6b105b642a2f1d642f7` |
| Generated `serdes_analog_top.cir` | `2611ed8ad3711d9485ae64b3dbdfd58a6d3459112a18dad54155e021ca375eac` |
| IHP v0.3.0 `sg13g2.lvs` | `e01bcb1ec5858e8069bade8f7fd7ec28c1026fc2fd0590e8f611d3398a5bbbd7` |
| Strict `top.request.json` | `5cbf057533bafd7ba47199355f8e99875e1046a10b5791827dad7d25859b3eb9` |

The report pairs 251 of 259 devices, 171 of 177 nets and 35 of 37 pins, with
24 errors (16 `device.unmatched`, 8 `net.unmatched`). The simplified layout
holds 73 `rsil` and 17 `rppd` against 69 `RSIL`, 17 `RPPD` and 4
`IDEAL_RESISTOR` (the RX pad resistors) in the reference. The remaining
discrepancies are the same classes as the PR #406 erratum above: the four RX
pad resistors and four ESD clamps. The 600-error count of this PR's earlier
report and the 24-error count on assembly `74e6a706…` belong to their original
inputs and are not comparable with this run. Both `klt lvs --check` and
`--check --rerun` returned 0 on the new report.
[Production report](../../../../manifests/evidence/item4.analog.json)
