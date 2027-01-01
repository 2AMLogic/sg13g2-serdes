# DR-001: Line rate, rate architecture, HBT/CMOS split, serialization ratio

- **Status**: proposed (ratification is the operator's act on merge). Decision 3 and
  the 16:1 row follow DR-008 decision 1 (B1), ratified 2026-12-06; see
  "Reconciliation with DR-008" at the end of this record.
- **Date**: 2026-10-17 (decision 3 reconciled 2026-12-07)
- **Decided by**: Builder agent, issue #2; decision 3's partition wording by the
  operator ruling of 2026-12-06 on issue #253
- **Fixes rows**: target-spec R1, R2

## Context

`CLAUDE.md` fixes 10 Gb/s as the target, 5 Gb/s the fallback, 12.5 Gb/s a
stretch that must not drive architecture. The only clock sources in the
catalog are LC-based at 4.5–5.5 GHz (`sg13g2-vco` @ `6e6e830`, ratified as
targets; see [clock-requirement.md](../clock-requirement.md)); the ring PLL
`sg13g2-pll` @ `880d797` reaches 445–1562 MHz.

## Options considered

| Option | Clock at 10 Gb/s | Verdict |
|---|---|---|
| Full-rate | 10 GHz | Needs a clock twice the VCO band's top end (5.5 GHz); no sibling can supply it. Rejected. |
| **Half-rate** | **5 GHz** | Inside the VCO band; rising and falling edges each carry one bit. Chosen. |
| Quarter-rate | 2.5 GHz | Below the VCO band; needs a divider tree and 8 phases. Kept as the RX *stretch* only if half-rate samplers fail, as the README draft already lists. |

Serialization ratio / word width (CMOS side of the boundary):

| Ratio | Parallel clock at 10 Gb/s | Verdict |
|---|---|---|
| 8:1 | 1.25 GHz | Too fast for the CMOS standard cells; rejected. |
| **16:1** | **625 MHz** (5 GHz / 8) | Chosen: the proposed word clock, a 4-stage 2:1 tree, all four stages CML (DR-008 decision 1). |
| 32:1 | 312.5 MHz | Fine for timing but a larger mux/demux tree and wider PRBS datapath for no benefit. |

## Decision

1. **Line rate**: 10 Gb/s target. The 5 Gb/s fallback runs **full-rate on the
   same 5 GHz clock** (not half-rate at 2.5 GHz, which is outside the VCO
   band). The 12.5 Gb/s stretch would need 6.25 GHz half-rate, outside the
   band; it is recorded as a clock gap only and shapes nothing.
2. **Half-rate on both sides.** TX: 5 GHz differential clock (2 phases) into
   the final 2:1 CML mux. RX: 4 phases (0/90/180/270°) at 5 GHz; two samplers
   take data on 0°/180°, two take edges on 90°/270° (Alexander bang-bang).
3. **HBT CML**: the whole serializer and deserializer 2:1 tree (S4, S3, S2,
   S1), the line driver and its pre-driver, the RX input buffer/CTLE, the
   four sampling latches, the 5 GHz clock buffers/quadrature path and the
   divider chain 5 → 2.5 → 1.25 → 0.625 GHz. **CMOS**: everything from the
   625 MHz word boundary down (PRBS generator/checker, CDR digital filter,
   control, loopback muxes). The CML-to-CMOS boundary sits at the 625 MHz word
   boundary (DR-008 decision 1, ratified 2026-12-06): the level converters
   there carry the 16 TX word wires, the 32 RX sample wires (16 data and 16
   edge) and the word clock; level-conversion stage is a design item.
4. **Parallel word**: 16 bits at 625 MHz in each direction, raw bits only. The
   RX side also delivers 16 edge samples per word (`rx_edge_word`, DR-008).
5. **Lanes**: one.

## Consequences

- The clock requirement (5 GHz, 4 phases, tight duty/quadrature error) is
  what makes the clock interface the risk; see clock-requirement.md.
- HBT supply and breakdown limits constrain the CML rail: DR-003.
- Changing any item needs a superseding record. No agent relaxes this to
  make results pass.

## Reconciliation with DR-008 (2026-12-07, issue #253)

DR-008 decision 1 (B1) was ratified by the operator ruling of 2026-12-06. On
the ruling's instruction the partition wording above was corrected in the same
change; this record was never ratified as a whole and its other decisions and
rows are unchanged. The wording each edit replaced:

| Location | Replaced | By |
|---|---|---|
| Decision 3, HBT CML list | "the last 2:1 serializer stage, ... the four sampling latches and the 5 GHz clock buffers/quadrature path" | the whole serializer and deserializer 2:1 tree (S4, S3, S2, S1), ..., and the divider chain 5 → 2.5 → 1.25 → 0.625 GHz |
| Decision 3, CMOS list | "everything below 625 MHz (the serializer tree down to 16:1, deserializer, PRBS generator/checker, ...)" | everything from the 625 MHz word boundary down (PRBS generator/checker, ...) |
| Decision 3, boundary | "sits at the first divided clock" | sits at the 625 MHz word boundary; 16 TX word wires, 32 RX sample wires and the word clock cross it |
| 16:1 table row | "a 4-stage 2:1 tree whose last two stages are CML" | "a 4-stage 2:1 tree, all four stages CML (DR-008 decision 1)" |

Decision 4's sentence about the edge samples is an addition; its parallel-word
text is unchanged.
