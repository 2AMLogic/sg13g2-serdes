# RX termination rppd p.11 window record 20261230-022237-75ad50ed-rppd-window

**Simulated sizing evidence, batch fleet.** The six deterministic p.11 window cases
(both edges x -40/27/125 °C, 1.2 V, typical ganged sections), rerun with one width
convention for the body and contact terms (issue #345). The RES library grid, the
negative control and the Monte Carlo requests were not run here.

## Convention

Both series terms are relative to the p.11 width target, 2.006 um: `rsh_rppd = S x 2.006/W`
and `rz = 17.5 x 2.006/W` ohm per contact. See the
[source note](../../../../spec/sources/rppd-tolerance-window.md).

| p11x | S (ohm/sq) | W (um) | rsh_rppd (ohm/sq) | rz at 27 °C (ohm) |
|---|---|---|---|---|
| 0 | 235 | 2.036 | 231.5373 | 17.2421 |
| 1 | 285 | 1.976 | 289.3269 | 17.7657 |

## Inputs and provenance

- Source note `spec/sources/rppd-tolerance-window.md` SHA-256 `17ec8fcb023ecfbf567ce85c05172fa07cf230b346aae789991a2853fafd4d25`
- Deck `sim/rx/pad_ac_rppd_p11win.sp` SHA-256 `5fe09773f61fbbb5006b2abdb4554419c98327b9735838b13c508ea19bd6dd9a`
- CTLE `design/rx/netlists/ctle.spice` SHA-256 `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`
- [Submitted request](pad_ac_rppd_p11win.request.json) SHA-256 `6f962af4755f5a80cd65d0bd7a1c0a7c8a967a00834bb3ef5d9f01555530bcc5`
- [Job receipt](pad_ac_rppd_p11win/batch-receipt.json) SHA-256 `212204fb325576d6be7df090455cc7f2f5b907977c862f1f60ff4572ecb1c399`
- [Run report](pad_ac_rppd_p11win.report.json) SHA-256 `69bea65e11fd12aa0d136bcb51eaa9fd894de12bb0702e7d3bc0d25678489a77`
- Executor-loaded `r3_cmc.osdi` SHA-256 `4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350`
- `cornerRES.lib` SHA-256 `2c18502104146804444a567abfe7d00520752bf75426809f9d79f40198fe9c1e`
- `cornerHBT.lib` SHA-256 `bae3d705445de8d6b8de4aa798a0e3e5e7cab617d6495d9c56473bc5377de462`
- `cornerCAP.lib` SHA-256 `4fc4a0f17ca2aef66ca38c2d2e7cead3307b69508d304ed073129565ec1c3e56`
- `cornerDIO.lib` SHA-256 `28e747e8f7437a3f539c5cc36f50c9d17c57c03ed463a4c9ee8f0a93a823fe0b`
- worker `resistors_mod.lib` SHA-256 `c2329110bcb66894936e942d4cb73fc5eb9188c5230e1bebf18f60d9b00c5c7f`
- Job `klt-sim-40ed4171c640`, ngspice 47, klt 0.10.0, runner klt 0.10.9.
- Run status **pass**: 6 units, 0 errors; all six coordinates verified unique.

## Results

Loaded differential |Zdiff| = 1/|I_diff| for a 1 V differential AC drive. The sizing screen is
90-110 ohm at 100 MHz. p11x = 0 is low-sheet/wide, 1 is high-sheet/narrow.

| p11x | T (°C) | \|Zdiff\| 100 MHz | \|Zdiff\| 5 GHz | screen | Dec 29 100 MHz | Dec 29 5 GHz | change 100 MHz | first-order contact change |
|---|---|---|---|---|---|---|---|---|
| 0 | -40 | 93.821 | 88.257 | in | 93.711 | 88.162 | +0.110 | +0.110 |
| 0 | 27 | 92.173 | 86.795 | in | 92.070 | 86.705 | +0.103 | +0.103 |
| 0 | 125 | 90.134 | 85.088 | in | 90.041 | 85.006 | +0.093 | +0.094 |
| 1 | -40 | 109.195 | 101.334 | in | 109.081 | 101.239 | +0.113 | +0.113 |
| 1 | 27 | 107.615 | 99.948 | in | 107.509 | 99.859 | +0.106 | +0.106 |
| 1 | 125 | 105.770 | 98.455 | in | 105.674 | 98.374 | +0.096 | +0.096 |

- 6 of 6 cases are inside 90-110 ohm at 100 MHz.
- Hot, low-sheet margin from 90 ohm: **+0.134 ohm** (90.134 ohm at 125 °C).

## Comparison basis

The [December 29 local replay](../20261229-080832-1e332fba-rppd-local/record.md) used the same CTLE (SHA-256 above), geometry,
request axes and limits. Its window deck differs in the contact scale (`rz = 35/W`, an absolute
width, beside a body relative to 2.006 um) and in comment lines. It ran locally under ngspice 47 and klt 0.10.0.

## Limits of this screen

- l = 0.5015 um is a simulation-only length, off the 0.005 um drawing grid. Drawing 0.500 um
  would move the hot, low-sheet pair by about -0.18 ohm and 0.505 um by about +0.41 ohm (first order).
- Page 11 gives only targets for RCRPPD and TC3NRPPD: the contact spread is unknown. +/-10 %
  contact resistance alone would move the hot pair by about +/-3.1 ohm.
- The implemented pad draws its resistors in `rsil`. This `rppd` termination is a candidate and
  R9 remains proposed.
- Schematic 50 fF pad shunts, ideal 4 ohm series elements and CTLE resistors. No SDD11 grade,
  no MOS axis, no supply sweep, no mismatch. Nothing here is measured.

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

- `sim/rx/pad_ac_rppd_p11win.sp`: the [report](pad_ac_rppd_p11win.report.json) pins `5fe09773f61fbbb5006b2abdb4554419c98327b9735838b13c508ea19bd6dd9a`.
  At `d17b22dc` it is `f79cbb24600a0984a59d5dc3becb6baae70ae92be0ef104276671b93b5aade51`.

## Erratum (2027-01-01, issue #302, PR #529)

The source note pinned under "Inputs and provenance" also changed in PR #529. It now
describes the 0.505 µm strips and gives the first-order expectations for that length. It
also adds the results simulated at 0.505 µm. The width convention and the p.11 edge values
this record takes from the note are unchanged. The pin above still identifies the note as
it stood for this run, and every figure in this record still describes the 0.5015 µm strips.

- `spec/sources/rppd-tolerance-window.md`: this record pins `17ec8fcb023ecfbf567ce85c05172fa07cf230b346aae789991a2853fafd4d25`,
  the revision at `def8738e`. At `94b6323f` it is `558fd1eb0f040bd4c8bf6826586287b0a03f721f09d87831df5f8b49cd314147`.
