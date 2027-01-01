# Source note: the `rppd` tolerance window (R9, gate G1 of #238, issue #240)

**Committed source for the `rppd` process-tolerance window.** This note quotes
the PDK's own process specification so R9's resistor-corner column can cite a
committed, page-level source instead of an unreproducible figure. It is a
quotation plus labelled arithmetic; nothing here is a measurement, and no
number in `spec/target-spec.md` is changed by it (agents do not relax the
ratified spec; a mismatch is reported, not edited in).

**What the bench models.** The `rppd` legs are a candidate termination. The
implemented pad draws all four resistors (`Rtp/Rtn` and `Rsp/Rsn`) in `rsil`
([assembled-pad extraction](../../layout/analog/top/records/2026-12-27-t021727-0f02c15/rx-pad-resistors.csv),
[sizing rule](../../layout/analog/rx/resistor-sizing.md)). The bench replaces
the 50 Ω legs with `rppd` and keeps the 4 Ω series elements ideal. Its results
do not describe the implemented pad's resistor corners.

## Source

`SG13G2_os_process_spec.pdf` as shipped inside the pinned PDK tarball of
`sim/pdk.json` (IHP-GmbH/IHP-Open-PDK `v0.3.0`, tarball sha256
`f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`), path
`ihp-sg13g2/libs.doc/doc/SG13G2_os_process_spec.pdf`. Document title
"SG13G2 Process Specification Rev. 1.2", **page 11 of 26, section 2.8 Rppd**
(page 11 checked out of the pinned tarball on 2026-11-23; two independent
text extractors, pypdf and pdfminer.six, agree on every figure below. The
Ω glyph linearizes as `W` in text extraction; units are restored by hand and
marked).

Quoted verbatim (table linearized; `§2.8` intro sentence first):

> Rppd utilizes unsalicided, p-doped gate polysilicon as resistor material.
> For realizing precision resistors, a line width of 2µm or higher is
> recommended.
>
> | Parameter | Name | Unit | Min | Target | Max | Meas. Cond. | Comment |
> |---|---|---|---|---|---|---|---|
> | Sheet Resistance | RSRPPD | Ω [extracts as `W`] | 235 | 260 | 285 | A.i | |
> | Line Width Delta | DWRPPD | nm | -24 | 6 | 36 | A.i | |
> | Temperature Coefficients | TC1NRPPD TC2NRPPD | ppm/K ppm/K² | | 170 0.4 | | A.af | |
> | Matching Coefficient | MATRPPD | nm | | 15 | | A.ac | |
> | Metal-to-Body-Resistance | RCRPPD | Ω·µm [extracts as `W*µm`] | | 35 | | A.ae | |
> | Temperature Coefficient Metal-toBody-Resistance | TC3NRPPD | ppm/K | | -950 | | | |
> | Max. Current Density | IMRPPD | mA/µm | | | 1.2 | | 11 years @105°C |

(The two-parameter row carries one value per parameter in its Target cell,
`170 0.4` = TC1NRPPD, TC2NRPPD; the original layout is preserved above, empty cells and all.)

## The window, three ways

All percentages are relative to the 260 Ω/sq target. **arith** basis unless
marked **PDK**.

1. **Sheet resistance only (PDK, p.11):** 235/260 = **−9.62 %**, 285/260 =
   **+9.62 %**. This is the window on `rsh` alone.
2. **Simulation library corners (PDK, `cornerRES.lib`, quoted 2026-11-23
   from the pinned tarball):** `.param rsh_rppd` = 234.0 (`res_bcs`),
   260.0 (`res_typ`), 286.0 (`res_wcs`) Ω/sq, i.e. **−10.00 %/+10.00 %**.
   The library corners sit ~1 Ω outside the p.11 window at each edge and
   envelope it. The two PDK sources therefore do not agree exactly; both are
   recorded, neither is rounded into the other.
3. **Sheet and width limits at 2 µm (arith, derived).** For a strip of fixed
   length, the polysilicon body contributes `rsh · l/(w + DW)`. At the p.11
   recommended drawn width w = 2 µm, pair the low sheet resistance with the
   widest strip and the high sheet resistance with the narrowest. Express
   each ratio to the target channel (260 Ω/sq, DW = 6 nm) as an equivalent
   sheet resistance at target width.
   - low edge: `235/(2.036)` vs `260/(2.006)` → **−10.95 %**, `rsh_eff` =
     235 · 2.006/2.036 = **231.537 Ω/sq**
   - high edge: `285/(1.976)` vs `260/(2.006)` → **+11.28 %**, `rsh_eff` =
     285 · 2.006/1.976 = **289.327 Ω/sq**

   Page 11 specifies the two limits separately and gives no correlation.
   Pairing opposite limits gives the extreme sheet-to-width ratios at this
   fixed length. The compact model exposes a width offset, `xw`.
   The shipped card sets it to 0.006 µm across all three library corners.
   The two RX window runs keep the drawn width fixed and override `rsh_rppd`
   to emulate those channel-resistance ratios at this geometry. The same width
   limit also moves the contact term: RCRPPD is Ω·µm of width, so the instance
   `rzspec` is scaled by the same width ratio as the body (below). A single axis
   value selects the edge and the bench derives both terms from it.

   **Width convention (issue #345).** Both series terms are excursions relative
   to the p.11 target width, `W_t = 2.000 + 0.006 = 2.006 µm`. With S the edge
   sheet resistance and W the edge width in µm,
   `rsh_rppd = S × 2.006/W` Ω/sq and `rz = 17.5 × 2.006/W` Ω per contact
   (`rzspec = 35e-6 × 2.006/W` on the 2 µm drawn strip). At 27 °C:

   | edge | S (Ω/sq) | W (µm) | rsh_rppd (Ω/sq) | rz per contact (Ω) |
   |---|---|---|---|---|
   | low sheet, wide | 235 | 2.036 | 231.537 | 17.242 |
   | high sheet, narrow | 285 | 1.976 | 289.327 | 17.766 |

   At the target (260 Ω/sq, 2.006 µm) this gives 260 Ω/sq and 17.5 Ω, the pinned
   model's nominal. The window decks therefore bracket the same nominal as the
   library and statistical decks. The other consistent choice, absolute edge
   width (`S × 2.012/W` and `35/W`), was not taken: it would not reproduce the
   model nominal at the p.11 target, and it would carry the pinned wrapper's
   doubled 6 nm offset (below) into the sheet override. It differs by about
   0.30 % on both terms. Before #345 the decks used the relative form for the
   body and the absolute form for the contacts (17.191 Ω and 17.713 Ω).
   Records dated through December 29 use that mixed form.

   A window run that moved only the body term, as in the 20261204
   record, overstated the low-edge impedance, and so its margin above the 90 Ω
   floor, by about 0.56 Ω (90.535 Ω there against 89.975 Ω in the December 7
   record): the wider contacts lower the pair.

   The percentages exclude three effects. (1) The metal-to-body resistance
   RCRPPD (35 Ω·µm) enters as the model's `rc = rz = rzspec/w` at **each of a
   strip's two contacts**, so a w = 2 µm strip has 17.5 Ω per contact; with m
   strips in parallel the contact term per side is `2·rz/m` (17.5 Ω at m = 2
   only). (2) The IHP wrapper adds 6 nm to the drawn width before the compact
   model applies its own `xw` = 6 nm, so the effective width is w + 0.012 µm.
   At the bench length of 0.505 µm, two parallel strips give
   `[2·17.5 + 260·0.505/2.012]/2 ≈ 50.129 Ω` per side. Solving for 50 Ω
   gives 0.503 µm. Its nearest drawing-grid length is 0.505 µm (101 steps
   of 5 nm), with 100.258 Ω differential. The other adjacent grid length,
   0.500 µm, gives 99.612 Ω. [Pinned layout rules, §3.1, p. 16](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/v0.3.0/ihp-sg13g2/libs.doc/doc/SG13G2_os_layout_rules.pdf#page=16)

   (3) Page 11 gives no process limits for the length delta. The pinned
   `res_rppd` card leaves the model's length offset `xl` at zero. The window
   holds length fixed. A 10 nm change from 0.505 µm would shift the channel
   resistance by 2.0 %. The records through the December 30 window run used
   0.5015 µm, which is off the 0.005 µm drawing grid. To first order,
   increasing that length to 0.505 µm raises the hot, low-sheet pair by
   0.411 Ω. Drawing 0.500 µm would lower it by about 0.18 Ω, more than that
   corner's 0.134 Ω simulated margin over 90 Ω at 0.5015 µm. The 0.500 µm
   length has not been simulated. (Pinned
   [wrapper](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/v0.3.0/ihp-sg13g2/libs.tech/ngspice/models/resistors_mod.lib),
   [r3_cmc equations](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/v0.3.0/ihp-sg13g2/libs.tech/verilog-a/r3_cmc/r3_cmc.va).)

   The 12 nm offset describes the pinned v0.3.0 simulation. Page 11 gives
   a single 6 nm target for DWRPPD. The LDO project documented the same
   double application. Upstream subsequently changed the wrapper to use a
   corner parameter alongside the model's static offset. Rerun the sizing
   bench when the PDK pin changes. [LDO DR-0006](https://github.com/2AMLogic/sg13g2-ldo/blob/e913dec0effe83cc8731c0c6846265e0d422668d/spec/decision-records/DR-0006-rhigh-family-width-offset-double-count.md) · [IHP issue 1235](https://github.com/IHP-GmbH/IHP-Open-PDK/issues/1235) · [IHP PR 1286](https://github.com/IHP-GmbH/IHP-Open-PDK/pull/1286)

   Page 11 gives only targets for RCRPPD and its temperature coefficient
   TC3NRPPD. Contacts account for 17.5 Ω of each nominal 50.129 Ω leg.
   Without contact process limits, these simulations cannot establish R9's
   ±10 % tolerance at this geometry. The RX bench crosses both channel
   edges with −40, 27 and 125 °C at nominal supply and reports loaded pad
   impedance magnitude at 0.1 and 5 GHz.

   A first-order width sweep illustrates the sizing tradeoff. Keep two
   strips and solve the pinned model above for a 50 Ω leg at 27 °C. At
   widths of 2, 4 and 10 µm, the strip lengths are 0.503, 1.273 and
   3.581 µm and contacts contribute 35 %, 17.5 % and 7 % respectively.
   These are solved values, off the drawing grid. The planned geometry
   comparison must use grid-aligned dimensions (for example 0.505, 1.275
   and 3.580 µm) and simulate them.
   The deterministic runs omit the statistical card's 3.3 % global
   sheet-resistance sigma and local sheet and length mismatch. With one width
   convention and the earlier 0.5015 µm length, the December 30 fleet run of
   the six window cases on CTLE `9fea193a` (SHA-256 prefix) has all six inside
   90–110 Ω at 100 MHz. The hot, low-sheet case gave **90.134 Ω**, 0.134 Ω
   above the proposed 90 Ω floor.
   The December 29 local replay on the same CTLE, with the mixed convention,
   gave 90.041 Ω there, also with all six inside.
   The December 7 counts of 27/27 library cases and 5/6 window cases apply to
   the earlier circuit (`38acd492`, 89.975 Ω hot, low-sheet).
   [Window run](../../sim/rx/records/20261230-022237-75ad50ed-rppd-window/record.md) ·
   [Revised CTLE local replay](../../sim/rx/records/20261229-080832-1e332fba-rppd-local/record.md) ·
   [Earlier grid](../../sim/rx/records/20261207-070856-adfe6f6-rppd-corners/record.md)

   At 0.505 µm on the same CTLE, the December 30 local 100 MHz grid gave
   **91.655–108.298 Ω** across all 27 library corners. Both endpoints are
   slightly higher than the 91.6–108.2 Ω estimate in #302. The smaller
   margin to the draft 90–110 Ω limits is 1.655 Ω at hot BCS and 1.32 V.
   That run's six p.11 cases all passed, with 90.451 Ω at the hot, low-sheet
   edge, but its window and mismatch decks still used the mixed convention.
   [On-grid local simulation](../../sim/rx/records/20261230-000629-d78bbba9-rppd-local/record.md)

   The January 1 fleet run at 0.505 µm reproduced that grid: **91.655–108.298 Ω**,
   27 of 27 corners inside, which is −8.35 % and +8.30 % from 100 Ω. #302
   carried 91.6 and 108.2 Ω (−8.4 % and +8.2 %) as unverified first-order
   estimates. The simulated endpoints are 0.055 Ω and 0.098 Ω higher. With one
   width convention the six p.11 cases are all inside, and the hot, low-sheet
   case gives **90.544 Ω**, 0.544 Ω above the proposed 90 Ω floor.
   [On-grid fleet run](../../sim/rx/records/20270101-202208-0e74dafc-rppd-corners/record.md)

   **Contact sensitivity at the hot, low-sheet edge.** The first-order pair has
   two legs, two contacts per strip, two parallel strips per leg, and edge width
   2.036 µm. At 27 °C its contact term is
   `(2 × 2 / 2) × 17.5 × 2.006 / 2.036 = 34.484 Ω`.
   At 125 °C multiply by `1 + (125 − 27) × (−950 × 10⁻⁶)` to get 31.274 Ω
   of the calculated 90.580 Ω pair at 0.505 µm. Holding geometry, channel and loading fixed:

   | Perturbation from the p.11 target | First-order differential change at 125 °C |
   |---|---|
   | +1% in RCRPPD | +0.3127 Ω (1% of the hot contact term) |
   | +1% in the magnitude of TC3NRPPD (more negative) | −0.0321 Ω (`34.484 × 98 × (−950 × 10⁻⁶) × 0.01`) |

   A hypothetical ±10% contact-resistance change alone gives ±3.13 Ω.
   Page 11 gives no minimum or maximum for either contact parameter. The
   negative contact coefficient offsets the positive body coefficient and
   makes hot govern in this deck. Across production the governing temperature
   and total edge uncertainty are **contact-limited and unbounded by p.11**.
   Length adds ≈1.2 Ω differential per 10 nm with no specified length limits.
   MATRPPD gives a separate ≈0.53 Ω one-sigma matching scale under the
   independence assumptions below. The W-plug term of A.ae and the MOS
   process axis of the loaded pad are also outside this simulation.

   **Statistical coverage.** The December 7 campaigns used seed 20261207 at
   125 °C and 1.2 V, with typical HBT/CAP/DIO sections. The local campaign
   used the two p.11 edges within `res_typ_mismatch`; the global campaign
   used the nominal deck with `res_typ_stat`. Neither crossed BCS/WCS or
   included a deterministic negative control. The global run's 100 samples
   spanned 92.88–103.26 Ω (mean 97.88 Ω, sample σ 2.358 Ω). That population
   describes hot nominal sheet variation. The positive-only probe invalidated
   the local-mismatch distribution at the edge. Production margin remains indeterminate.

   Both rerun requests now grade `(I(Vip) − I(Vin))/2`. Their shared
   deterministic control opens one parallel strip on the negative leg.
   The differential reading must exceed 110 Ω while the positive-only
   reading stays in the 90–110 Ω window. A one-case check of each corrected
   deck at 125 °C pins the loaded `r3_cmc.osdi` with klt 0.10.0. The original
   klt 0.9.0 reports omit that digest. The new 200- and 100-unit batch
   submissions stopped before launch because the submission profile was
   absent. Those submissions supplied no fleet population. [Control,
   model hashes and submission logs](../../sim/rx/records/20261229-030918-3f89b4b5-rppd-mc-check/record.md)

   **Single-leg check for the rerun.** The mismatch deck senses current in
   `XRtp` with a series 0 V source. At 100 MHz its impedance is 0.5 V
   divided by that current magnitude. For a leg of `m=2` strips use
   `L=0.505`, wrapper width `W=2.006` and effective width `We=2.012`
   (µm). Let B be the hot body resistance per leg and C its two-contact
   contribution. Linearizing the pinned card about zero deviation gives
   three signed changes in Ω per unit normal draw:
   `a=B·0.015/√(mLW)` for sheet, `b=B·0.01/(L√(mW))` for length,
   and `c=−B·0.01/(We√(mL))` for width. Each independent
   `gauss(1,1,1)` is centered at +1 with unit variance. The expected
   first-order leg mean is C+B+a+b+c and variance is a²+b²+c².
   At 125 °C the low/high edge expectations are 45.749/53.739 Ω and
   0.2051/0.3202 Ω². For n draws the renderer compares each sample mean
   and unbiased variance to those expectations within four approximate
   sampling standard errors, σ/√n and σ²√(2/(n−1)), respectively.
   The check screens for a missing or mis-scaled model draw before reporting
   differential spread. [Probe and one-draw readout](../../sim/rx/records/20261229-071206-29ca5bab-rppd-probes/record.md)

   At the earlier 0.5015 µm length on CTLE `9fea193a`, the December 29
   local replay (mixed convention, expectations 45.496/53.434 Ω) observed
   45.443/53.431 Ω
   and 0.2628/0.3462 Ω² at the low/high edges. Both checks passed. At 125 °C
   and 1.2 V, nine low-sheet draws fell below the 90 Ω floor, with a minimum
   of 89.082 Ω. All 100 high-sheet draws were inside the window. The 100 nominal
   global-sheet draws spanned 92.951–103.346 Ω. The fleet populations were not
   run at that length. [Local reports and missed draws](../../sim/rx/records/20261229-080832-1e332fba-rppd-local/record.md)

   At 0.505 µm with the single width convention, the January 1 fleet run
   observed 45.696/53.737 Ω and 0.2639/0.3477 Ω² at the low/high edges against
   the 45.749/53.739 Ω and 0.2051/0.3202 Ω² expectations above. Both checks
   passed, after the seeded open-strip control read 131.04 Ω differential. At
   125 °C and 1.2 V, four of 100 low-sheet draws fell below the 90 Ω floor, with
   a minimum of 89.584 Ω. All 100 high-sheet draws were inside the window
   (105.269–109.721 Ω). The 100 nominal global-sheet draws spanned
   93.379–103.846 Ω. All five jobs loaded the same `r3_cmc.osdi`.
   [Fleet reports and missed draws](../../sim/rx/records/20270101-202208-0e74dafc-rppd-corners/record.md)

   **PDK matching bound (EE F6).** MATRPPD = 15 nm (p.11, Target column) is the only
   PDK-sourced matching figure and is independent of the card's `gauss(1,1,…)` draw.
   Appendix A.ac (p.24) defines the standard deviation of the relative resistance
   mismatch between a pair as `k / sqrt(area)`. For one drawn 2.0 × 0.505 µm strip
   (1.010 µm²), `0.015 / sqrt(1.010) ≈ 0.01493`, **about 1.49 % pair mismatch at one
   sigma**. Extending it to this termination assumes independent, identical strips
   with area adding, no gradient and no systematic length or width delta (none of
   which A.ac covers): one resistor is then 1.49 % / √2 ≈ 1.06 %; a leg of two parallel
   strips (2.020 µm²) is 0.75 % (0.37 Ω of a 50 Ω leg); the differential sum of two
   independent legs is `0.015 / sqrt(2.020) × 50 Ω` ≈ **0.53 Ω** (1σ, 100 Ω nominal).
   No card-derived analytic estimate is offered as a cross-check: an earlier ≈0.70 Ω
   figure had no in-repository derivation and is not used. It is a first-order scale only: neither a worst-case process limit nor a
   differential yield measurement, and it leaves the length-delta term above
   unbounded. [Pinned PDF, p. 11 and p. 24](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/v0.3.0/ihp-sg13g2/libs.doc/doc/SG13G2_os_process_spec.pdf#page=24)
   The deterministic floor is therefore indeterminate at this geometry (not
   shown to hold, not shown to fail), and the runs cannot establish
   production yield. Selecting a production geometry
   needs contact characterization and mismatch analysis. Before ratifying R9,
   compare the 4 and 10 µm candidates across PVT with those effects included.
   [Global variation](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/v0.3.0/ihp-sg13g2/libs.tech/ngspice/models/resistors_stat.lib) · [Mismatch model](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/v0.3.0/ihp-sg13g2/libs.tech/ngspice/models/resistors_mod_mismatch.lib)

## Current density at the chosen geometry

Page 11 gives a maximum of 1.2 mA/µm for 11 years at 105 °C. With two
parallel 2 µm strips sharing current equally, that is 4.8 mA per leg.
For a balanced R22 pad loopback centered on the termination common mode,
R4's 500 mV peak-to-peak differential swing gives 250 mV peak across the
pair, or 125 mV peak per leg. Into a nominal 100 Ω differential load
the peak signal current is 2.5 mA per leg (0.625 mA/µm per strip).
Even at R9's proposed 90 Ω lower edge it is 2.78 mA per leg. A DC
common-mode offset adds leg current. Loopback qualification needs the
actual common modes, waveform and temperature. The page 11 lifetime
condition applies at 105 °C.

## Cross-check: the model card encodes the p.11 target column

`resistors_mod.lib`'s `.model res_rppd r3_cmc` (same pinned tarball) carries
`tc1=170e-6` (170 ppm/K), `tc2=0.4e-6` (0.4 ppm/K²), `tc1rc=-950e-6`
(−950 ppm/K), `rzspec=35e-6` (35 Ω·µm), `xw=0.006` (6 nm) — each equal to
the p.11 target column it corresponds to, and `rsh=rsh_rppd` reads the
corner parameter. The library's nominal model and the process spec's target
column are the same numbers (observed match, quoted 2026-11-23).

## Sheet resistance over R9's temperature range

PR #47 renumbered the ratification-scope decision from DR-014 at `8f213e3`
to DR-016 at `2a8069f`. Its R9 proposal reads
"untrimmed `rppd` spans about −10.5 %/+11.8 % **over −40…125 °C** … (PDK
process spec p.11)". The sheet component reproduces the approximate figures.
It does not bound the finished termination or establish a need to relax R9.
[DR-016, R9 proposal](https://github.com/2AMLogic/sg13g2-serdes/blob/2a8069f7315b6eba1ae57a87d31c2f9f3eca85df/spec/decisions/DR-016-ratification-scope.md#L67-L71)

Page 11 gives the sheet limits and nominal TC1 and TC2. Appendix A.af on
page 24 gives the quadratic temperature law and its 300 K reference
(26.85 °C). The calculation below uses the compact model's default
`tnom` of 27 °C, with `tcr = 1 + dT·(TC1 + dT·TC2)` and `dT = T − tnom`.
[Process specification, p. 24](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/v0.3.0/ihp-sg13g2/libs.doc/doc/SG13G2_os_process_spec.pdf#page=24) · [r3_cmc model](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/v0.3.0/ihp-sg13g2/libs.tech/verilog-a/r3_cmc/r3_cmc.va)

```
tcr(-40) = 1 + (-67)(170e-6 + (-67)(0.4e-6)) = 0.9904056
tcr(125) = 1 + ( 98)(170e-6 + ( 98)(0.4e-6)) = 1.0205016

low  edge: 235/260 x 0.9904056 = 0.895174  -> -10.48 %
high edge: 285/260 x 1.0205016 = 1.118627  -> +11.86 %
```

That matches −10.5 %/+11.8 % to 0.02 pp / 0.06 pp.

The −10.48 %/+11.86 % result covers sheet resistance over −40…125 °C
using the nominal temperature coefficients. Width variation and the two
contacts per strip are outside this calculation. The separate 2 µm
channel envelope (−10.95 %/+11.28 %) defines the two 27 °C sheet overrides
that the bench then sweeps over temperature using the pinned model. R9's
proposed DC tolerance still needs pad-level DC results across its specified
corners. A separate 100 Ω-referenced sweep on the revised CTLE with routed
pad capacitances and scaled ideal resistors gives a worst SDD11 of −18.089 dB
through 5 GHz over 81 cases. Extracted-pad return loss with the modeled
`rppd` termination remains open. [R9 sweep comparison](../../sim/bench/records/20261227-081925-e86a202-link-ctle0f02c15-27corners/r9-comparison.md)

For an analogous poly-resistor tolerance decision, the GF180 USB2 PHY
requires trim or active regulation for its 1.5 kΩ ±5 % D+ pull-up. DR-0010
records the trim-ladder geometry and its verification at 45 PVT corners.
If the wider untrimmed SG13G2 legs miss R9 across process, temperature and
mismatch, #143 can evaluate a test-set trim ladder or an impedance servo.
The GF180 result applies to its own process and pull-up.
Sibling precedent for an on-chip termination row is thin: no `*-serdes` sibling has
ratified one; gf180-tmds-tx puts the 50 Ω off-chip; sg13g2-aib T-07 is unterminated and
its T-08 is 40-80 Ω by choice. The nearest tight row (gf180-usb2-phy, ±5 %) needed a
trim ladder. An untrimmed ±10 % therefore exceeds sibling precedent; weigh #143 before
ratifying R9.
[GF180 USB2 PHY §5](https://github.com/2AMLogic/gf180-usb2-phy/blob/93b70c6842e1e90f9ad4858537b3d871f88efa8a/spec/usb2-device-phy.md#L153-L176) · [DR-0010](https://github.com/2AMLogic/gf180-usb2-phy/blob/93b70c6842e1e90f9ad4858537b3d871f88efa8a/spec/decisions/0010-dplus-pullup-trim-resistor-grid-snap.md#L59-L78)

## What cites this note

- `sim/rx/pad_ac_rppd*.request.json` / `sim/rx/run_rppd_corners.sh`: the RX
  termination bench whose `rppd` instances and window members trace their
  tolerance values to the figures above.
- The dated record that run writes under `sim/rx/records/`.
