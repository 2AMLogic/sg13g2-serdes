# RX termination rppd corner record 20270101-175353-d17b22dc-rppd-corners

**Batch fleet.** Results require a matching request and job receipt.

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

To submit a new fleet run from the repository root, use
`source scripts/env.sh && sim/rx/run_rppd_corners.sh`.

## Runs

With 1 V differential drive, the 90–110 Ω sizing window at 0.1 GHz corresponds to
1/110 ≤ |I_diff| ≤ 1/90 A. The 5 GHz point characterizes the loaded pad.

### pad_ac_rppd

- pad_ac_rppd exit=1
- NO REPORT: batch backend failed: batch-fleet-provision.sh launch failed (exit 75): error: 496 vCPU already running + 544 vCPU in flight (launches admitted but not yet in the inventory, 2am#9936) + 288 vCPU held by 9 other launch(es) with unconfirmed admission, counted here (2am#10327) + 1 instance(s) of up to 

### pad_ac_rppd_p11win

- pad_ac_rppd_p11win exit=0
- [Submitted request](pad_ac_rppd_p11win.request.json) · [Job receipt](pad_ac_rppd_p11win/batch-receipt.json). Verified CTLE SHA-256 `9fea193a9c02793f8bc135c8915b6f1ce672e6378a8690a847739d15165b977a`.
- Status **pass** (6/6 corners pass, 0 errors).
- [Run report](pad_ac_rppd_p11win.report.json) · worker ngspice 47, job `klt-sim-495df2f94f61`, klt 0.10.0, PDK version field unreported.
- Reported 0.1 GHz current limits: 0.009090909–0.011111111 A. Measurement verdict: **pass**.
- Source cornerRES.lib SHA-256 `2c18502104146804444a567abfe7d00520752bf75426809f9d79f40198fe9c1e`.
- Worker resistors_mod.lib SHA-256 `c2329110bcb66894936e942d4cb73fc5eb9188c5230e1bebf18f60d9b00c5c7f`.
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

### p.11 channel edges over temperature

Same circuit, typical ganged sections and nominal supply. Each edge pairs a p.11
sheet limit with the opposite width limit (strip width 2.036 um at the low-sheet edge,
1.976 um at the high-sheet edge) and applies that width to BOTH series terms:
the body is `rsh_rppd` = 231.537 / 289.327 ohm/sq (width delta folded, as in the
source note) and the contact term is the instance `rzspec` scaled so that
rz = 17.5 ohm x 2.006 um / (edge width) (RCRPPD is per um of width). Both terms are relative
to the p.11 width target, 2.006 um. The shipped card fixes the model's xw at 0.006 um
across the library corners. Contact spread beyond that width scaling and correlation
of the sheet and width limits are unknown.

| corner | rsh_rppd (ohm/sq) | rz per contact (ohm) | \|Zdiff\| 0.1 GHz (ohm) | \|Zdiff\| 5 GHz (ohm) |
|---|---|---|---|---|
| res_typ_p11win/novdd/-40C/params:p11x=0 | 231.537 | 17.242 | 94.220 | 88.6 |
| res_typ_p11win/novdd/-40C/params:p11x=1 | 289.327 | 17.766 | 109.693 | 101.7 |
| res_typ_p11win/novdd/27C/params:p11x=0 | 231.537 | 17.242 | 92.575 | 87.1 |
| res_typ_p11win/novdd/27C/params:p11x=1 | 289.327 | 17.766 | 108.118 | 100.4 |
| res_typ_p11win/novdd/125C/params:p11x=0 | 231.537 | 17.242 | 90.544 | 85.4 |
| res_typ_p11win/novdd/125C/params:p11x=1 | 289.327 | 17.766 | 106.283 | 98.9 |

The hot, low-sheet edge simulates at 90.544 Ω at 0.1 GHz (+0.544 Ω relative to the 90 Ω floor). At 125 °C the two legs contribute 31.27 Ω of contact resistance at the target coefficients.
To first order, +1% in RCRPPD moves the pair by +0.313 Ω. +1% in |TC3NRPPD| moves it by -0.032 Ω. Page 11 gives only targets for both. The total uncertainty and governing temperature across production therefore have no bound from this model.
The source note sizes 4 and 10 µm alternatives with nominal contact fractions of 17.5 % and 7 %. Those geometries still need simulation and contact characterization.

## Statistical terms

Monte Carlo over the pinned card's own statistical sections, graded against the same
90-110 Ω window at 0.1 GHz (|Zdiff| = 1/|I_diff|). `res_typ_mismatch` varies rsh, w and l per
instance (smm_rsh = 1.5, smm_w = smm_l = 0.01 um in the pinned card); `res_typ_stat` varies
the global sheet resistance (3.3 % sigma on rsh_rppd). The two are run separately: the window
edges override `rsh_rppd`, which would replace the global draw. Samples are seeded by klt
(request `monte_carlo.seed`). Nothing here is measured.

### Deterministic negative control for both populations

With typical sections at 125 °C and 1.2 V, the negative leg loses one parallel strip. The 0.1 GHz differential impedance must exceed 110 Ω while the positive-only reading stays in the 90–110 Ω window. The control is excluded from sample counts.

Control unverified: batch backend failed: batch-fleet-provision.sh launch failed (exit 75): error: 480 vCPU already running + 480 vCPU in flight (launches admitted but not yet in the inventory, 2am#9936) + 288 vCPU held by 9 other launch(es) with unconfirmed admission, counted here (2am#10327) + 704 vCPU held by 22 oth

### Local mismatch on the p.11 window edges (125 C)

- pad_ac_rppd_mm exit=3
- [Run report](pad_ac_rppd_mm.report.json) · ngspice 47, job `klt-sim-73471a7b7b4b`, klt 0.10.0.
- Reported deck SHA-256 `4ecdbd686c0aad81e1f90d71c1b736d6ce6a436f5d4625c30af8473842d69297`, loaded r3_cmc.osdi SHA-256 `4fead17bc2e9cbfe3df6f106e9dbd6f2cdcd48c002af9c56c2ca0b0712fce350`.
Population unverified. Reporting a distribution requires all requested draws, the verified negative control, the submitted request and execution evidence, the current deck and CTLE, and the same loaded model.

### Global sheet-resistance sigma on the nominal deck (125 C)

- pad_ac_rppd_stat exit=1
- NO REPORT: batch backend failed: batch-fleet-provision.sh launch failed (exit 75): error: 448 vCPU already running + 608 vCPU in flight (launches admitted but not yet in the inventory, 2am#9936) + 128 vCPU held by 4 other launch(es) with unconfirmed admission, counted here (2am#10327) + 1 instance(s) of up to 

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
