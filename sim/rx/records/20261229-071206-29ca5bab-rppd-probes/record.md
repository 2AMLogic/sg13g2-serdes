# R9 hot-edge replay and single-leg probe

At 125 °C, 1.2 V and the low-sheet/wide p.11 edge, the same schematic
termination bench crosses the proposed 90 Ω floor when its CTLE load
changes. Each value below is a simulated magnitude at 100 MHz under 1 V
differential AC drive. The deterministic legs are symmetric.

| CTLE SHA-256 prefix | Circuit and case | Pad current (A) | Impedance (Ω) | klt grade |
|---|---|---:|---:|---|
| `38acd492` | December 7, `adfe6f6` | 0.0111142 | 89.975 | below floor |
| `9fea193a` | December 29, reviewed head `a1ecf78a` | 0.0111061 | 90.041 | in window |

The revised circuit clears the floor by 0.041 Ω at this point. Both
reports identify the same top-level deck (`cb100c81…`). The December 7
27-point library grid and six-point window grid describe the earlier CTLE.
The corresponding full runs on the revised CTLE await a fleet submitter.
Production margin remains indeterminate. [December 7 window report](../20261207-070856-adfe6f6-rppd-corners/pad_ac_rppd_p11win.report.json) ·
[Revised hot-edge request](pad_ac_rppd_p11win.request.json) · [Report](pad_ac_rppd_p11win.report.json)

## Mismatch probe

At `29ca5bab` the mismatch deck adds a 0 V ammeter in series with the
positive termination resistor. Draw 0 of the low-sheet edge gives
0.0109319 A in that branch, or **45.738 Ω** for a 0.5 V leg excitation.
The differential current remains 0.0109431 A (91.382 Ω), the same value
as the earlier draw at the same seed. This checks the new readout on one
device. The mean and variance comparison requires 100 draws at each edge.
[Mismatch request](pad_ac_rppd_mm.request.json) · [Report](pad_ac_rppd_mm.report.json) ·
[Earlier draw](../20261229-030918-3f89b4b5-rppd-mc-check/one-case/pad_ac_rppd_mm.report.json) ·
[Single-leg reference calculation](../../../../spec/sources/rppd-tolerance-window.md)

Both local runs completed with zero simulation errors using klt 0.10.0,
ngspice 47 and the pinned IHP SG13G2 v0.3.0 PDK. Both reports identify
the loaded `r3_cmc.osdi` as
`4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350`
and the included CTLE as
`9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`.
The revised mismatch deck is
`8fef9521157cc4a1c5dad68c4a7329be03a45f8320014f3b26ed3a843d4702d5`.
[Exit codes](exit-codes.txt)

To reproduce, use a checkout containing this record and the deck hashes
above. From the repository root, run

```sh
source scripts/env.sh
cd sim/rx/records/20261229-071206-29ca5bab-rppd-probes
klt sim --backend local --format json pad_ac_rppd_p11win.request.json
klt sim --backend local --format json pad_ac_rppd_mm.request.json
```

The full fleet requests expand to 27 library cases, six window cases,
one deterministic negative control, 200 edge-mismatch draws and 100 hot
nominal global-sheet draws. This Codex worker lacks the
`batch-runner-submit` profile. No campaign launched in this session.
On a provisioned host, `source scripts/env.sh && sim/rx/run_rppd_corners.sh`
submits all five requests and archives the results together. The existing
[negative control](../20261229-030918-3f89b4b5-rppd-mc-check/record.md)
covers the local executor. The fleet control, fleet model digest and
both populations remain open.

## Erratum (2026-12-30, issue #345, PR #506)

The archived [window report](pad_ac_rppd_p11win.report.json) and
[mismatch report](pad_ac_rppd_mm.report.json) pin the earlier mixed-width
circuit. The revised decks at `75ad50ed` scale both series terms relative to
the p.11 target width.

| Input | As-run SHA-256 | SHA-256 at `75ad50ed` |
|---|---|---|
| `sim/rx/pad_ac_rppd_p11win.sp` | `cb100c81121870840e03e653bda7b3c0a7206c4a57189eaa06750ad4835083ff` | `5fe09773f61fbbb5006b2abdb4554419c98327b9735838b13c508ea19bd6dd9a` |
| `sim/rx/pad_ac_rppd_mm.sp` | `8fef9521157cc4a1c5dad68c4a7329be03a45f8320014f3b26ed3a843d4702d5` | `a709ad9f617ea427c6dc283f624ce4b64f1f1db9450c740fa9cf9c5b64047a7d` |

The hot-edge values of 89.975 Ω and 90.041 Ω and the mismatch draw's
45.738 Ω leg resistance and 91.382 Ω differential impedance describe the
earlier circuit. The [six-case fleet record](../20261230-022237-75ad50ed-rppd-window/record.md)
covers the revised deterministic window.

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

- `sim/rx/pad_ac_rppd_mm.sp`: the [report](pad_ac_rppd_mm.report.json) pins `8fef9521157cc4a1c5dad68c4a7329be03a45f8320014f3b26ed3a843d4702d5`. This record also cites `a709ad9f617ea427c6dc283f624ce4b64f1f1db9450c740fa9cf9c5b64047a7d`, its hash at `75ad50ed`.
  At `d17b22dc` it is `4ecdbd686c0aad81e1f90d71c1b736d6ce6a436f5d4625c30af8473842d69297`.
- `sim/rx/pad_ac_rppd_p11win.sp`: the [report](pad_ac_rppd_p11win.report.json) pins `cb100c81121870840e03e653bda7b3c0a7206c4a57189eaa06750ad4835083ff`. This record also cites `5fe09773f61fbbb5006b2abdb4554419c98327b9735838b13c508ea19bd6dd9a`, its hash at `75ad50ed`.
  At `d17b22dc` it is `f79cbb24600a0984a59d5dc3becb6baae70ae92be0ef104276671b93b5aade51`.
