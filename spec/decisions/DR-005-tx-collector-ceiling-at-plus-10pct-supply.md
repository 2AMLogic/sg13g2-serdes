# DR-005: TX stages with resistor loads to the rail cannot meet "no collector node > 1.32 V" at +10 % supply

- **Status**: proposed (ratification is the operator's act on merge)
- **Date**: 2026-10-27
- **Decided by**: Builder agent, issue #21

DR-NNN is the next unused number at merge time and is the permanent ID.

## Context

DR-003 / target-spec R3 forbid any HBT collector node above 1.32 V, which is also
the +10 % CML rail (1.2 V x 1.1). The first-cut TX pre-drivers load each collector with
a resistor to the rail, so the off-side collector rests at the rail and can only
go up from there. The PVT-edge sizing record
[`sim/tx/records/20261027-024044-2e55774/record.md`](../../sim/tx/records/20261027-024044-2e55774/record.md)
(simulated, sizing evidence, not a measurement) shows the four pre-driver output
nodes (`vc_max_pre_main_outp/outn`, `vc_max_pre_post_outp/outn`) above 1.32 V in
**all 18 corners at vdd = 1.32 V** (every process and temperature), by 8 mV to 30 mV
(worst 1.3503 V, ffe1_bcs/bcs/1.320 V/125 C). Every node of the line driver, the
tails and the bias stays below the limit (worst driver output 1.2961 V), and no
reverse Vbe is above 0.22 V against the 1.0 V limit. The same record shows the
collector-emitter voltage across those pre-driver pairs at most 1.054 V against the
1.4 V open-base BVCEO. The mux, FFE enable and level converter are MOS-dependent and
not simulated, so they are not covered by this finding.

## Options considered

1. **Lower the load reference.** Return the pre-driver loads to a node a few tens of
   mV below the rail (for example a diode-connected HBT or a small series resistor
   from the rail). Keeps R3 as written; costs headroom the stack barely has
   (tail Vce already 0.05 to 0.11 V at the low-supply corners) and swing.
2. **Clamp the pre-driver outputs** to the rail with a diode. Adds capacitance on a
   5 GHz node and conducts only above the rail, so it caps the overshoot at one
   diode drop, not at 1.32 V.
3. **Restate the limit on the device stress** (collector-emitter voltage against
   BVCEO) instead of node-to-ground. Measured Vce is well inside 1.4 V, but this
   relaxes R3, and agents do not relax the ratified spec to make results pass.
4. **`npn13G2V` on the pre-driver.** DR-003's fallback; fT 90 to 120 GHz is a poor
   fit for the stage after the final mux.

## Decision

Proposed: option 1 for the pre-drivers only, to be sized and re-simulated in a
follow-up (the loads return to the rail through a series resistor, or to a
diode-dropped node, chosen by re-running the same grid). R3 stays as written; option 3
is recorded as the alternative the operator may choose, and nothing here relaxes it.

## Consequences

- The T1 item 1 TX sources in this PR are committed with the violation recorded, not
  hidden; the sizing record is the evidence and is not edited after the fact.
- The pre-driver load change shifts the driver input common mode and swing; the grid
  must be re-run and a new record appended.
- The finding applies to any later stage with a rail-referenced resistive load and
  an off-side collector at the rail (RX buffers, the clock path).

## Note 2026-11-23: operator ruling and chosen load structure (issue #265)

The operator chose option `a` on #249 to keep R3 as written and redesign the
over-limit nodes. Issue #265 implements DR-005 option 1. A series resistor
connects `vdd` to the common load return in each cell. Both predriver instances
use 10 ohm (`RS`), and the mux uses 8 ohm (`RSm`).

Collector peaks stayed below 1.32 V across the 54 sizing cases, 45 mux cases
and 45 FFE-enable cases in the [TX stress record](../../sim/tx/records/20261123-211956-ee22e3c-vce/record.md).
The mux bench used five of R3's 15 independent MOS/HBT process pairings at
three supplies and three temperatures, covering 45 of 135 points. The other
90 mux points are unverified. With the assumed 0.4 V per-side clock swing and
a 6–10 ns observation window, the simulated mux collector peaked at 1.31848 V
at `ss_wcs/1.320V/-40C`, leaving 1.52 mV to the ceiling.

At 1.08 V, the minimum driver-tail Vce fell from 0.1089 V to 0.0959 V and the
minimum steady differential pad swing fell from 0.1320 V to 0.1238 V.
Ratification remains the operator's decision on merge.

## Note 2026-12-15: the mux load-return bypass (issue #249)

The series-returned loads left one residual R3 failure on the mux. At 1.320 V and
−40 °C the collectors peaked at 1.32028 V at `ss_wcs` and 0.300 Vpp per clock
input, and at 1.32001 V at `sf_typ` and 0.175 Vpp, in both cases over 6–10 ns
with the finest solver settings ([low-drive record](../../sim/tx/records/20261204-092628-09ffe70-mux-r3-swing/record.md)).
The cause is the clock crossover, not the settled level. Both tail switches are
half off for about 30 ps, the load current through `RSm` collapses from 1.7 mA to
0.2 mA, and the load return `vlm` rose from 1.306 V to within 2 mV of the rail
while the predriver emitter, following the rising common mode, coupled about
40 µA back through `Cje` into the high collector. The settled high collector sat
at 1.302 V, 18 mV under the rail; the crossover rode it up to the ceiling.

The correction keeps option 1 and adds `Cvlm`, a 58 × 58 µm MiM capacitor of
about 5 pF from `vlm` to `vss`, in the mux cell. It holds `vlm` at its
time-average across the crossover: the transient rise disappears and the settled
level moves down by `RSm` times the difference between the mean and settled load
current, about 6 mV at that corner. No DC current, load value or tail device
changes, so the output swing, the tail current and the predriver input common
mode are unchanged. The operator ruling of 2026-11-23 stands: R3 is as written.

Both corrected collectors stay under 1.32 V at all seven recorded samples and
all three solver settings, the highest reading 1315.50 mV, 4.50 mV under the
ceiling, with at most 0.04 mV of spread over the settings; the pre-correction
cell re-run in the same batch set reproduces the earlier record to 0.00 mV and
fails at eighteen of its twenty-one units
([correction record](../../sim/tx/records/20261215-172703-9138a97-mux-r3-fix/record.md)).
On the 0.4 Vpp-per-side bench the mux keeps its 43 passing corners and its two
low-supply misses to the microvolt, with no swing or edge-time change, and its
worst collector falls from 1.3185 V to 1.3100 V
([bench record](../../sim/tx/records/20261215-172210-ec3ecec-mos/record.md)).

The bypass costs area, not headroom: the cell grows from 137.6 × 91.1 µm to
137.6 × 158.5 µm ([layout record](../../layout/analog/tx/records/2026-12-15-t175257-86c0256/record.md)).
Two limits of this evidence stay open. Below about 0.200 Vpp per input the tail
current is so small that `RSm` drops almost nothing and the high collector rests
near the rail whatever this change does (1.3186 V at 0.100 Vpp, `ss_wcs`, −40 °C);
the rest of the drive range and the other process pairings are #338's to verify.
And the decks carry an ideal capacitor: the layout draws the bypass loop on the
cell's 0.2 µm metal3, and nothing extracts that loop's resistance or inductance.
