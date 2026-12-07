# Source note: the `rppd` tolerance window (R9, gate G1 of #238, issue #240)

**Committed source for the `rppd` process-tolerance window.** This note quotes
the PDK's own process specification so R9's resistor-corner column can cite a
committed, page-level source instead of an unreproducible figure. It is a
quotation plus labelled arithmetic; nothing here is a measurement, and no
number in `spec/target-spec.md` is changed by it (agents do not relax the
ratified spec; a mismatch is reported, not edited in).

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
   `rzspec` is scaled to give `rz = 35 Ω·µm / 2.036 µm = 17.191 Ω` at the low
   edge and `35 / 1.976 = 17.713 Ω` at the high edge (rather than 17.5 Ω at
   both). A single axis value selects the edge and the bench derives both terms
   from it. A window run that moved only the body term, as in the 20261204
   record, understated the low edge by about 0.56 Ω.

   The percentages exclude three effects. (1) The metal-to-body resistance
   RCRPPD (35 Ω·µm) enters as the model's `rc = rz = rzspec/w` at **each of a
   strip's two contacts**, so a w = 2 µm strip has 17.5 Ω per contact; with m
   strips in parallel the contact term per side is `2·rz/m` (17.5 Ω at m = 2
   only). (2) The IHP wrapper adds 6 nm to the drawn width before the compact
   model applies its own `xw` = 6 nm, so the effective width is w + 0.012 µm.
   For the bench geometry (l = 0.5015 µm, m = 2, rsh = 260) the first-order
   nominal is `[2·17.5 + 260·0.5015/2.012]/2 ≈ 49.90 Ω` per side.
   (3) Page 11 gives no process limits for the length delta. The pinned
   `res_rppd` card leaves the model's length offset `xl` at zero. At a
   drawn length of 0.5015 µm, just above the 0.50 µm SalBlock minimum, a
   10 nm change in effective length alone would change channel resistance
   by 2.0 %. The window holds length fixed. (Pinned
   [wrapper](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/v0.3.0/ihp-sg13g2/libs.tech/ngspice/models/resistors_mod.lib),
   [r3_cmc equations](https://github.com/IHP-GmbH/IHP-Open-PDK/blob/v0.3.0/ihp-sg13g2/libs.tech/verilog-a/r3_cmc/r3_cmc.va).)

   The 12 nm offset describes the pinned v0.3.0 simulation. Page 11 gives
   a single 6 nm target for DWRPPD. The LDO project documented the same
   double application. Upstream subsequently changed the wrapper to use a
   corner parameter alongside the model's static offset. Rerun the sizing
   bench when the PDK pin changes. [LDO DR-0006](https://github.com/2AMLogic/sg13g2-ldo/blob/e913dec0effe83cc8731c0c6846265e0d422668d/spec/decision-records/DR-0006-rhigh-family-width-offset-double-count.md) · [IHP issue 1235](https://github.com/IHP-GmbH/IHP-Open-PDK/issues/1235) · [IHP PR 1286](https://github.com/IHP-GmbH/IHP-Open-PDK/pull/1286)

   Page 11 gives only targets for RCRPPD and its temperature coefficient
   TC3NRPPD. Contacts account for 17.5 Ω of each nominal 49.90 Ω leg.
   Without contact process limits, these simulations cannot establish R9's
   ±10 % tolerance at this geometry. The RX bench crosses both channel
   edges with −40, 27 and 125 °C at nominal supply and reports loaded pad
   impedance magnitude at 0.1 and 5 GHz.

   A first-order width sweep illustrates the sizing tradeoff. Keep two
   strips and solve the pinned model above for a 50 Ω leg at 27 °C. At
   widths of 2, 4 and 10 µm, the strip lengths are 0.503, 1.273 and
   3.581 µm and contacts contribute 35 %, 17.5 % and 7 % respectively.
   The deterministic runs omit the statistical card's 3.3 % global
   sheet-resistance sigma and local sheet and length mismatch. With the
   contact term moved with the width limit, the hot low-sheet window edge
   simulates at 89.97 Ω under symmetric drive and the 100 MHz load, as built
   with mixed width conventions on the two series terms; either consistent
   convention gives 90.06–90.15 Ω, so the edge is indeterminate against the
   90 Ω floor as far as the width-convention artifact goes (±≈0.2 Ω; the W-plug
   contact term of appendix A.ae is not modelled). That ±≈0.2 Ω is **not** the
   uncertainty of the edge: the unbounded length delta (≈1.2 Ω differential per 10 nm:
   2.0 % of a 29.4 Ω/side body at l = 0.5015 µm, both sides) is about 6x larger and the
   PDK matching bound (≈0.53 Ω, derived below) about 2.5x larger, so the band to quote is
   **at least ±1 Ω**. The requests also carry RES/HBT/CAP/DIO sections and **no MOS section**,
   while the measurand is the loaded pad impedance with a code-0 CTLE on the pad
   (worth ≈0.1 Ω, three times the 0.03 Ω margin of the withdrawn grade; the ≈0.1 Ω is reported by the EE key, not re-derived in this repository): the MOS
   corner axis is **not simulated**. `res_typ_stat` (100
   samples, nominal deck) stays within 92.9–103.3 Ω. It is the only valid
   statistic, and it describes the **hot nominal population**, not the window edge:
   all 100 samples are `res_typ_stat/novdd/125C` on the nominal deck (global sheet
   sigma only; mean 97.88 Ω, sample σ 2.358 Ω). The 90 Ω floor is 3.3σ below that
   nominal mean. It is **not** margin at the hot low-sheet edge: the edge deck
   (`p11x=0`, 89.97 Ω hot deterministic) has no valid differential mismatch
   distribution. Local
   mismatch is withdrawn and not yet replaced. The earlier local-mismatch
   figures (`res_typ_mismatch`: 22 of 100 below 90 Ω, σ 1.02 Ω) graded the
   positive pad current alone and are **withdrawn**, see the Erratum in
   `sim/rx/records/20261207-070856-adfe6f6-rppd-corners/record.md`. The bench
   now senses `(I(Vip) − I(Vin))/2` (commit `ca22835`); its rerun is pending
   (batch capacity refusal on 2026-12-07), so there is no valid differential
   mismatch statistic yet. The `res_typ_mismatch` card also draws its local
   deviations with `gauss(1,1,…)` and the report lists `active=null`: check a
   single-leg control against the model's expected mean and variance, and
   record the loaded `r3_cmc.osdi` digest, before interpreting the rerun. No
   report pins that digest, so the model that is the DUT is unpinned:
   2AMLogic/klayout-tools#5562 (closed, complete) adds the recording, but the pin is
   klt 0.9.0, which predates it. Re-run on a klt that records the digest before R9 is
   ratified.

   **PDK matching bound (EE F6).** MATRPPD = 15 nm (p.11, Target column) is the only
   PDK-sourced matching figure and is independent of the card's `gauss(1,1,…)` draw.
   Appendix A.ac (p.24) defines the standard deviation of the relative resistance
   mismatch between a pair as `k / sqrt(area)`. For one drawn 2.0 × 0.5015 µm strip
   (1.003 µm²): `0.015 / sqrt(1.003) = 0.01498`, **about 1.50 % pair mismatch at one
   sigma**. Extending it to this termination assumes independent, identical strips
   with area adding, no gradient and no systematic length or width delta (none of
   which A.ac covers): one resistor is then 1.50 % / √2 = 1.06 %; a leg of two parallel
   strips (2.006 µm²) is 0.75 % (0.37 Ω of a 50 Ω leg); the differential sum of two
   independent legs is `0.015 / sqrt(2.006) × 50 Ω` ≈ **0.53 Ω** (1σ, 100 Ω nominal).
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
corners. Its return-loss target needs a 100 Ω-referenced SDD11 sweep with
the extracted pad through 5 GHz.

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
