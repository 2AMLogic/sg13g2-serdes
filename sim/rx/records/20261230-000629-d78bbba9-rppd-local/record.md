# RX termination rppd corner record 20261230-000629-d78bbba9-rppd-local

**Local diagnostic.** The fleet campaign and its loaded model digest remain open.

**Simulated sizing evidence.** The tables report the loaded pad impedance magnitude
at 0.1 and 5 GHz. Each window edge combines a p.11 sheet limit with the opposite width limit, applied to body and contact terms, at a
fixed strip length. Page 11 gives no length-delta limits and the model uses `xl = 0`.
[R9 source note](../../../../spec/sources/rppd-tolerance-window.md).

## Sheet-resistance inputs

| source | rsh_rppd (ohm/sq) | vs 260 |
|---|---|---|
| PDK process spec Rev. 1.2 p.11 s.2.8 (RSRPPD min/target/max) | 235 / 260 / 285 | -9.62 % / +9.62 % |
| cornerRES.lib sections res_bcs/res_typ/res_wcs | 234.0 / 260.0 / 286.0 | -10.00 % / +10.00 % |
| [DR-016](https://github.com/2AMLogic/sg13g2-serdes/blob/2a8069f7315b6eba1ae57a87d31c2f9f3eca85df/spec/decisions/DR-016-ratification-scope.md#L67-L71) (formerly DR-014 in PR #47) | -- | about -10.5 % / +11.8 % for the sheet term over -40..125 C |

The sheet-temperature calculation uses the p.11 limits and nominal coefficients,
the quadratic law on p.24 (A.af) and the compact model's 27 °C reference.

## Repository pins

- Intended PDK IHP-GmbH/IHP-Open-PDK v0.3.0, tarball SHA-256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc` (sim/pdk.json)
- Reference klt commit `9152898a2cde84ba0ec2d95b1053ba3274053108` (layout/toolchain.json)
- Bench bodies and requests come from `sim/rx/tools/gen_requests.py`.
  The decks inline the termination and include the CTLE from `design/rx/netlists/`.
  Each archived request resolves its deck relative to this directory.

To reproduce from this directory after sourcing `scripts/env.sh` at the repository root,
run `OMP_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE klt sim --backend local --portable-paths
--format json <name>.request.json` for each archived request. Exit 3 records a limit miss.
Verify the archived inputs and reports with `sha256sum -c inputs-and-reports.sha256`.

## Runs

With 1 V differential drive, the 90–110 Ω sizing window at 0.1 GHz corresponds to
1/110 ≤ |I_diff| ≤ 1/90 A. The 5 GHz point characterizes the loaded pad.

### pad_ac_rppd

- pad_ac_rppd exit=0
- [Submitted request](pad_ac_rppd.request.json) · [Local checksums](inputs-and-reports.sha256). Verified CTLE SHA-256 `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`.
- Status **pass** (27/27 corners pass, 0 errors).
- [Run report](pad_ac_rppd.report.json) · local ngspice 47, klt 0.10.0, PDK version field unreported.
- Reported 0.1 GHz current limits: 0.009090909–0.011111111 A. Measurement verdict: **pass**.
- Source cornerRES.lib SHA-256 `2c18502104146804444a567abfe7d00520752bf75426809f9d79f40198fe9c1e`.
- r3_cmc.osdi SHA-256 `4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350`.

### pad_ac_rppd_p11win

- pad_ac_rppd_p11win exit=0
- [Submitted request](pad_ac_rppd_p11win.request.json) · [Local checksums](inputs-and-reports.sha256). Verified CTLE SHA-256 `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`.
- Status **pass** (6/6 corners pass, 0 errors).
- [Run report](pad_ac_rppd_p11win.report.json) · local ngspice 47, klt 0.10.0, PDK version field unreported.
- Reported 0.1 GHz current limits: 0.009090909–0.011111111 A. Measurement verdict: **pass**.
- Source cornerRES.lib SHA-256 `2c18502104146804444a567abfe7d00520752bf75426809f9d79f40198fe9c1e`.
- r3_cmc.osdi SHA-256 `4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350`.

## Bench

The two ideal 50 ohm legs of `design/rx/netlists/rx_term_pad.spice` are replaced by PDK
`rppd` instances (r3_cmc OSDI via `osdi_preload`, as on the TX MOS benches): w=2u,
l=0.505u, m=2 parallel strips. The model's resistance is R_side = (2*rz + rsh*l/(w+0.012 um))/m,
with the terminal resistance rz = 35 ohm·um / w = 17.5 ohm per contact (RCRPPD p.11, model
`rzspec`), two contacts per strip, m strips in parallel,
which gives 50.129 ohm per side at rsh = 260 (first order),
100.258 ohm differential at rsh = 260. At the model's target contact
resistance, the channel term is 65.1 % of the finished resistor, so a +-10 % rsh
move shifts it by about that fraction of 10 %. rc's own process spread is unquantified
(RCRPPD is Target-only on p.11), so this is not an as-built span claim. w = 2 um is the p.11 precision recommendation; the layout minimums (0.50 um
width and SalBlock length) are met. This resistor family retains the schematic pad network:
PLACEHOLDER 50 fF pad capacitance, ideal 4 ohm series elements, ideal
CTLE-internal resistors, code-0 CTLE hanging on the pad. |Zdiff| = 1/|I_diff| for a
1 V differential AC drive. R9's DC limit still needs pad-level DC results over the specified corners.

The `rppd` legs are a candidate termination. The assembled pad draws `Rtp/Rtn` and `Rsp/Rsn` in `rsil`.

### Grid over the RES library corners (27 points)

RES corner as the named process axis, ganged with the same-index HBT/CAP/DIO sections
(hbt_typ/bcs/wcs + cap_typ/bcs/wcs + dio_tt/ff/ss) x 1.08/1.2/1.32 V x -40/27/125 C.
First-look comparison with R9's draft target: 100 ohm differential +-10 %, i.e.
|Zdiff| in 90-110 ohm at the 0.1 GHz point.

| corner | \|Zdiff\| 0.1 GHz (ohm) | \|Zdiff\| 5 GHz (ohm) | R9 draft window (0.1 GHz) |
|---|---|---|---|
| res_typ/1.080V/-40C | 101.8 | 95.4 | in |
| res_typ/1.080V/27C | 100.2 | 93.8 | in |
| res_typ/1.080V/125C | 98.3 | 92.2 | in |
| res_typ/1.200V/-40C | 101.8 | 95.1 | in |
| res_typ/1.200V/27C | 100.2 | 93.7 | in |
| res_typ/1.200V/125C | 98.3 | 92.1 | in |
| res_typ/1.320V/-40C | 101.8 | 95.0 | in |
| res_typ/1.320V/27C | 100.2 | 93.7 | in |
| res_typ/1.320V/125C | 98.3 | 92.1 | in |
| res_bcs/1.080V/-40C | 95.4 | 90.1 | in |
| res_bcs/1.080V/27C | 93.7 | 88.4 | in |
| res_bcs/1.080V/125C | 91.7 | 86.6 | in |
| res_bcs/1.200V/-40C | 95.4 | 89.8 | in |
| res_bcs/1.200V/27C | 93.7 | 88.3 | in |
| res_bcs/1.200V/125C | 91.7 | 86.6 | in |
| res_bcs/1.320V/-40C | 95.4 | 89.7 | in |
| res_bcs/1.320V/27C | 93.7 | 88.3 | in |
| res_bcs/1.320V/125C | 91.7 | 86.6 | in |
| res_wcs/1.080V/-40C | 108.3 | 100.6 | in |
| res_wcs/1.080V/27C | 106.7 | 99.1 | in |
| res_wcs/1.080V/125C | 104.9 | 97.5 | in |
| res_wcs/1.200V/-40C | 108.3 | 100.3 | in |
| res_wcs/1.200V/27C | 106.7 | 98.9 | in |
| res_wcs/1.200V/125C | 104.9 | 97.4 | in |
| res_wcs/1.320V/-40C | 108.3 | 100.2 | in |
| res_wcs/1.320V/27C | 106.7 | 98.9 | in |
| res_wcs/1.320V/125C | 104.9 | 97.4 | in |

- Corners inside the R9 draft window at 0.1 GHz: 27 of 27.
- Span at 0.1 GHz: 91.7 ohm (-8.6 %) at res_bcs/1.320V/125C to 108.3 ohm (+8.0 %) at res_wcs/1.080V/-40C.
- Span at 5 GHz: 86.6 to 100.6 ohm.

### p.11 channel edges over temperature

Same circuit, typical ganged sections and nominal supply. Each edge pairs a p.11
sheet limit with the opposite width limit (strip width 2.036 um at the low-sheet edge,
1.976 um at the high-sheet edge) and applies that width to BOTH series terms:
the body is `rsh_rppd` = 231.537 / 289.327 ohm/sq (width delta folded, as in the
source note) and the contact term is the instance `rzspec` scaled so that
rz = 35 ohm·um / (edge width) (RCRPPD is per um of width). The shipped card fixes the
model's xw at 0.006 um across the library corners. Contact spread beyond that width
scaling and correlation of the sheet and width limits are unknown.

| corner | rsh_rppd (ohm/sq) | rz per contact (ohm) | \|Zdiff\| 0.1 GHz (ohm) | \|Zdiff\| 5 GHz (ohm) |
|---|---|---|---|---|
| res_typ_p11win/novdd/-40C/params:p11x=0 | 231.537 | 17.191 | 94.110 | 88.5 |
| res_typ_p11win/novdd/-40C/params:p11x=1 | 289.327 | 17.713 | 109.580 | 101.7 |
| res_typ_p11win/novdd/27C/params:p11x=0 | 231.537 | 17.191 | 92.472 | 87.1 |
| res_typ_p11win/novdd/27C/params:p11x=1 | 289.327 | 17.713 | 108.012 | 100.3 |
| res_typ_p11win/novdd/125C/params:p11x=0 | 231.537 | 17.191 | 90.451 | 85.4 |
| res_typ_p11win/novdd/125C/params:p11x=1 | 289.327 | 17.713 | 106.187 | 98.8 |

The hot, low-sheet edge simulates at 90.451 Ω at 0.1 GHz (+0.451 Ω relative to the 90 Ω floor). At 125 °C the two legs contribute 31.18 Ω of contact resistance at the target coefficients.
To first order, +1% in RCRPPD moves the pair by +0.312 Ω. +1% in |TC3NRPPD| moves it by -0.032 Ω. Page 11 gives only targets for both. The total uncertainty and governing temperature across production therefore have no bound from this model.
The source note sizes 4 and 10 µm alternatives with nominal contact fractions of 17.5 % and 7 %. Those geometries still need simulation and contact characterization.

- rsh=231.537: simulated 0.1 GHz |Zdiff| ratio to res_typ/1.200V/-40C 0.924087, first-order resistance ratio 0.924076 (two contacts per strip), relative difference +0.0013 % — ok.
- rsh=289.327: simulated 0.1 GHz |Zdiff| ratio to res_typ/1.200V/-40C 1.075992, first-order resistance ratio 1.076010 (two contacts per strip), relative difference -0.0017 % — ok.
- rsh=231.537: simulated 0.1 GHz |Zdiff| ratio to res_typ/1.200V/27C 0.922589, first-order resistance ratio 0.922572 (two contacts per strip), relative difference +0.0019 % — ok.
- rsh=289.327: simulated 0.1 GHz |Zdiff| ratio to res_typ/1.200V/27C 1.077634, first-order resistance ratio 1.077659 (two contacts per strip), relative difference -0.0024 % — ok.
- rsh=231.537: simulated 0.1 GHz |Zdiff| ratio to res_typ/1.200V/125C 0.920186, first-order resistance ratio 0.920156 (two contacts per strip), relative difference +0.0032 % — ok.
- rsh=289.327: simulated 0.1 GHz |Zdiff| ratio to res_typ/1.200V/125C 1.080269, first-order resistance ratio 1.080308 (two contacts per strip), relative difference -0.0036 % — ok.

## Statistical terms

Monte Carlo over the pinned card's own statistical sections, graded against the same
90-110 Ω window at 0.1 GHz (|Zdiff| = 1/|I_diff|). `res_typ_mismatch` varies rsh, w and l per
instance (smm_rsh = 1.5, smm_w = smm_l = 0.01 um in the pinned card); `res_typ_stat` varies
the global sheet resistance (3.3 % sigma on rsh_rppd). The two are run separately: the window
edges override `rsh_rppd`, which would replace the global draw. Samples are seeded by klt
(request `monte_carlo.seed`). Nothing here is measured.

### Deterministic negative control for both populations

With typical sections at 125 °C and 1.2 V, the negative leg loses one parallel strip. The 0.1 GHz differential impedance must exceed 110 Ω while the positive-only reading stays in the 90–110 Ω window. The control is excluded from sample counts.

[Control report](pad_ac_rppd_control.report.json). Seeded fault **detected**. Loaded r3_cmc.osdi SHA-256: `4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350`.
[Submitted request](pad_ac_rppd_control.request.json) · [Local checksums](inputs-and-reports.sha256).
At 0.1 GHz the differential probe reads 131.04 Ω and the positive-only probe reads 98.30 Ω.

### Local mismatch on the p.11 window edges (125 C)

- pad_ac_rppd_mm exit=3
- [Run report](pad_ac_rppd_mm.report.json) · ngspice 47, klt 0.10.0.
- Reported deck SHA-256 `074382d0a88b549444802561dd39dbce6c7cd81b862aba16979bd6760b3f6bfc`, loaded r3_cmc.osdi SHA-256 `4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350`.
- [Submitted request](pad_ac_rppd_mm.request.json) · [Local checksums](inputs-and-reports.sha256). Verified CTLE SHA-256 `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`.

Single-leg card check at 100 MHz. XRtp sees 0.5 V AC. The intervals use four sampling standard errors around the first-order mean and variance for independent gauss(1,1,1) draws (see the R9 source note).

| p11x | mean, expected / observed (Ω) | variance, expected / observed (Ω²) | check |
|---|---|---|---|
| 0 | 45.702 / 45.649 | 0.2051 / 0.2639 | pass |
| 1 | 53.691 / 53.689 | 0.3202 / 0.3477 | pass |
- `monte_carlo` n=100 seed=20261207 vary=mismatch. 196/200 samples pass the 90–110 Ω grade.

| group | n | mean (Ω) | sigma (Ω) | min (Ω) | max (Ω) | below 90 | above 110 |
|---|---|---|---|---|---|---|---|
| p11x=0 | 100 | 91.263 | 0.651 | 89.490 | 92.920 | 4 | 0 |
| p11x=1 | 100 | 107.258 | 0.825 | 105.173 | 109.625 | 0 | 0 |

Draws outside 90–110 Ω at 100 MHz (zero-based sample index).

| group | draw | differential impedance (Ω) |
|---|---|---|
| p11x=0 | 9 | 89.54796 |
| p11x=0 | 19 | 89.79966 |
| p11x=0 | 49 | 89.49026 |
| p11x=0 | 57 | 89.86664 |

### Global sheet-resistance sigma on the nominal deck (125 C)

- pad_ac_rppd_stat exit=0
- [Run report](pad_ac_rppd_stat.report.json) · ngspice 47, klt 0.10.0.
- Reported deck SHA-256 `548d96286511c86689084eddf6fa57c32853a449a04ca00b80158c5c4b8f32a1`, loaded r3_cmc.osdi SHA-256 `4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350`.
- [Submitted request](pad_ac_rppd_stat.request.json) · [Local checksums](inputs-and-reports.sha256). Verified CTLE SHA-256 `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`.
- `monte_carlo` n=100 seed=20261207 vary=process. 100/100 samples pass the 90–110 Ω grade.

| group | n | mean (Ω) | sigma (Ω) | min (Ω) | max (Ω) | below 90 | above 110 |
|---|---|---|---|---|---|---|---|
| nominal | 100 | 98.417 | 2.378 | 93.379 | 103.846 | 0 | 0 |

Both requests specify the typical process sections at 125 °C and nominal supply. Neither is crossed with BCS/WCS. The local and global draws are separate campaigns. Production yield and evidence-tier item 6 remain open.

## Not simulated

- SDD11 / return loss to 5 GHz (R9's AC half, gate G4): not simulated; the pad
  capacitance is still the 50 fF placeholder, and grading needs the extracted pad (#24/#28).
- Everything else in design/rx still uses ideal resistors: the CTLE-internal resistors,
  the latch and clock-buffer loads, and the 4 ohm series elements in this very bench.
- The implemented `rsil` pad (both the 50 ohm legs and the 4 ohm series resistors) at
  resistor corners: these results describe the candidate `rppd` termination only.
- Contact (RCRPPD) process spread and the sheet/width correlation: p.11 gives targets only.
- Mismatch and global variation at the library BCS/WCS corners and across supply and
  temperature other than the cases named above (the Monte Carlo runs are 125 C, nominal supply).
- A trim ladder or impedance servo. The source note links the GF180 pull-up precedent
  for evaluating these options if the untrimmed termination misses R9 (#143).
- A measured (silicon) termination resistance: does not exist; nothing here is measured.

## Erratum: window and mismatch decks after the #345 convention (2027-01-01, issue #302)

Merging `main` into this branch at `d17b22dc` regenerated the window and mismatch decks
with the contact term scaled by the p.11 target width (`p11rzspec = 35e-6*2.006/p11w`,
was `35e-6*2/p11w`; issue #345). The strip length stays 0.505 µm. This changes a circuit
value (DR-016 item 3), so this record's p.11 window and local-mismatch figures describe
the earlier bytes. All five requests ran on the fleet at the new bytes in
[20270101-202208-0e74dafc-rppd-corners](../20270101-202208-0e74dafc-rppd-corners/record.md),
which reports the six window cases and the mismatch distribution with its negative control.
An earlier submission the same day,
[20270101-175353-d17b22dc-rppd-corners](../20270101-175353-d17b22dc-rppd-corners/record.md),
ran the window and mismatch jobs. It withholds the distribution because its control job
did not run (fleet capacity).
The library-grid, control and global-sheet decks are byte-identical at `d17b22dc`
(same SHA-256 as the reports above), so those figures describe the current decks.

- `sim/rx/pad_ac_rppd_mm.sp`: the [report](pad_ac_rppd_mm.report.json) pins `074382d0a88b549444802561dd39dbce6c7cd81b862aba16979bd6760b3f6bfc`.
  At `d17b22dc` it is `4ecdbd686c0aad81e1f90d71c1b736d6ce6a436f5d4625c30af8473842d69297`.
- `sim/rx/pad_ac_rppd_p11win.sp`: the [report](pad_ac_rppd_p11win.report.json) pins `de2498fb5599e944e978e1ab7fb5424041105aa6f715e44dad0d4139213c12be`.
  At `d17b22dc` it is `f79cbb24600a0984a59d5dc3becb6baae70ae92be0ef104276671b93b5aade51`.
