# R9 differential-probe control and Monte Carlo rerun attempt

**The deterministic negative control detected the seeded termination fault.**
On the revised CTLE at `3f89b4b5`, opening one of two parallel strips on the
negative leg gives **130.43 Ω** differential at 100 MHz. The positive-only
probe reads **97.83 Ω** on the same device. The 90–110 Ω grade rejects the
differential result as required. Both full Monte Carlo submissions stopped
before launch. This record supplies no edge distribution, yield or production
margin. [R9 source and contact-sensitivity derivation](../../../../spec/sources/rppd-tolerance-window.md)

## Single-case simulations

Local ngspice 47, klt 0.10.0, pinned IHP SG13G2 v0.3.0, 125 °C and 1.2 V.
Each simulation uses the committed production deck. The two diagnostic
requests set `monte_carlo.n = 1`, retain seed 20261207 and select only the
low-sheet edge for local mismatch. Full-size requests are in `sim/rx/`.

| Case | 100 MHz differential impedance | klt exit | Evidence |
|---|---:|---:|---|
| Typical sections, negative-leg strip open | 130.43 Ω | 3, high-side failure as specified | [Control report](one-case/pad_ac_rppd_control.report.json) |
| `res_typ_mismatch`, p.11 low-sheet edge, draw 0 | 91.38 Ω | 0 | [Request](one-case/pad_ac_rppd_mm.request.json) · [Report](one-case/pad_ac_rppd_mm.report.json) |
| `res_typ_stat`, nominal sheet, draw 0 | 98.85 Ω | 0 | [Request](one-case/pad_ac_rppd_stat.request.json) · [Report](one-case/pad_ac_rppd_stat.report.json) |

The fault is applied only to `XRtn` (`m=1`). `XRtp` retains `m=2`.
The shared Monte Carlo probe computes `(I(Vip) − I(Vin))/2` before taking
the magnitude. Against the 1 V differential excitation the control reads
0.00766709 A, below the lower current limit of 1/110 A. The positive-only
current is 0.0102213 A. Both are in the same control report. The control
and diagnostic runs each had zero simulator errors.

Each report identifies the loaded `r3_cmc.osdi` as SHA-256
`4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350`
and the included `design/rx/netlists/ctle.spice` as
`9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`.
The corrected mismatch deck is
`882585a5febc6057c2e0e663ebfd82f84b9a8e85847788684132832b57dd00d9`.
The December 7 mismatch report pins the earlier positive-only deck
`cb100c81121870840e03e653bda7b3c0a7206c4a57189eaa06750ad4835083ff`.
These loaded-model pins apply to the local executor. A fleet rerun needs
its own reported digest. [December 7 record and Erratum 5](../20261207-070856-adfe6f6-rppd-corners/record.md)

To reproduce the three single-case runs, use the repository toolchain at
`3f89b4b5` and start in the repository root.

```sh
source scripts/env.sh
cd sim/rx
klt sim --backend local --format json pad_ac_rppd_control.request.json
cd records/20261229-030918-3f89b4b5-rppd-mc-check/one-case
klt sim --backend local --format json pad_ac_rppd_mm.request.json
klt sim --backend local --format json pad_ac_rppd_stat.request.json
```

## Full campaigns

Both requests keep seed 20261207 and typical HBT/CAP/DIO sections at hot
nominal supply. The mismatch request specifies 100 draws on each p.11 edge.
The global-sheet request specifies 100 draws on the nominal deck. They
sample different effects and neither is combined with BCS/WCS. Historical
December 7 runs had no deterministic negative control. The current mismatch
card's single-leg mean/variance check also remains open.

From `sim/rx` both submitted commands used
`klt sim --backend batch --portable-paths --format json --wait-for-capacity 900`
with the corresponding full-size `.request.json`. The worker lacked the
`batch-runner-submit` profile. Both commands exited 1 during input staging
and produced no fleet report. [Mismatch submission](pad_ac_rppd_mm.stderr.txt) · [Global-sheet submission](pad_ac_rppd_stat.stderr.txt) · [Exit codes](exit-codes.txt)

All impedance figures here are simulated. The original hot, low-sheet
deterministic case remains 89.97 Ω against the 90 Ω floor.

## Erratum (2026-12-30, issue #345, PR #506)

The [mismatch report](one-case/pad_ac_rppd_mm.report.json) pins
`sim/rx/pad_ac_rppd_mm.sp` at SHA-256
`882585a5febc6057c2e0e663ebfd82f84b9a8e85847788684132832b57dd00d9`.
At `75ad50ed` the deck's SHA-256 is
`a709ad9f617ea427c6dc283f624ce4b64f1f1db9450c740fa9cf9c5b64047a7d`.
The 91.38 Ω mismatch draw above describes the earlier mixed-width circuit.
The new deck scales both terms relative to the p.11 target width. The
[six-case fleet record](../20261230-022237-75ad50ed-rppd-window/record.md)
covers the deterministic window. The mismatch draw remains historical.

## Erratum: strips drawn on the 5 nm grid (2027-01-01, issue #302)

`sim/rx/tools/gen_requests.py` now draws each termination strip at `l = 0.505u`, 101 steps
of the 5 nm drawing grid. The earlier `l = 0.5015u` fell between grid points. The length
changed in commit `d78bbba9`, and `d17b22dc` regenerated the decks on top of `main`.
This changes a circuit value (DR-016 item 3), so the figures in this record describe the
0.5015 µm strips. The on-grid fleet results at 0.505 µm are in
[20270101-202208-0e74dafc-rppd-corners](../20270101-202208-0e74dafc-rppd-corners/record.md): the 27-corner grid,
the six p.11 window cases, the negative control and both Monte Carlo populations.
An earlier submission the same day, [20270101-175353-d17b22dc-rppd-corners](../20270101-175353-d17b22dc-rppd-corners/record.md),
ran only the window and mismatch jobs. Its other three requests stopped on fleet capacity.

- `sim/rx/pad_ac_rppd_control.sp`: the [report](one-case/pad_ac_rppd_control.report.json) pins `1ffc5846d74eedaa09090b37a7af3ac63dadc912408d0d0358d9f0a524deff64`.
  At `d17b22dc` it is `1d29dfc080a9540fc35a579f77bb558a7b558416c16c5cfc4eb4cacfe4d37fc2`.
- `sim/rx/pad_ac_rppd_mm.sp`: the [report](one-case/pad_ac_rppd_mm.report.json) pins `882585a5febc6057c2e0e663ebfd82f84b9a8e85847788684132832b57dd00d9`. This record also cites `a709ad9f617ea427c6dc283f624ce4b64f1f1db9450c740fa9cf9c5b64047a7d`, its hash at `75ad50ed`.
  At `d17b22dc` it is `4ecdbd686c0aad81e1f90d71c1b736d6ce6a436f5d4625c30af8473842d69297`.
- `sim/rx/pad_ac_rppd_stat.sp`: the [report](one-case/pad_ac_rppd_stat.report.json) pins `f7c6ad7a4c6c7546059330c5690eec0a1c857852302b55c88ff51c352547a05c`.
  At `d17b22dc` it is `548d96286511c86689084eddf6fa57c32853a449a04ca00b80158c5c4b8f32a1`.
