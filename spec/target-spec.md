# sg13g2-serdes target specification

**Status: PROPOSED — ratification PR open ([DR-017](decisions/DR-017-ratification-scope.md)); not ratified.** Ratification is the operator's act on
merge; no agent marks it ratified. Every number is labelled by its basis:
**PDK** (cited from a PDK document), **arith** (arithmetic written out in the
cited record), **sibling** (a sibling's ratified target, cited at a commit) or
**proposal** (an engineering judgement with reasoning in a decision record or
the row). The evidence in `sim/` (circuit simulation), `rtl/synth/sta/`
(pre-layout timing) and `layout/digital/` (routed timing and physical checks)
comes from design tools. No number here is a silicon measurement.
10 Gb/s is the driving target; 12.5 Gb/s shapes nothing (`CLAUDE.md`).

Decision records: [`decisions/`](decisions/). Basis of each budget, limits and validation gates: [`validation-plan.md`](validation-plan.md). Clock interface:
[`clock-requirement.md`](clock-requirement.md). Channel: [`channel/`](channel/README.md).

## Corner sets

Every recorded analog result states which set it ran. Corner names are the
PDK's (`libs.tech/ngspice/models/corner*.lib`).

| Set | Process | Supply | Temperature | Points |
|---|---|---|---|---|
| **PVT-full** | MOS lv and hv: `mos_tt/ss/ff/sf/fs` (5); HBT: `hbt_typ/bcs/wcs` (3), with CAP/RES/DIO corners ganged to the same typ/bcs/wcs index (ganging is a proposal; confirm in #3) | each rail −10 % / nominal / +10 % (proposal, **unconfirmed** as a PDK tolerance; see DR-003) | −40 / 27 / 125 °C (proposal, process spec Rev. 1.2 states temperature coefficients are extracted for −40…125 °C) | 5×3×3×3 = 135 |
| **PVT-edge** | `ss`+`hbt_wcs`, `ff`+`hbt_bcs`, `tt`+`hbt_typ` | worst-speed pairings only (low V/hot with ss/wcs, high V/cold with ff/bcs) plus nominal | the matching extremes | 7 |
| **TT-27** | `mos_tt`, `hbt_typ` | nominal | 27 °C | 1 (debug only, never a recorded result on its own) |

MOS and HBT corner families are independent libraries, so a "worst case" for a
mixed stage is not obvious; PVT-full crosses them (ganged with passives) rather
than assuming which pairing is worst. Statistical mismatch/Monte Carlo is run
only where a row says so (offsets, CDR samplers).

## Parameter table

The Verification column names the check for each target. Circuit benches and
records are under `sim/rx`, `sim/tx` and `sim/smoke`. The shared benches in
[`sim/bench/`](../sim/bench/) include the [R6 TX return-loss record](../sim/bench/records/20261112-r6-extracted-pad/record.md)
and the behavioural link bench. Its [R15 output](decisions/DR-011-output.txt)
reports simulated BER floors for CH-A at 10 Gb/s with recovered-clock jitter.
For the RTL baseline, the bench could not extrapolate an eye width at BER
10⁻¹² at any of the 27 corners. For DR-011 candidate 2, the narrowest
extrapolated eye width was +0.205 UI with one word of analog loop delay.
At five words it fell to −0.007 UI, closing the eye at BER 10⁻¹². Sampler
noise and offset, jitter inputs and analog loop delay are unfitted.
Validation against held-out transistor-level results remains open.

Digital evidence includes
pre-layout STA under `rtl/synth/sta/` and post-route STA, LVS and ERC records
under `layout/digital/`. DR-017 proposes ratifying the targets only.

| # | Parameter | Target | Fallback | Stretch | Verification | Corners | Basis |
|---|---|---|---|---|---|---|---|
| R1 | Line rate | 10 Gb/s | 5 Gb/s (full-rate, same 5 GHz clock) | 12.5 Gb/s (outside the clock band, see clock-requirement) | Rate is "met" when R15 BER ≤ 1e-12 (extrapolated) holds over R14 at that rate | PVT-full | CLAUDE.md; DR-001 |
| R2 | Architecture | Half-rate TX and RX at 5 GHz, 4-phase RX. HBT CML for the final 2:1 mux (S4), driver, RX front end, four sampling latches and 5 GHz clock path. **OPEN at 10 Gb/s:** the 16:1 CMOS word operating point (16 bits at 625 MHz SDR, 625 Mb/s/wire, 1.6 ns period). Also OPEN are the assignments of S1–S3, the divided clock path below 5 GHz and level conversion. | At 10 Gb/s, validation-plan G3 triggered B3 (32:1, 32 bits at 312.5 MHz). Selecting B3 requires a superseding decision record. The separate line-rate fallback is full-rate at 5 Gb/s. | quarter-rate RX (2.5 GHz) | For the 16:1 candidate, routed word-domain STA must close setup and hold across the specified liberty corners. Check each stage independently against DR-008-stage-boundaries and DR-017. S1 is 625 MHz DDR (1.25 Gb/s/wire, 0.8 ns transfer interval), S2 is 1.25 GHz (2.5 Gb/s/wire), S3 is 2.5 GHz (5 Gb/s/wire) and S4 is 5 GHz (10 Gb/s/wire). Assigning S1–S3 to CMOS requires stage-specific PVT post-layout STA or SPICE timing at those rates. Verify the integrated level converter at its assigned rate and load. | n/a (structural), timing per stage | DR-001 as qualified by DR-017 |
| R3 | Supplies and device flavours | CML 1.2 V ±10 % with `npn13G2` and thin-oxide MOS bias; digital 1.2 V thin-oxide; IO ring 3.3 V thick-oxide only; **no HBT collector node > 1.32 V to ground, transients included** (operator ruling on #249: keep this limit and redesign over-limit nodes; changing the Vc limit needs a superseding operator decision); HBT stress also assessed per device including transients. **Additional Vce ceiling deferred** (DR-017 §Decision), and it does not replace the collector-to-ground check. The candidate 1.26 V is 90 % of the 1.4 V open-base BVCEO. The operator must decide the margin for driven bases and the applicable RX input envelope; no reverse Vbe > 1.0 V (BVEBO 1.0 V, taken at 100 %, no derating: proposal, flagged for the operator) | `npn13G2V` on ~1.8–2.0 V CML rail | — | Extract the transient collector-to-ground voltage of every HBT collector node per corner and grade it against 1.32 V (Vce alone cannot grade it, because the emitter voltage varies). Record per-device transient Vce and reverse-Vbe peaks over the input envelope. Check simultaneous Vce, Vbe and collector current per emitter stripe against the pinned model ranges (DR-017). Flag out-of-range points and missing coverage before grading device stress | PVT-full, incl. the +10 % supply | PDK (breakdown), operator ruling #249 (1.32 V collector limit); proposal (rails, 90 % Vce derating, reverse-Vbe limit); DR-003, DR-017 |
| R4 | TX differential output swing into 100 Ω | 500 mVppd | 300 mVppd | 800 mVppd | Transient, 100 Ω differential load, PRBS-7, measure steady-state swing; loaded by the R18 pad model | PVT-full | proposal |
| R5 | TX FFE | 2 taps (main + 1 post-cursor); post-cursor de-emphasis 0–6 dB in ≥ 4 steps | no FFE | 3 taps | Pulse response measured in simulation; step-by-step against the model | PVT-full | proposal (README draft) |
| R6 | TX output return loss (SDD22, 100 Ω) | ≤ −10 dB from DC to 5 GHz | ≤ −8 dB to 5 GHz | ≤ −10 dB to 7.5 GHz | AC/S-parameter of driver + pad network, driver on | PVT-full | proposal |
| R7 | TX rise/fall (20–80 %) | ≤ 30 ps (0.3 UI) | ≤ 50 ps (0.25 UI at 5 Gb/s) | ≤ 25 ps | Transient step, R4 load | PVT-full | proposal |
| R8 | RX input sensitivity | 50 mVppd at the pad for BER 1e-12 (extrapolated) after R14 | 100 mVppd | 25 mVppd | Statistical-eye with sampler offset/noise from Monte Carlo records (DR-002) | PVT-full + MC on samplers | proposal |
| R9 | RX termination and return loss | 100 Ω differential ±15 % untrimmed (the `rppd` window over −40…125 °C is about −10.5 %/+11.8 % per the PDK process spec p.11; **that figure is not yet reproducible from a committed source in this repo**, DR-017/G1; until then the ±15 % is a proposal, not PDK-basis); SDD11 ≤ −10 dB to 5 GHz | ≤ −8 dB to 5 GHz (SDD11 fallback, unchanged from the base row; no fallback is proposed for the resistance tolerance) | ±10 % with a named trim/calibration mechanism; ≤ −10 dB to 7.5 GHz | DC resistance and AC/S-parameter of termination + pad | PVT-full, incl. resistor corners | proposal |
| R10 | RX CTLE | peaking 0–10 dB at 5 GHz in ≥ 8 steps (covers CH-A's 10.18 dB with margin for FFE to share) | peaking 0–6 dB | + 1 DFE tap (not designed) | AC response per setting; combined channel+FFE+CTLE pulse response | PVT-full | proposal; R14 |
| R11 | CDR | bang-bang (Alexander), half-rate, 4 phases, digital loop filter | CTLE only, forwarded clock (no CDR) | — | Time-domain behavioural model fitted to latch records (DR-002); lock/hold from simulation | PVT-edge for the loop, PVT-full for the latch fits | README draft; DR-002 |
| R12 | Jitter-tolerance mask (sinusoidal, UIpp) | ≥ 0.15 above 10 MHz; −20 dB/dec up to ≥ 1.5 at 1 MHz and ≥ 15 at 100 kHz | ≥ 0.1 above 10 MHz, ≥ 1 at 1 MHz | ≥ 0.2 above 10 MHz | Statistical sim sweeping SJ amplitude vs frequency to BER 1e-12 | PVT-edge | proposal; shape is common practice, **not taken from a named standard** |
| R13 | Frequency-offset tolerance | ±300 ppm | ±100 ppm | ±500 ppm | CDR behavioural run at offset, no slips over 1e6 UI | PVT-edge | proposal |
| R14 | Channel loss at Nyquist | CH-A: 10.18 dB @ 5 GHz | CH-B: 5.09 dB @ 5 GHz (CH-A at 5 Gb/s: 5.65 dB @ 2.5 GHz) | CH-A at 12.5 Gb/s: 12.38 dB @ 6.25 GHz | Committed model `channel/channel_model.py`; fed to the statistical sim | n/a (a model) | proposal; DR-004 |
| R15 | Error-rate method | PRBS-31; statistical eye + behavioural CDR; 1e-12 by dual-Dirac extrapolation; labelled simulated/extrapolated, never measured | PRBS-7 | — | DR-002 | PVT-full for stage records | DR-002 |
| R16 | Power per lane (TX+RX+CDR+pads, **excluding** clock source) | ≤ 150 mW (15 mW/Gb/s) | ≤ 250 mW | ≤ 100 mW | DC supply power at nominal rails over PRBS-31, from block simulations summed | PVT-full | proposal, not derived from a device-level estimate yet |
| R17 | Area per lane (core + pads) | ≤ 1.0 mm² | ≤ 2.0 mm² | ≤ 0.6 mm² | Layout bounding box | n/a | proposal; shuttle area limit unknown |
| R18 | Pad capacitance budget at 5 GHz (signal pad incl. ESD) | ≤ 100 fF | ≤ 150 fF | ≤ 60 fF | Extracted/EM pad+ESD model at 5 GHz; **the PDK's `bondpad` model is an empty placeholder** (`sg13g2_bondpad.lib`), so no value comes from the PDK | PVT-full (ESD junction caps vary) | proposal; see Pads |
| R19 | ESD | HBM 2 kV target on supply and non-HS pins; high-speed pins protected by the smallest PDK diode clamp that meets R18 (level to be measured, none claimed) | 1 kV HBM | 4 kV HBM | Extracted clamp characteristics only; no ESD qualification claim | n/a | proposal; see Pads |
| R20 | Clock requirement | 5.0 GHz, 4 phases, duty ±1 %, quadrature ±2°, RJ ≤ 0.5 ps rms | duty ±2 %, quad ±5° | — | See `clock-requirement.md` | PVT-full on the receiving buffer | proposal |
| R21 | Signoff | DRC + LVS clean, pads included, post-layout re-verified | — | — | `klt drc` / `klt lvs`; deck-gap issues filed at `2AMLogic/klayout-tools` | n/a | README draft |
| R22 | On-chip test access | PRBS-7/31 generator and checker with error counter; TX→RX loopback (serial, at the pad side) and parallel loopback; eye monitor by stepping sampling phase and sampler offset; all through a ≤ 8-pin digital control/readout | PRBS checker + parallel loopback only | — | RTL tests + behavioural eye-monitor sim | n/a | proposal; answers open question 3 |

HBT breakdown limits on every node that sees the CML rail (PDK process spec
Rev. 1.2 §3, min column; open-base BVCEO; node and Vce stress are extracted in the `sim/rx` and `sim/tx` records, which are simulated, not measured, and not ratified; see DR-003 and DR-017):
`npn13G2` BVCEO 1.4 V, BVCBO 3.8 V, BVEBO 1.0 V. R3 keeps the operator's 1.32 V collector-to-ground limit (#249) and proposes, in addition, 90 % of BVCEO for Vce and BVEBO for reverse Vbe. DR-017 defers the additional Vce ceiling and its applicability to driven bases; it does not defer or relax the 1.32 V collector limit.

### Pads and ESD (R18, R19)

What the PDK offers (`libs.ref/sg13g2_io`, `libs.tech/ngspice/models`): a CMOS
IO-cell library (3.3 V IO, diode and clamp cells such as `sg13g2_DCNDiode`,
`sg13g2_Clamp_N43N43D4R`), ESD diode models (`sg13g2_esd.lib`, e.g.
`diodevdd_2kv`) and ESD clamp device recognition (`nmoscl_2`, `nmoscl_4`,
`scr1`). The `bondpad` model is a placeholder. DR-012 combines extracted
pad metal with simulated ESD clamps and gives a lower bound of 119.5–125.9 fF
per leg at 5 GHz, above R18’s 100 fF target.
[Pad extraction and model limits](decisions/DR-012-pad-cap-extracted-r18.md)

The 2026-11-12 R6 driver-on return-loss run used the extracted pad metal and
simulated clamps at 27 corners with typical resistor sheet resistance. Its
deck predates the series resistor added to the predriver load return. R6
remains open for the revised circuit over PVT-full, including resistor corners.
The R4 loaded swing and R9 RX return-loss checks also remain open.
[R6 simulation record](../sim/bench/records/20261112-r6-extracted-pad/record.md) ·
[Predriver revision](https://github.com/2AMLogic/sg13g2-serdes/commit/bad094e0d10ce2478881616078e93d98d4e15a9d)

## Open questions: disposition

| Question | Disposition |
|---|---|
| Does ngspice simulate HBT CML at 5 GHz with acceptable runtime and convergence across all corners, and with which HBT model? | **Full-corner CML coverage open.** Issue #3 covered model bring-up. The PDK ships VBIC (`sg13g2_hbt_mod.lib`, corners `cornerHBT.lib`: `hbt_typ/bcs/wcs`). The klt 0.9.0 bring-up smoke grid passed 11/11 corners (`sim/smoke/records/20261110-222416-506b37e`); the HBT CML stages themselves are only first-cut simulated (`sim/rx`, `sim/tx`), none ratified. |
| Can a bang-bang CDR be verified credibly with behavioural models fitted to transistor-level latch results, and how is the fit validated? | **Answered as a procedure in DR-002** (fit on a subset, validate on held-out corners/stimuli, stated tolerance); whether the fit passes is **open**. Owner: the CDR-verification issue to be filed under the T1 tracker (#5). |
| What on-chip test access does a shuttle part need? | **Answered as a proposal: R22.** |

## Not decided here

Line coding/protocol; the clock source (see clock-requirement.md); the
`consumes:` manifest (operator decision); any schematic or RTL.
