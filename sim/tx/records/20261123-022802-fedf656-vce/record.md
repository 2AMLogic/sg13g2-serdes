# TX R3 per-device Vce record 20261123-022802-fedf656-vce

**Sizing evidence, not a spec result and not a measurement.** This is the R3 evidence pass of issue #242 (gate G2, row R3 of tracker #238): per-device Vce, collector and reverse-Vbe maxima, transient peaks included, over each bench family's full PVT grid including the +10 % supply (1.32 V). Nothing here is measured, and no `spec/` row is graded.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- klt: `5dbbad05ff42265c92a6f3d2f20d1bbcd2957d49`
- `tx_sizing_ffe0_bcs.sp` sha256 `600dd5436b364e09207c97e68e12a4f0e1bbdebcfd3107fe3504e181b58c3506`, `tx_sizing_ffe0_bcs.request.json` sha256 `3355c21c9d32f326980ee546791508d8a3f375986d344c8f0dc8bf213cc0173d`
- `tx_sizing_ffe0_typ.sp` sha256 `24360593f58cd5e7bfa717540efd141206b5b0f7f248f30495f1ec9647c0968a`, `tx_sizing_ffe0_typ.request.json` sha256 `03b106b815609bc010c25d868c6d8296cc802c07a25911fc67dd78550c461aa6`
- `tx_sizing_ffe0_wcs.sp` sha256 `cdb0218f3556c17712c3b45aa2dfa476af037f62c8c02164f995014002ae949a`, `tx_sizing_ffe0_wcs.request.json` sha256 `cb93ad45c7e18dafbbb6185895fef46179f9629861e43fb7728c39ac71a31b5e`
- `tx_sizing_ffe1_bcs.sp` sha256 `4fe912016a82e230aea26ad6104feffe3dfa5936cee38d29b448ec43b7269707`, `tx_sizing_ffe1_bcs.request.json` sha256 `0b7ec62999b6616d13b802ab699f9b3d4a162db0fe3c5751474eb193095ed43d`
- `tx_sizing_ffe1_typ.sp` sha256 `d1e5eb2486b47558699e1e6285e0b96ad3fa3219d7845973e2e51effb6a046dd`, `tx_sizing_ffe1_typ.request.json` sha256 `09561f8af23db2130bc102c44b06accc9c7cb763915d0581458de3dedc886238`
- `tx_sizing_ffe1_wcs.sp` sha256 `838a35d7a5dee596845ca051eac31f3eb27172e45fe3db55ed8e10acfce58a9b`, `tx_sizing_ffe1_wcs.request.json` sha256 `fafe5717e56b2c23032a23e563a054a65087b1cca0284e37be2f5ec37049b6fb`
- `tx_mos_mux2to1_cml.sp` sha256 `d2fb5ffc8337849ed1fb2d95228b30c09ac5878006eb8035aa1e36d9ffe37ba0`, `tx_mos_mux2to1_cml.request.json` sha256 `db5f3400639d5d17a914887a4ab5b23504e6680b17f1a185efe63f07e39adcf8`
- `tx_mos_ffe_en.sp` sha256 `aff84b6e7f59fb900b9e523f8df3be6a2b2b5683cac8050255c8ebe7ab9aac97`, `tx_mos_ffe_en.request.json` sha256 `3dec90f406e3447e04609f83d5cc649f66220c93fd40dd5633119b5f010d3365`
- netlist `design/tx/netlists/bias.spice` sha256 `65855605637769fa33445dfe22c55dedce04b7577ac83a211286d0336e3a47e0`
- netlist `design/tx/netlists/predriver.spice` sha256 `0108584d4e4bbe0272aecca85ad475ad71d4db36d445283a6c98549d3efe1f6d`
- netlist `design/tx/netlists/driver_ffe.spice` sha256 `874e0b5eea8d1201873fccbe623c9c2185cb569b2225813c7bcd25992b7064e8`
- netlist `design/tx/netlists/mux2to1_cml.spice` sha256 `612cb14e2bb4526e87ed79c5799034d8993f7c936f58c00f38fc622c92a22adc`
- netlist `design/tx/netlists/ffe_en.spice` sha256 `1d3f8b9d5b58779edb3aa9776a635327dc42f69739bf2ae0d920ffecff4f1094`
- the mux bench also inlines `bias` + `predriver` (main); their HBTs are the tx_sizing / ffe_en rows above -- the same cells in a loaded context.

## Run
- tx_sizing_ffe0_bcs exit=3; tx_sizing_ffe0_typ exit=3; tx_sizing_ffe0_wcs exit=3; tx_sizing_ffe1_bcs exit=3; tx_sizing_ffe1_typ exit=3; tx_sizing_ffe1_wcs exit=3; tx_mos_mux2to1_cml exit=4; tx_mos_ffe_en exit=0
- ffe0_bcs: status **fail** (6/9 corners pass, 3 fail, 0 error), backend job `klt-sim-84d27b089602`
- ffe0_typ: status **fail** (6/9 corners pass, 3 fail, 0 error), backend job `klt-sim-955af88861fc`
- ffe0_wcs: status **fail** (6/9 corners pass, 3 fail, 0 error), backend job `klt-sim-f449e44e337a`
- ffe1_bcs: status **fail** (6/9 corners pass, 3 fail, 0 error), backend job `klt-sim-a8997424f4c8`
- ffe1_typ: status **fail** (6/9 corners pass, 3 fail, 0 error), backend job `klt-sim-b07ac2465e5f`
- ffe1_wcs: status **fail** (6/9 corners pass, 3 fail, 0 error), backend job `klt-sim-4f14f92365c5`
- tx_mos_mux2to1_cml: status **error** (36/45 corners pass, 7 fail, 2 error), backend job `klt-sim-723e97841b9f`
- tx_mos_ffe_en: status **pass** (45/45 corners pass, 0 fail, 0 error), backend job `klt-sim-b1362601e2b8`

## Failing or erroring corners (kept, not dropped)

- ffe0_bcs/bcs/1.320V/-40C: fail
- ffe0_bcs/bcs/1.320V/125C: fail
- ffe0_bcs/bcs/1.320V/27C: fail
- ffe0_typ/typ/1.320V/-40C: fail
- ffe0_typ/typ/1.320V/125C: fail
- ffe0_typ/typ/1.320V/27C: fail
- ffe0_wcs/wcs/1.320V/-40C: fail
- ffe0_wcs/wcs/1.320V/125C: fail
- ffe0_wcs/wcs/1.320V/27C: fail
- ffe1_bcs/bcs/1.320V/-40C: fail
- ffe1_bcs/bcs/1.320V/125C: fail
- ffe1_bcs/bcs/1.320V/27C: fail
- ffe1_typ/typ/1.320V/-40C: fail
- ffe1_typ/typ/1.320V/125C: fail
- ffe1_typ/typ/1.320V/27C: fail
- ffe1_wcs/wcs/1.320V/-40C: fail
- ffe1_wcs/wcs/1.320V/125C: fail
- ffe1_wcs/wcs/1.320V/27C: fail
- tx_mos_mux2to1_cml/ff_bcs/1.320V/-40C: fail
- tx_mos_mux2to1_cml/fs_typ/1.320V/-40C: fail
- tx_mos_mux2to1_cml/sf_typ/1.320V/-40C: fail
- tx_mos_mux2to1_cml/sf_typ/1.320V/27C: fail
- tx_mos_mux2to1_cml/ss_wcs/1.080V/-40C: error measurement measurement 'rise_pm30mv_s' produced no value -- ngspice reported: out of interval
- tx_mos_mux2to1_cml/ss_wcs/1.080V/27C: error measurement measurement 'rise_pm30mv_s' produced no value -- ngspice reported: out of interval
- tx_mos_mux2to1_cml/ss_wcs/1.320V/-40C: fail
- tx_mos_mux2to1_cml/ss_wcs/1.320V/27C: fail
- tx_mos_mux2to1_cml/tt_typ/1.320V/-40C: fail

## HBT enumeration (design/tx/netlists/*.spice)

| cell | HBT devices | instances in tx_top | R3 Vce covered by |
|---|---|---|---|
| `bias` | 1 | 1 | tx_sizing benches; ffe_en bench (re-measured there) |
| `predriver` | 3 | 2 (6 HBTs) | tx_sizing benches (`pre_main`, `pre_post`) |
| `driver_ffe` | 12 | 1 | tx_sizing benches |
| `mux2to1_cml` | 4 | 2 (8 HBTs) | tx_mos_mux2to1_cml |
| `ffe_en` | 0 | 1 | n/a -- MOS and resistors only |
| `tx_lvl_cml2cmos` | 0 | 1 | n/a -- **no HBT, not applicable to R3 Vce**; CMOS-level evidence is G3-class, see `records/20261110-224611-4092fc2-mos/` (45/45 corners) |
| `pad_esd` | 0 | 1 | n/a -- diodes only |

- 20 unique HBT devices; 27 HBT instances in `tx_top`. The per-device table below has 24 rows: the 19 devices of the tx_sizing bench (1 bias + 3 + 3 predriver instances + 12 driver), the 4 mux HBTs, and the ffe_en bench's bias device.

## R3 per-device table (worst over each grid, transient peaks included)

Limits: collector <= 1.32 V, Vce <= 1.4 V (open-base BVCEO, DR-003), reverse Vbe <= 1.0 V. A value over its limit keeps its row -- violations are marked, not dropped, and not fixed here (out of scope of #242).

| device | vc max (V) @ corner | Vce max (V) @ corner | vbe rev max (V) @ corner |
|---|---|---|---|
| bias.qref | 1.0618 (ffe0_wcs/wcs/1.320V/-40C) | 0.9758 (ffe0_wcs/wcs/1.320V/-40C) | -0.7718 (ffe0_bcs/bcs/1.080V/125C) |
| pre_main.q1 | 1.3492 **>1.32** (ffe1_bcs/bcs/1.320V/125C) | 1.0539 (ffe1_wcs/wcs/1.320V/-40C) | -0.4759 (ffe0_bcs/bcs/1.080V/125C) |
| pre_main.q2 | 1.3491 **>1.32** (ffe1_bcs/bcs/1.320V/125C) | 1.0539 (ffe1_wcs/wcs/1.320V/-40C) | -0.4790 (ffe0_bcs/bcs/1.080V/125C) |
| pre_main.qt | 0.5196 (ffe0_bcs/bcs/1.320V/125C) | 0.4223 (ffe0_bcs/bcs/1.320V/27C) | -0.7785 (ffe0_bcs/bcs/1.080V/125C) |
| pre_post.q1 | 1.3283 **>1.32** (ffe0_wcs/wcs/1.320V/27C) | 1.0518 (ffe0_wcs/wcs/1.320V/-40C) | -0.4715 (ffe0_bcs/bcs/1.080V/125C) |
| pre_post.q2 | 1.3282 **>1.32** (ffe0_wcs/wcs/1.320V/27C) | 1.0515 (ffe0_wcs/wcs/1.320V/-40C) | -0.4759 (ffe0_bcs/bcs/1.080V/125C) |
| pre_post.qt | 0.5196 (ffe1_bcs/bcs/1.320V/125C) | 0.4223 (ffe0_bcs/bcs/1.320V/27C) | -0.7762 (ffe0_bcs/bcs/1.080V/125C) |
| driver_ffe.qm1 | 1.2961 (ffe0_bcs/bcs/1.320V/-40C) | 0.9334 (ffe0_typ/typ/1.320V/-40C) | -0.3797 (ffe1_bcs/bcs/1.320V/125C) |
| driver_ffe.qm2 | 1.2566 (ffe0_wcs/wcs/1.320V/-40C) | 0.9327 (ffe0_wcs/wcs/1.320V/-40C) | -0.3808 (ffe1_bcs/bcs/1.320V/125C) |
| driver_ffe.qtm | 0.5175 (ffe0_bcs/bcs/1.320V/125C) | 0.4242 (ffe0_wcs/wcs/1.320V/-40C) | -0.7762 (ffe0_bcs/bcs/1.080V/125C) |
| driver_ffe.qp0a | 1.2566 (ffe0_wcs/wcs/1.320V/-40C) | 0.8906 (ffe1_bcs/bcs/1.320V/-40C) | 0.2161 (ffe0_bcs/bcs/1.320V/125C) |
| driver_ffe.qp0b | 1.2961 (ffe0_bcs/bcs/1.320V/-40C) | 0.8933 (ffe1_bcs/bcs/1.320V/-40C) | 0.1966 (ffe0_bcs/bcs/1.320V/125C) |
| driver_ffe.qtp0 | 1.1248 (ffe0_bcs/bcs/1.320V/125C) | 1.1248 (ffe0_bcs/bcs/1.320V/125C) | 0.0000 (ffe0_wcs/wcs/1.080V/125C) |
| driver_ffe.qp1a | 1.2566 (ffe0_wcs/wcs/1.320V/-40C) | 0.8906 (ffe1_bcs/bcs/1.320V/-40C) | 0.2161 (ffe0_bcs/bcs/1.320V/125C) |
| driver_ffe.qp1b | 1.2961 (ffe0_bcs/bcs/1.320V/-40C) | 0.8933 (ffe1_bcs/bcs/1.320V/-40C) | 0.1966 (ffe0_bcs/bcs/1.320V/125C) |
| driver_ffe.qtp1 | 1.1248 (ffe0_bcs/bcs/1.320V/125C) | 1.1248 (ffe0_bcs/bcs/1.320V/125C) | 0.0000 (ffe0_wcs/wcs/1.080V/125C) |
| driver_ffe.qp2a | 1.2566 (ffe0_wcs/wcs/1.320V/-40C) | 0.8906 (ffe1_bcs/bcs/1.320V/-40C) | 0.2161 (ffe0_bcs/bcs/1.320V/125C) |
| driver_ffe.qp2b | 1.2961 (ffe0_bcs/bcs/1.320V/-40C) | 0.8933 (ffe1_bcs/bcs/1.320V/-40C) | 0.1966 (ffe0_bcs/bcs/1.320V/125C) |
| driver_ffe.qtp2 | 1.1248 (ffe0_bcs/bcs/1.320V/125C) | 1.1248 (ffe0_bcs/bcs/1.320V/125C) | 0.0000 (ffe0_wcs/wcs/1.080V/125C) |
| mux2to1_cml.qa1 | 1.3247 **>1.32** (tx_mos_mux2to1_cml/ss_wcs/1.320V/-40C) | 0.8876 (tx_mos_mux2to1_cml/ss_wcs/1.320V/-40C) | -0.4430 (tx_mos_mux2to1_cml/ff_bcs/1.320V/125C) |
| mux2to1_cml.qa2 | 1.3247 **>1.32** (tx_mos_mux2to1_cml/ss_wcs/1.320V/-40C) | 0.9757 (tx_mos_mux2to1_cml/fs_typ/1.320V/-40C) | -0.1430 (tx_mos_mux2to1_cml/ff_bcs/1.320V/125C) |
| mux2to1_cml.qb1 | 1.3247 **>1.32** (tx_mos_mux2to1_cml/ss_wcs/1.320V/-40C) | 0.9759 (tx_mos_mux2to1_cml/fs_typ/1.320V/-40C) | -0.1434 (tx_mos_mux2to1_cml/ff_bcs/1.320V/125C) |
| mux2to1_cml.qb2 | 1.3247 **>1.32** (tx_mos_mux2to1_cml/ss_wcs/1.320V/-40C) | 0.8878 (tx_mos_mux2to1_cml/ss_wcs/1.320V/-40C) | -0.4434 (tx_mos_mux2to1_cml/ff_bcs/1.320V/125C) |
| bias.qref@ffe_en | 1.0574 (tx_mos_ffe_en/ss_wcs/1.320V/-40C) | 0.9716 (tx_mos_ffe_en/ss_wcs/1.320V/-40C) | -0.7096 (tx_mos_ffe_en/fs_typ/1.080V/125C) |

- cells over an R3 limit in these grids: **8** (the mux collector findings at the 1.32 V supply are the known open ones, kept from `records/20261110-224611-4092fc2-mos/`; see the failing-corners list above).

## Grids and caveats

- tx_sizing (HBT set): hbt typ/bcs/wcs ganged with cap + res and the matching resistor sheet scale, one process per deck, x 1.08/1.2/1.32 V x -40/27/125 C = 9 corners per deck, x 6 decks (3 processes x FFE off / all three post slices on) = 54 corners. tx_mos (mux, ffe_en): 5 MOS process pairings x 3 supplies x 3 temperatures = 45 corners. Both include the +10 % supply (1.32 V). Mismatch/Monte Carlo is not run.
- The mux numbers cite the bench's assumed clock swing: 0.4 V per side (0.8 V differential peak-to-peak), an assumption, not a spec value (#98 is the open spec question). If #98 changes the swing, the mux rows are re-recorded after it lands, not before.
- The HBT decks' `rsil` is the behavioural stand-in with the corner sheet scale (see sim/tx/README.md); the mux and ffe_en decks use the real `r3_cmc` resistors via `osdi_preload`.
- Collector (`vc_max_*`) is per node, so devices sharing a collector node (e.g. `driver_ffe.qm2` and `driver_ffe.qp0a` at `cop`) repeat that node's value; Vce and reverse Vbe are per device.
- Inputs are ideal sources at vdd-referenced CML levels (300 mV), not a real upstream eye; the pad network per TX leg is the 4 ohm stand-in + extracted 70.66 fF pad-metal C + PDK ESD clamp diodes (issue #142).

## Erratum (2026-12-01, issue #325, PR #329)

The `design/tx/netlists/mux2to1_cml.spice` sha256 under "Pins and inputs"
above, `612cb14e2bb4526e87ed79c5799034d8993f7c936f58c00f38fc622c92a22adc`,
is the **pre-`bad094e`** revision of that netlist. Commit `bad094e`
(2026-11-23, *fix(tx): return predriver and mux loads through a series
resistor below the rail*; PR #270, merge `deee856`, 2026-11-30) changed the
mux output load, and the change is substantive, not a comment edit: `XRLp` and
`XRLn` (`w=8u l=114.3u`) returned straight to `vdd`; they now return through a
shared series resistor `XRSm` (`w=8u l=9.143u`) to a new node `vlm` below the
rail. The only other changed line is the `** sch_path:` header comment.

    -XRLp vdd outp vss rsil w=8u l=114.3u m=1 b=0
    -XRLn vdd outn vss rsil w=8u l=114.3u m=1 b=0
    +XRSm vdd vlm vss rsil w=8u l=9.143u m=1 b=0
    +XRLp vlm outp vss rsil w=8u l=114.3u m=1 b=0
    +XRLn vlm outn vss rsil w=8u l=114.3u m=1 b=0

Cited -> committed (`main` at `6c9a956`):

- `design/tx/netlists/mux2to1_cml.spice`: `612cb14e2bb4526e87ed79c5799034d8993f7c936f58c00f38fc622c92a22adc` -> `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f`

`bad094e` is the last commit to touch the netlist. The citation above is left
as recorded.

This record reports no mux output swing. Its mux figures are the four
`mux2to1_cml.qa1` / `qa2` / `qb1` / `qb2` rows of the R3 per-device table, and
they are **superseded by `records/20261123-211956-ee22e3c-vce/`**, which names
this record as its baseline ("no load series resistor") and records the same
table at the committed netlists with the mux `RSm` added. This record ->
`ee22e3c-vce`, in the `qa1` / `qa2` / `qb1` / `qb2` order:

- collector max: 1.3247 V **>1.32** on all four rows at
  `ss_wcs/1.320V/-40C` -> 1.3185 / 1.3184 / 1.3185 / 1.3184 V at the same
  corner, all under the 1.32 V limit.
- Vce max: 0.8876 / 0.9757 / 0.9759 / 0.8878 V -> 0.8834 / 0.9489 / 0.9491 /
  0.8837 V.
- reverse Vbe max: -0.4430 / -0.1430 / -0.1434 / -0.4434 V -> -0.4440 /
  -0.1440 / -0.1443 / -0.4443 V.
- mux corner status: 36/45 pass, 7 fail, 2 error -> 43/45 pass, 0 fail, 2
  error (the same two `ss_wcs/1.080V` rise-time errors).

The superseding run is not a netlist-only A/B: its bench deck is
`e358b401aeb438ea9e4913d7faebb001db145887919cc170f9f13ea1ffb8f639` against
this record's `d2fb5ffc8337849ed1fb2d95228b30c09ac5878006eb8035aa1e36d9ffe37ba0`
(changed in the same commit: its inlined mux gained the same `XRSm`, its
inlined predriver a series `XRS`). The clock swing is the bench's assumed
0.4 V in both runs.

This Erratum covers the `mux2to1_cml.spice` citation only. The
`predriver.spice` citation above
(`0108584d4e4bbe0272aecca85ad475ad71d4db36d445283a6c98549d3efe1f6d`; committed
`7560c58c40f02776081d1eb27b67d3373c5750c9abd18d81932261b45b32f331`) is
likewise the pre-`bad094e` revision: the four `pre_main` / `pre_post` rows
this record marks **>1.32** are re-recorded under the limit in
`ee22e3c-vce`, whose "cells over an R3 limit" count is 0 against this record's
8 (those four plus the four mux rows). That citation is tracked in #328.

Nothing was re-simulated and no number in this record changes. The original
text above is unchanged.

## Erratum (2026-12-01, issue #328)

The `design/tx/netlists/predriver.spice` sha256 under "Pins and inputs"
above, `0108584d4e4bbe0272aecca85ad475ad71d4db36d445283a6c98549d3efe1f6d`,
is the **pre-`bad094e`** revision of that netlist. Commit `bad094e`
(2026-11-23, *fix(tx): return predriver and mux loads through a series
resistor below the rail*; PR #270, merge `deee856`, 2026-11-30) changed the
predriver load, and the change is substantive, not a comment edit: `XRL1` and
`XRL2` (`w=8u l=68.57u`) returned straight to `vdd`; they now return through a
shared series resistor `XRS` (`w=8u l=11.43u`, 10 ohm) to a new node `vl` below
the rail. The only other changed line is the `** sch_path:` header comment.

    -XRL1 vdd outp vss rsil w=8u l=68.57u m=1 b=0
    -XRL2 vdd outn vss rsil w=8u l=68.57u m=1 b=0
    +XRS vdd vl vss rsil w=8u l=11.43u m=1 b=0
    +XRL1 vl outp vss rsil w=8u l=68.57u m=1 b=0
    +XRL2 vl outn vss rsil w=8u l=68.57u m=1 b=0

Cited -> committed (`main` at `6c9a956`):

- `design/tx/netlists/predriver.spice`: `0108584d4e4bbe0272aecca85ad475ad71d4db36d445283a6c98549d3efe1f6d` -> `7560c58c40f02776081d1eb27b67d3373c5750c9abd18d81932261b45b32f331`

`bad094e` is the last commit to touch the netlist. The citation above is left
as recorded.

This record reports no output swing or edge figure. Its predriver figures are
the six `pre_main.q1` / `q2` / `qt` and `pre_post.q1` / `q2` / `qt` rows of
the R3 per-device table, and they are **superseded by
`records/20261123-211956-ee22e3c-vce/`**, which names this record as its
baseline ("no load series resistor") and records the same table at the
committed netlists. This record -> `ee22e3c-vce`, in the table's row order:

- **Superseded.** Collector max: `pre_main.q1` 1.3492 V **>1.32** ->
  1.3113 V (`ffe1_wcs/wcs/1.320V/-40C`); `pre_main.q2` 1.3491 V **>1.32** ->
  1.2772 V (same corner); `pre_main.qt` 0.5196 V -> 0.5187 V
  (`ffe1_bcs/bcs/1.320V/125C`); `pre_post.q1` 1.3283 V **>1.32** -> 1.3109 V
  (`ffe1_wcs/wcs/1.320V/-40C`); `pre_post.q2` 1.3282 V **>1.32** -> 1.2798 V
  (`ffe0_wcs/wcs/1.320V/-40C`); `pre_post.qt` 0.5196 V -> 0.5187 V
  (`ffe1_bcs/bcs/1.320V/125C`). All six are under the 1.32 V limit at the
  committed netlist; the four **>1.32** marks describe the old load.
- **Superseded.** Vce max: `pre_main.q1` 1.0539 V -> 1.0085 V and
  `pre_main.q2` 1.0539 V -> 1.0086 V (`ffe1_wcs/wcs/1.200V/-40C`);
  `pre_main.qt` 0.4223 V -> 0.4220 V and `pre_post.qt` 0.4223 V -> 0.4220 V
  (`ffe0_bcs/bcs/1.320V/27C`); `pre_post.q1` 1.0518 V -> 1.0102 V and
  `pre_post.q2` 1.0515 V -> 1.0094 V (`ffe0_wcs/wcs/1.200V/-40C`).
- **Superseded.** Reverse Vbe max: `pre_main.q1` -0.4759 V -> -0.4766 V;
  `pre_main.q2` -0.4790 V -> -0.4792 V; `pre_main.qt` -0.7785 V -> -0.7782 V;
  `pre_post.q1` -0.4715 V -> -0.4721 V; `pre_post.q2` -0.4759 V -> -0.4759 V;
  `pre_post.qt` -0.7762 V -> -0.7760 V (all at `ffe0_bcs/bcs/1.080V/125C` in
  both records).
- **Superseded.** "cells over an R3 limit in these grids: **8**" -> **0**.
  The four predriver cells are the **>1.32** rows above. The other four are
  the `mux2to1_cml.q*` rows, which belong to the `mux2to1_cml.spice` citation
  and to #325, not to this Erratum.
- **Superseded.** tx_sizing deck status: the six `status **fail**` (6/9
  corners) lines -> six `status **pass**` (9/9), and the 18 tx_sizing failing
  corners listed above (all at 1.32 V) -> none; `ee22e3c-vce`'s
  failing-or-erroring list holds only the two
  `tx_mos_mux2to1_cml/ss_wcs/1.080V` rise-time errors.

The superseding run is close to a netlist-only A/B for the six tx_sizing
decks: the same klt build (`5dbbad05`), identical `.request.json` sha256
values, the same pad network, and only the `.sp` decks differ, changed in the
same commit so that the inlined predriver carries the same `XRS`. The inlined
predriver of the mux bench (the last "Pins and inputs" line, line 21) gained
the same `XRS` in the same commit.

The `mux2to1_cml.spice` citation under "Pins and inputs" above
(`612cb14e2bb4526e87ed79c5799034d8993f7c936f58c00f38fc622c92a22adc`) is
likewise the pre-`bad094e` revision of that netlist. It is the subject of
#325 (PR #329), whose Erratum on this record covers that citation only and
points to #328 for this one. PR #329 had not landed when this was written;
the two Errata are independent, and this one does not edit its text.

No predriver figure in this record is held to stand against the committed
netlist. Nothing was re-simulated, no number in this record changes, and no
spec is relaxed. The original text above is unchanged.

## Erratum (2026-12-27, issue #336, PR #491, commit 5689840b)

The `design/tx/netlists/mux2to1_cml.spice` sha256 `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` and the `sim/tx/tx_mos_mux2to1_cml.sp` sha256 `e358b401aeb438ea9e4913d7faebb001db145887919cc170f9f13ea1ffb8f639` cited in this record are the **8 µm** revisions: both second-inverter NMOS devices of `mux2to1_cml` were `w=8u`. Commit `5689840b` (2026-12-27, *fix(tx): adopt the 6 µm second-inverter NMOS in the mux cell*; issue #336, the operator ruling of 2026-12-03 on DR-015) narrows `XMN2a` and `XMN2b` to 6 µm. The change is substantive, not a comment edit; no other device changes. The only other changed lines are header comments (a new `** klt-netlist-inputs:` line and the `** sch_path:` / `** sym_path:` paths).

    -XMN2a sqa mida vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2a sqa mida vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1
    -XMN2b sqb midb vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2b sqb midb vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1

Cited -> committed (`5689840b`):

- `design/tx/netlists/mux2to1_cml.spice`: `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` -> `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e`
- `sim/tx/tx_mos_mux2to1_cml.sp`: `e358b401aeb438ea9e4913d7faebb001db145887919cc170f9f13ea1ffb8f639` -> `7e93ec589aafe11a67d77cf2d41a6556f2f5bb1e1d688bd24edcb789aa01b9de`

The mux collector, reverse-Vbe and Vce cards in request `db5f3400639d5d17a914887a4ab5b23504e6680b17f1a185efe63f07e39adcf8` all measure 6–10 ns. This record's 8 µm mux with a direct load return to `vdd` reached 1.32470 V on `outn` in that window at `ss_wcs/1.320V/-40C`. The later 8 µm run with the series load return reached 1.31848 V on `outn` over 6–10 ns. At the same corner, the [numerical-bound record](../20261201-005047-addc0c5-mux-vc-bound/record.md) measured 1.32158 V on `outp` during 0–2 ns of startup on the 8 µm series-return deck.

The 6 µm cell's corresponding maxima over the same 45 corners are in `records/20261227-162959-0ad7e272-mux-w6-pvt/`: worst collector peak 1299.58 mV (`sf_typ/1.320V/-40C`), worst reverse Vbe -147.375 mV, worst Vce 954.99 mV, 0 corners over any limit, with the collector peak 4.99 to 31.42 mV below its paired 8 µm control at every corner. Both widths in that comparison use the series load return, the same 6–10 ns window and a 0 V ammeter in each tail. The `tx_lvl_cml2cmos` and `ffe_en` figures are unaffected.

Nothing in this record was re-simulated and no number in it changes. The original text is left as recorded.

## Erratum (2026-12-31, issue #520)

Issue #520 widens the first squarer inverter of `mux2to1_cml` (`XMP1a`/`XMP1b` 8 to 12 µm, `XMN1a`/`XMN1b` 4 to 6 µm), so the following pinned inputs changed. The change is substantive.

- `design/tx/netlists/mux2to1_cml.spice`: `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e` -> `b3642d0421fc2cd406e0d3da4fb4b4382678f87d8e8e5e651afb8fa7eee55da6`
- `sim/tx/tx_mos_mux2to1_cml.sp`: `7e93ec589aafe11a67d77cf2d41a6556f2f5bb1e1d688bd24edcb789aa01b9de` -> `ec581e106ec32770940848d15cb248b4ad1c8b77b21033e5e5ed3601615a6a00`

The figures in this record describe the cell and files as they were at its cited hashes. Nothing here was re-simulated and the original text is unchanged. Evidence for the current cell at 0.400 Vpp is in `sim/tx/records/20261231-074500-30b4148a-mux-inv1/`.

## Erratum (2027-01-01, issue #338, PR #524)

- `sim/tx/tx_mos_mux2to1_cml.request.json`
  - Cited SHA-256 at `470a7178`
    `db5f3400639d5d17a914887a4ab5b23504e6680b17f1a185efe63f07e39adcf8`
  - SHA-256 at `8e788157`
    `25d63c41c0f9f7deb09b31c8384ee47b801d1cd65322a16969b5b8782a7c2e45`

The archived klt report lists `limits: null` for all four `vce_max_mux_*`
measurements. The per-device table above applied the 1.4 V limit to the
mux readings separately, after simulation.

With PR #524, klt enforces a 1.4 V maximum Vce on each mux HBT over
6–10 ns. The archived results and statuses still describe the cited inputs.
The [range study](../20270101-054000-470a7178-mux-r3-range/record.md)
reports the new runs.
