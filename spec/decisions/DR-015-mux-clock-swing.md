# DR-015: TX mux clock swing

- **Status**: proposed
- **Date**: 2026-11-10
- **Decided by**: builder (issue #98); ratification is an operator step

> **2026-12-29 (issue #336):** the slow-corner switching failure reported below
> belongs to the earlier 8 µm cell. The 6 µm cell on `main` passes the cited
> schematic bench. See the [note at the end](#2026-12-29-note-issue-336-the-adopted-mux-switches-at-the-bound).
>
> **2026-12-31 (issue #520):** that 45-corner pass did not hold once the MOS,
> HBT and resistor sections were untied. See the
> [second note](#2026-12-31-note-issue-520-first-squarer-inverter-widened).

## Context

The `mux2to1_cml` bench drives `ckp` and `ckn` in antiphase from 0.4 to
0.8 V on each node (0.4 Vpp per side, 0.8 Vpp differential). The sibling
specs cover different interfaces from the mux's AC-coupled clock inputs.
The sweep tests how the mux output responds to the assumed input swing.

## Options considered

1. Keep the 0.4 V per side bench, say nothing: a mismatch nobody wrote down.
2. Sweep the per-side clock swing on the existing cell and write down what the
   output does (chosen). Sweep: 0.1, 0.2, 0.3 V per side at a fixed 0.6 V
   centre, same 45 corners (5 process x 3 supply x 3 temperature) as the
   default record, on the batch fleet (klt 0.9.0): record
   `sim/tx/records/20261110-232100-f7361f7-ckswing/`. The 0.4 V point is the
   existing record `20261110-224611-4092fc2-mos`, not repeated.
3. Size a clock buffer here: out of scope (no PLL/VCO/buffer design in this repo).

## Decision

**Result.** The mux output differential peak-to-peak keeps rising with clock
swing across the whole sweep, including 0.3 V to 0.4 V per side; no swept swing
saturates it. **A minimum swing at which the mux is "fully switched" was not
found, and is not claimed.** Output peak-to-peak (mV, simulated, sizing
evidence, not a measurement):

| corner | 0.1 V/side | 0.2 | 0.3 | 0.4 (existing record) |
|---|---|---|---|---|
| tt_typ 1.20 V 27 C | 81 | 211 | 382 | 491 |
| ff_bcs 1.32 V -40 C | 262 | 531 | 602 | 619 |
| ss_wcs 1.20 V -40 C | 5.1 | 16 | 43 | 104 |
| ss_wcs 1.08 V 27 C | 2.4 | 5.5 | 12.7 | 31 |
| ss_wcs 1.08 V -40 C | 0.1 | 0.1 | 0.5 | 4.1 |

**Requirement stated** (per node and differential, with load): the mux clock
input needs **at least 0.4 V per side (0.8 V differential peak-to-peak)**,
centred near 0.6 V, into the mux's clock squarers (AC-coupled, self-biased) and
the load of that cell. This is a **lower bound, not a sufficient figure**: at
0.4 V per side the output at `ss_wcs` is 4.1 mV (1.08 V, -40 C) and 31 mV
(1.08 V, 27 C), i.e. **not switched**. That is recorded as a failing
requirement at the slow corner; the bench was not adjusted to hide it. The
needed swing at the slow corner is above 0.4 V per side and was not swept
(scope: the sweep answers whether 0.4 V is generous; it is not).

**Comparison at the revisions pinned in [the clock requirement](../clock-requirement.md).**

| Sibling | Specified interface and load | Does it establish 0.8 Vpp differential at the 5 GHz mux inputs? |
|---|---|---|
| `sg13g2-vco` | Row 7 targets ≥ 0.40 Vpp differential across the unbuffered tank, equivalent to 0.20 Vpp per node for equal antiphase swings. The grading load is the tank alone. [VCO row 7](https://github.com/2AMLogic/sg13g2-vco/blob/2f8af57623c8098bbb12b7903616f00f10c818bc/spec/target-spec.md#L126) | No. The tank target is half the mux lower bound, and adding the squarers changes the load. |
| `sg13g2-pll` | Row 14 proposes single-ended buffer levels of VOH ≥ 0.9 × VDD and VOL ≤ 0.1 × VDD into ≤ 50 fF. The recorded band tops out at 1562 MHz. [PLL rows 1 and 14](https://github.com/2AMLogic/sg13g2-pll/blob/3484d5ed5c25fb65a6694b8ca9254b4b08417a9e/spec/target-spec.md#L79-L92) | No. The levels apply to one pin, and 5 GHz is outside the recorded band. There is no differential swing specification at the squarers. |
| `sg13g2-lc-pll` | I6 imports the VCO's 0.40 Vpp differential tank target. The first stage and its routing may add at most 2.1 fF differential at 5 GHz. [LC PLL load budget](https://github.com/2AMLogic/sg13g2-lc-pll/blob/0508e2fdb9c0ab2970716d5f39f587140bc1b261/spec/target-spec.md#L42-L70) | No. Q1 leaves the output buffer open, and the spec gives no delivered swing into the squarers. [LC PLL Q1](https://github.com/2AMLogic/sg13g2-lc-pll/blob/0508e2fdb9c0ab2970716d5f39f587140bc1b261/spec/target-spec.md#L191-L192) |

## Consequences

- `spec/clock-requirement.md` "Level / load" row gains this requirement.
- The bench stays at 0.4 V per side; `sim/tx/make_tb.py` gains a swing
  parameter defaulting to today's value (default decks byte-identical), and the
  sweep decks use a separate `tx_mosck_` prefix so `sim/tx/run_sizing.sh mos`
  and its record are unchanged.
- The mux does not close at `ss_wcs`/1.08 V at 0.4 V per side. Whether a larger
  swing closes it, or the squarer/tail sizing must change, is open work on the
  mux cell, not a clock-provider question alone.
- The three sibling issues cite this proposal by its draft filename,
  `DR-009-mux-clock-swing.md`. Its permanent reference is DR-015.
  [VCO #319](https://github.com/2AMLogic/sg13g2-vco/issues/319) · [PLL #312](https://github.com/2AMLogic/sg13g2-pll/issues/312) · [LC PLL #206](https://github.com/2AMLogic/sg13g2-lc-pll/issues/206)

## 2026-12-29 note (issue #336): the adopted mux switches at the bound

The sweep, the "not switched" statement and the "does not close" consequence
above are kept as written. They describe `mux2to1_cml` with both
second-inverter NMOS devices (`XMN2a`, `XMN2b`) at **8 µm**. `main` now carries
the cell with both devices at **6 µm** (commit `5689840b`, PR #491). For that
cell, under the bench conditions below, this note supersedes the earlier
switching conclusion.

**Result (schematic simulation, not a measurement).** At 0.400 Vpp per input
the 6 µm cell reaches both +33 mV and -33 mV on `v(mp)-v(mn)` in all 20 settled
cycles (6 to 10 ns) at each of the 45 sampled corners (5 process x 3 supply x
3 temperature). Its worst margin is +4.1707 mV, at `ss_wcs`/1.08 V/-40 C. In
the same comparison the 8 µm control passes 43 of 45.

| Corner | 8 µm control | 6 µm cell on `main` |
|---|---|---|
| `ss_wcs`, 1.08 V, -40 C | 4.1062 mVpp, 0/20 cycles | 76.5707 mVpp, 20/20 cycles, margin +4.1707 mV |
| `ss_wcs`, 1.08 V, 27 C | 31.2188 mVpp, 0/20 cycles | 198.3729 mVpp, 20/20 cycles, margin +61.4415 mV |

**Bench conditions.** Ideal complementary 5 GHz clocks about 0.6 V with 20 ps
edges, data A held 1 and B held 0, and the mux loaded by the production
predriver with 20 fF on each predriver output. The +-33 mV screen is 3 mV
beyond the bench's +-30 mV timing thresholds; it is not a ratified spec row.
[45-corner comparison record](../../sim/tx/records/20261227-162959-0ad7e272-mux-w6-pvt/record.md)

**What this does not show.** The evidence is this schematic bench only. It does
not cover extracted parasitics, mismatch Monte Carlo, other input waveforms,
data patterns or loads, delivery of the clock at the loaded pins, or R4 at the
TX pads. The clock-swing sweep below 0.400 Vpp has not been run on the 6 µm
cell, so the sweep table above remains 8 µm evidence.

**Requirement unchanged.** The bound stays at **0.400 Vpp per loaded 5 GHz clock
input (0.800 Vpp differential)**, as a lower bound and not a saturating swing.
Status stays `proposed`; no spec row is ratified or relaxed.

## 2026-12-31 note (issue #520): first squarer inverter widened

The 6 µm cell of the note above, with MOS, HBT and RES sections varied
independently (405 points), misses the +-33 mV screen at 0.400 Vpp at 5 points
with 20 ps edges and 9 with a 5 GHz sinusoid, all `mos_ss`/1.08 V/-40 C.
`XMP1a`/`XMP1b` are now 12 µm (was 8) and `XMN1a`/`XMN1b` 6 µm (was 4).

**Result (schematic simulation, not a measurement).**

| Clock at each pin, 0.400 Vpp | Baseline | Candidate | Candidate worst margin to 33 mV |
|---|---:|---:|---:|
| 20 ps linear edges | 400 of 405 | 405 of 405 | +21.08 mV |
| 5 GHz sinusoid | 396 of 405 | 405 of 405 | +5.07 mV |

The sinusoid can be claimed on this grid, so no change to the 0.400 Vpp
interface or the operating envelope is proposed.
[Record](../../sim/tx/records/20261231-074500-30b4148a-mux-inv1/record.md)

**What this does not show.** No extracted parasitics, mismatch Monte Carlo,
non-zero source impedance, other data patterns or loads, or delivery of the
clock at the pins. The wider devices load the clock pins more through the
unchanged coupling capacitors; the input capacitance was not measured. CAP
stays tied to RES. Status stays `proposed`.
