# RX termination rppd corner record 20261229-080832-1e332fba-rppd-local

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
l=0.5015u, m=2 parallel strips. The model's resistance is R_side = (2*rz + rsh*l/(w+0.012 um))/m,
with the terminal resistance rz = 35 ohm·um / w = 17.5 ohm per contact (RCRPPD p.11, model
`rzspec`), two contacts per strip, m strips in parallel,
which gives 49.903 ohm per side at rsh = 260 (first order),
99.806 ohm differential at rsh = 260. At the model's target contact
resistance, the channel term is 64.9 % of the finished resistor, so a +-10 % rsh
move shifts it by about that fraction of 10 %. rc's own process spread is unquantified
(RCRPPD is Target-only on p.11), so this is not an as-built span claim. w = 2 um is the p.11 precision recommendation; the layout minimums (0.50 um
width and SalBlock length) are met. This resistor family retains the schematic pad network:
PLACEHOLDER 50 fF pad capacitance, ideal 4 ohm metal series stand-ins, ideal
CTLE-internal resistors, code-0 CTLE hanging on the pad. |Zdiff| = 1/|I_diff| for a
1 V differential AC drive. R9's DC limit still needs pad-level DC results over the specified corners.

### Grid over the RES library corners (27 points)

RES corner as the named process axis, ganged with the same-index HBT/CAP/DIO sections
(hbt_typ/bcs/wcs + cap_typ/bcs/wcs + dio_tt/ff/ss) x 1.08/1.2/1.32 V x -40/27/125 C.
First-look comparison with R9's draft target: 100 ohm differential +-10 %, i.e.
|Zdiff| in 90-110 ohm at the 0.1 GHz point.

| corner | \|Zdiff\| 0.1 GHz (ohm) | \|Zdiff\| 5 GHz (ohm) | R9 draft window (0.1 GHz) |
|---|---|---|---|
| res_typ/1.080V/-40C | 101.4 | 95.0 | in |
| res_typ/1.080V/27C | 99.8 | 93.5 | in |
| res_typ/1.080V/125C | 97.8 | 91.8 | in |
| res_typ/1.200V/-40C | 101.4 | 94.8 | in |
| res_typ/1.200V/27C | 99.8 | 93.3 | in |
| res_typ/1.200V/125C | 97.8 | 91.7 | in |
| res_typ/1.320V/-40C | 101.4 | 94.7 | in |
| res_typ/1.320V/27C | 99.8 | 93.3 | in |
| res_typ/1.320V/125C | 97.8 | 91.7 | in |
| res_bcs/1.080V/-40C | 95.0 | 89.7 | in |
| res_bcs/1.080V/27C | 93.3 | 88.1 | in |
| res_bcs/1.080V/125C | 91.2 | 86.3 | in |
| res_bcs/1.200V/-40C | 95.0 | 89.5 | in |
| res_bcs/1.200V/27C | 93.3 | 88.0 | in |
| res_bcs/1.200V/125C | 91.2 | 86.3 | in |
| res_bcs/1.320V/-40C | 95.0 | 89.4 | in |
| res_bcs/1.320V/27C | 93.3 | 88.0 | in |
| res_bcs/1.320V/125C | 91.2 | 86.3 | in |
| res_wcs/1.080V/-40C | 107.8 | 100.2 | in |
| res_wcs/1.080V/27C | 106.2 | 98.7 | in |
| res_wcs/1.080V/125C | 104.4 | 97.1 | in |
| res_wcs/1.200V/-40C | 107.8 | 99.9 | in |
| res_wcs/1.200V/27C | 106.2 | 98.5 | in |
| res_wcs/1.200V/125C | 104.4 | 97.0 | in |
| res_wcs/1.320V/-40C | 107.8 | 99.8 | in |
| res_wcs/1.320V/27C | 106.2 | 98.5 | in |
| res_wcs/1.320V/125C | 104.4 | 97.0 | in |

- Corners inside the R9 draft window at 0.1 GHz: 27 of 27.
- Span at 0.1 GHz: 91.2 ohm (-8.6 %) at res_bcs/1.320V/125C to 107.8 ohm (+8.0 %) at res_wcs/1.080V/-40C.
- Span at 5 GHz: 86.3 to 100.2 ohm.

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
| res_typ_p11win/novdd/-40C/params:p11x=0 | 231.537 | 17.191 | 93.711 | 88.2 |
| res_typ_p11win/novdd/-40C/params:p11x=1 | 289.327 | 17.713 | 109.081 | 101.2 |
| res_typ_p11win/novdd/27C/params:p11x=0 | 231.537 | 17.191 | 92.070 | 86.7 |
| res_typ_p11win/novdd/27C/params:p11x=1 | 289.327 | 17.713 | 107.509 | 99.9 |
| res_typ_p11win/novdd/125C/params:p11x=0 | 231.537 | 17.191 | 90.041 | 85.0 |
| res_typ_p11win/novdd/125C/params:p11x=1 | 289.327 | 17.713 | 105.674 | 98.4 |

The hot, low-sheet edge simulates at 90.041 Ω at 0.1 GHz (+0.041 Ω relative to the 90 Ω floor). At 125 °C the two legs contribute 31.18 Ω of contact resistance at the target coefficients.
To first order, +1% in RCRPPD moves the pair by +0.312 Ω. +1% in |TC3NRPPD| moves it by -0.032 Ω. Page 11 gives only targets for both. The total uncertainty and governing temperature across production therefore have no bound from this model.
The source note sizes 4 and 10 µm alternatives with nominal contact fractions of 17.5 % and 7 %. Those geometries still need simulation and contact characterization.

- rsh=231.537: simulated 0.1 GHz |Zdiff| ratio to res_typ/1.200V/-40C 0.924237, first-order resistance ratio 0.924224 (two contacts per strip), relative difference +0.0015 % — ok.
- rsh=289.327: simulated 0.1 GHz |Zdiff| ratio to res_typ/1.200V/-40C 1.075830, first-order resistance ratio 1.075848 (two contacts per strip), relative difference -0.0016 % — ok.
- rsh=231.537: simulated 0.1 GHz |Zdiff| ratio to res_typ/1.200V/27C 0.922744, first-order resistance ratio 0.922717 (two contacts per strip), relative difference +0.0029 % — ok.
- rsh=289.327: simulated 0.1 GHz |Zdiff| ratio to res_typ/1.200V/27C 1.077477, first-order resistance ratio 1.077500 (two contacts per strip), relative difference -0.0021 % — ok.
- rsh=231.537: simulated 0.1 GHz |Zdiff| ratio to res_typ/1.200V/125C 0.920332, first-order resistance ratio 0.920296 (two contacts per strip), relative difference +0.0039 % — ok.
- rsh=289.327: simulated 0.1 GHz |Zdiff| ratio to res_typ/1.200V/125C 1.080121, first-order resistance ratio 1.080155 (two contacts per strip), relative difference -0.0032 % — ok.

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
At 0.1 GHz the differential probe reads 130.43 Ω and the positive-only probe reads 97.83 Ω.

### Local mismatch on the p.11 window edges (125 C)

- pad_ac_rppd_mm exit=3
- [Run report](pad_ac_rppd_mm.report.json) · ngspice 47, klt 0.10.0.
- Reported deck SHA-256 `8fef9521157cc4a1c5dad68c4a7329be03a45f8320014f3b26ed3a843d4702d5`, loaded r3_cmc.osdi SHA-256 `4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350`.
- [Submitted request](pad_ac_rppd_mm.request.json) · [Local checksums](inputs-and-reports.sha256). Verified CTLE SHA-256 `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`.

Single-leg card check at 100 MHz. XRtp sees 0.5 V AC. The intervals use four sampling standard errors around the first-order mean and variance for independent gauss(1,1,1) draws (see the R9 source note).

| p11x | mean, expected / observed (Ω) | variance, expected / observed (Ω²) | check |
|---|---|---|---|
| 0 | 45.496 / 45.443 | 0.2043 / 0.2628 | pass |
| 1 | 53.434 / 53.431 | 0.3190 / 0.3462 | pass |
- `monte_carlo` n=100 seed=20261207 vary=mismatch. 191/200 samples pass the 90–110 Ω grade.

| group | n | mean (Ω) | sigma (Ω) | min (Ω) | max (Ω) | below 90 | above 110 |
|---|---|---|---|---|---|---|---|
| p11x=0 | 100 | 90.851 | 0.650 | 89.082 | 92.505 | 9 | 0 |
| p11x=1 | 100 | 106.744 | 0.823 | 104.663 | 109.106 | 0 | 0 |

Draws outside 90–110 Ω at 100 MHz (zero-based sample index).

| group | draw | differential impedance (Ω) |
|---|---|---|
| p11x=0 | 5 | 89.70943 |
| p11x=0 | 9 | 89.14086 |
| p11x=0 | 13 | 89.98308 |
| p11x=0 | 19 | 89.39027 |
| p11x=0 | 32 | 89.72311 |
| p11x=0 | 46 | 89.86502 |
| p11x=0 | 49 | 89.08210 |
| p11x=0 | 50 | 89.69817 |
| p11x=0 | 57 | 89.45824 |

### Global sheet-resistance sigma on the nominal deck (125 C)

- pad_ac_rppd_stat exit=0
- [Run report](pad_ac_rppd_stat.report.json) · ngspice 47, klt 0.10.0.
- Reported deck SHA-256 `f7c6ad7a4c6c7546059330c5690eec0a1c857852302b55c88ff51c352547a05c`, loaded r3_cmc.osdi SHA-256 `4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350`.
- [Submitted request](pad_ac_rppd_stat.request.json) · [Local checksums](inputs-and-reports.sha256). Verified CTLE SHA-256 `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`.
- `monte_carlo` n=100 seed=20261207 vary=process. 100/100 samples pass the 90–110 Ω grade.

| group | n | mean (Ω) | sigma (Ω) | min (Ω) | max (Ω) | below 90 | above 110 |
|---|---|---|---|---|---|---|---|
| nominal | 100 | 97.955 | 2.361 | 92.951 | 103.346 | 0 | 0 |

Both requests specify the typical process sections at 125 °C and nominal supply. Neither is crossed with BCS/WCS. The local and global draws are separate campaigns. Production yield and evidence-tier item 6 remain open.

## Not simulated

- SDD11 / return loss to 5 GHz (R9's AC half, gate G4): not simulated; the pad
  capacitance is still the 50 fF placeholder, and grading needs the extracted pad (#24/#28).
- Everything else in design/rx still uses ideal resistors: the CTLE-internal resistors,
  the latch and clock-buffer loads, and the 4 ohm metal series stand-ins in this very
  bench (metal resistance, not rppd -- replacing them with poly would be the wrong physics).
- Contact (RCRPPD) process spread and the sheet/width correlation: p.11 gives targets only.
- Mismatch and global variation at the library BCS/WCS corners and across supply and
  temperature other than the cases named above (the Monte Carlo runs are 125 C, nominal supply).
- A trim ladder or impedance servo. The source note links the GF180 pull-up precedent
  for evaluating these options if the untrimmed termination misses R9 (#143).
- A measured (silicon) termination resistance: does not exist; nothing here is measured.

## Erratum: series-resistor attribution and strip length (2026-12-29, issue #240, PR #247)

The statement that the 4 ohm series elements are metal stand-ins, for
which poly would be the wrong physics, is incorrect. The implemented pad
draws `Rsp/Rsn` (3.295 x 8 um, 4.000935 ohm) and `Rtp/Rtn` in `rsil`
([assembled-pad extraction](../../../../layout/analog/top/records/2026-12-27-t021727-0f02c15/rx-pad-resistors.csv)). This record's `rppd` results describe a candidate termination with
ideal 4 ohm series elements, not the implemented pad. The 0.5015 um strip
length is simulation-only: it is off the 0.005 um drawing grid.

To first order, drawing 0.500 um would lower the hot, low-sheet pair by
about 0.18 ohm, more than its 0.041 ohm simulated margin over 90 ohm.
Neither grid-aligned length has been simulated.

The same PR corrects comment lines in the five `sim/rx/pad_ac_rppd*.sp`
decks. Circuit cards and requests are unchanged; no simulation was rerun.
This record's reports pin the earlier deck bytes. SHA-256 before and after:

- `sim/rx/pad_ac_rppd.sp`: `f117df960978204ed4387bf6b717f0f60792d8832afe9ac425a5e6d8a4f2234b` to `dc5a2bad2f8f235ef433b0b22d59477fa247b71f22d40f532b290ba8ed9bb5a4`
- `sim/rx/pad_ac_rppd_control.sp`: `1ffc5846d74eedaa09090b37a7af3ac63dadc912408d0d0358d9f0a524deff64` to `c623c5d6f34c3f0fd03794fea94ad3efcd00739f2b221f952de31c2e98661048`
- `sim/rx/pad_ac_rppd_mm.sp`: `8fef9521157cc4a1c5dad68c4a7329be03a45f8320014f3b26ed3a843d4702d5` to `b6bebc83542426c1631668db1b21ac9977bde1c1dad625521110c06541e57c43`
- `sim/rx/pad_ac_rppd_p11win.sp`: `cb100c81121870840e03e653bda7b3c0a7206c4a57189eaa06750ad4835083ff` to `419f740dea775e38ff19846cca2f1f9cd1cf2a14b7a7258945f5670bb4b4a550`
- `sim/rx/pad_ac_rppd_stat.sp`: `f7c6ad7a4c6c7546059330c5690eec0a1c857852302b55c88ff51c352547a05c` to `67591c76d24a4cedeed7f9d99a4951427e6267bbe2544b089a7899275b61a6f6`

## Erratum: one width convention for the p.11 window (2026-12-30, issue #345)

`sim/rx/tools/gen_requests.py` now scales the contact term by the same p.11
target width as the body (`p11rzspec = 35e-6*2.006/p11w`, was
`35e-6*2/p11w`), in commit `75ad50ed` (issue #345). This changes a circuit
value (DR-016 item 3), so this record's window and local-mismatch figures
describe the earlier bytes.
The six window cases were re-run at the new bytes in
[20261230-022237-75ad50ed-rppd-window](../20261230-022237-75ad50ed-rppd-window/record.md). The local-mismatch populations were not re-run.

- `sim/rx/pad_ac_rppd_mm.sp`: cited `b6bebc83542426c1631668db1b21ac9977bde1c1dad625521110c06541e57c43`, now `a709ad9f617ea427c6dc283f624ce4b64f1f1db9450c740fa9cf9c5b64047a7d` at `75ad50ed`.
- `sim/rx/pad_ac_rppd_p11win.sp`: cited `419f740dea775e38ff19846cca2f1f9cd1cf2a14b7a7258945f5670bb4b4a550`, now `5fe09773f61fbbb5006b2abdb4554419c98327b9735838b13c508ea19bd6dd9a` at `75ad50ed`.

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

- `sim/rx/pad_ac_rppd.sp`: the [report](pad_ac_rppd.report.json) pins `f117df960978204ed4387bf6b717f0f60792d8832afe9ac425a5e6d8a4f2234b`. This record also cites `dc5a2bad2f8f235ef433b0b22d59477fa247b71f22d40f532b290ba8ed9bb5a4`, its hash at `75ad50ed`.
  At `d17b22dc` it is `51afae0182648959fa0948bf50b9c640fab78334ac37129fcc969875a5b11531`.
- `sim/rx/pad_ac_rppd_control.sp`: the [report](pad_ac_rppd_control.report.json) pins `1ffc5846d74eedaa09090b37a7af3ac63dadc912408d0d0358d9f0a524deff64`. This record also cites `c623c5d6f34c3f0fd03794fea94ad3efcd00739f2b221f952de31c2e98661048`, its hash at `75ad50ed`.
  At `d17b22dc` it is `1d29dfc080a9540fc35a579f77bb558a7b558416c16c5cfc4eb4cacfe4d37fc2`.
- `sim/rx/pad_ac_rppd_mm.sp`: the [report](pad_ac_rppd_mm.report.json) pins `8fef9521157cc4a1c5dad68c4a7329be03a45f8320014f3b26ed3a843d4702d5`. This record also cites `a709ad9f617ea427c6dc283f624ce4b64f1f1db9450c740fa9cf9c5b64047a7d`, its hash at `75ad50ed`.
  At `d17b22dc` it is `4ecdbd686c0aad81e1f90d71c1b736d6ce6a436f5d4625c30af8473842d69297`.
- `sim/rx/pad_ac_rppd_p11win.sp`: the [report](pad_ac_rppd_p11win.report.json) pins `cb100c81121870840e03e653bda7b3c0a7206c4a57189eaa06750ad4835083ff`. This record also cites `5fe09773f61fbbb5006b2abdb4554419c98327b9735838b13c508ea19bd6dd9a`, its hash at `75ad50ed`.
  At `d17b22dc` it is `f79cbb24600a0984a59d5dc3becb6baae70ae92be0ef104276671b93b5aade51`.
- `sim/rx/pad_ac_rppd_stat.sp`: the [report](pad_ac_rppd_stat.report.json) pins `f7c6ad7a4c6c7546059330c5690eec0a1c857852302b55c88ff51c352547a05c`. This record also cites `67591c76d24a4cedeed7f9d99a4951427e6267bbe2544b089a7899275b61a6f6`, its hash at `75ad50ed`.
  At `d17b22dc` it is `548d96286511c86689084eddf6fa57c32853a449a04ca00b80158c5c4b8f32a1`.
