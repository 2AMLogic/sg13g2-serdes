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

The 8 µm trial keeps option 1 and adds `Cvlm`, a 58 × 58 µm MiM capacitor of
about 5 pF from the common load return `vlm` to `vss`. A brief drop in mux
load current at the clock crossover would reduce the voltage drop across `RSm`.
The bypass can limit how quickly `vlm` rises during that interval.
The proposed 30 ps current deficit, 40 µA of predriver junction-capacitance
current and 6 mV settled collector shift at 0.300 Vpp were design estimates.
The December 29 note below withdraws that attribution.
The archived low-drive simulations report collector maxima over 6–10 ns and
each half of that interval. The 2026-11-23 ruling retains the 1.320 V ceiling.

Both corrected collectors stay under 1.32 V at all seven recorded samples and
all three solver settings, the highest reading 1315.50 mV, 4.50 mV under the
ceiling, with at most 0.04 mV of spread over the settings; the pre-correction
cell re-run in the same batch set reproduces the earlier record to 0.00 mV and
fails at eighteen of its twenty-one units
([correction record](../../sim/tx/records/20261215-172703-9138a97-mux-r3-fix/record.md)).
On the 0.4 Vpp-per-side bench both versions pass 43 of 45 corners. Both miss
the ±30 mV thresholds at `ss_wcs`, 1.08 V, −40 °C and 27 °C (#336). The
largest absolute change in differential peak-to-peak swing is 0.272 mV across
45 pairs. The largest absolute change in a same-edge ±30 mV duration is
0.0228 ps across 43 rise and 43 fall pairs. The worst collector falls from
1.3185 V to 1.3100 V. The bench also records average predriver input common
mode and average total supply current. Transient common mode and individual
tail currents were not recorded.
[Paired switching record](../../sim/tx/records/20261215-9c4267a-mux-edges/record.md)

The switching result is conditional on the 5 GHz clock delivered to the
loaded mux inputs (`ckp` and `ckn`, into the AC-coupled, self-biased clock
squarers). [DR-015](DR-015-mux-clock-swing.md) and the
[clock requirement](../clock-requirement.md) give 0.4 Vpp per input
(0.8 Vpp differential for equal antiphase swings), centred near 0.6 V, as
a lower bound. Closure of R20 requires demonstrating sufficient delivered
swing and switching at the actual mux load across the specified PVT
corners. The two `ss_wcs`/1.08 V misses at −40 °C and 27 °C remain switching
failures at that lower bound in both versions. For the existing cell the
needed swing at these corners is above 0.4 Vpp per input and remains to be
established. Whether squarer or tail changes are needed remains open under
#336. Ratification of this bypass under #249 is limited to the sampled
mux collector-ceiling correction and its paired regression comparison.
The two switching failures and full R20 closure remain open requirements.
The pinned sibling clock specifications in DR-015 give targets at other
interfaces and loads. A sufficient delivered swing and a competitive
named-part comparison at the loaded mux interface remain unestablished.
R3 continues to require every HBT collector-to-ground voltage to be at or
below 1.320 V, including at the two failing switching corners.

The bypass increases the cell footprint from 137.6 × 91.1 µm to
137.6 × 158.5 µm ([layout record](../../layout/analog/tx/records/2026-12-15-t175257-86c0256/record.md)).
The lowest corrected drive in the low-drive record is 0.170 Vpp per input at
`sf_typ`. Coverage down to 0.100 Vpp and the remaining PVT points belong to
#338. The decks include the capacitor model's plate resistance. The bypass
loop's 0.2 µm metal3 routing resistance and inductance remain unextracted.

## Note 2026-12-25: catalog-tier scope of the mux bypass (PR #426)

This decision record's claim for the mux load-return bypass is **catalog tier**
only. It is not a claim of competitive or full-PVT operation of the TX mux.
This note applies the operator's rulings of 2026-12-19 and 2026-12-25 on
PR #426. It changes no limit: R3 stays at 1.320 V and the clock-swing bound of
DR-015 stays at 0.4 Vpp per input.

Within that tier, the claim is the sampled collector-ceiling correction and its
paired regression comparison, as recorded in the 2026-12-15 note.

Both switching failures are **open**:

| Failing corner (0.4 Vpp per input) | Baseline | With bypass | State |
|---|---|---|---|
| `ss_wcs`, 1.08 V, −40 °C | misses ±30 mV | misses ±30 mV | open under #336 and #338 |
| `ss_wcs`, 1.08 V, 27 °C | misses ±30 mV | misses ±30 mV | open under #336 and #338 |

#336 owns the switching failure and any squarer or tail change. #338 owns the
remaining drive and PVT range of the corrected mux, which includes these two
corners. Neither failure is waived, and R20 closure remains open.

## Note 2026-12-29: wiring and scope after #336

The December 15 comparison used 8 µm second-inverter NMOS devices and
an ideal interconnect. Main adopted 6 µm devices in `5689840b`. The
[45-corner comparison](../../sim/tx/records/20261227-162959-0ad7e272-mux-w6-pvt/record.md)
covers that 6 µm cell **without** the bypass. Its switching result cannot be
assigned to the combined cell. The two earlier failures remain recorded and
unwaived. The catalog claim above is confined to the December 15 decks.
It is **not an R3 corner pass**. Only two of fifteen process pairings at
one supply and temperature were sampled, out of 135 PVT identities.
The +4.50 mV margin applies only to those samples. The corrected maxima
decrease with drive across both sampled intervals. Their low endpoints are
not interior maxima. The lower-drive peak search and the rest of the PVT
coverage remain open under #338.

The 40 µA estimate across 8 Ω gives 0.32 mV. Even across 108 Ω it gives
4.32 mV, and the capacitor shunts only the common load return. The estimates
do not explain a 6 mV shift. A collector voltage also depends on the current
through its own load resistor. Compare the instantaneous collector voltage
with `vlm` and the individual load currents at the same time, rather than
subtracting independent maxima. No extrapolation follows from the estimate.

The merged route measures 45.21 µm from the top plate to XRLp, 5.40 µm from
the bottom plate to the local tie and 162.03 µm back to the ground pin.
At 0.2 µm width the three legs total 1063.2 squares. The pinned PDK's
`libs.ref/sg13g2_stdcell/lef/sg13g2_tech.lef` gives Metal3 0.103 Ω/square,
or 109.51 Ω for those lengths. The return overlaps other ground paths.
The `--loop` sensitivity case uses 155 Ω, rounding the trace estimate plus
two Via3 cuts at 20 Ω each and one TopVia1 cut at 4 Ω. It omits other
transitions, shared paths and contact resistance. The 0.4 nH test value
is an order-of-magnitude estimate from a straight 213 µm wire of radius
0.1 µm, using μ₀ℓ/(2π) × (ln(2ℓ/r) − 1) ≈ 0.31 nH. Neither value is
a field extraction or a bound. The PDK plate model remains in series.
The layout has additional Via4 cuts, so the drawn loop still needs an
extracted model or a redesigned connection and verification.

Run the six sensitivity requests on a provisioned fleet worker, from the
repository root after setup. The individual requests keep both collectors,
the original R3 ceiling, the two half-windows and all three solver settings.

```sh
source scripts/env.sh
out=$(mktemp -d)
for point in ss_wcs:290 sf_typ:170; do
  for setting in base medium fine; do
    python3 -I sim/tx/mux_r3_swing.py "$out" "${point%:*}" -40 "${point#*:}" "$setting" --loop
  done
done
klt sim --batch-set "$out"/*.request.json --max-in-flight 4 --capacity-retries 4 \
  --wait-for-capacity 600 --format json --report-out "$out/batch-set.json"
```

The 6 µm cell needs a fresh paired switching check and a lower-drive search
before any claim for the combined layout. R3 and DR-015 retain their limits.


For the diagnostic pair, set `old=sim/tx/records/20261215-172703-9138a97-mux-r3-fix`
and use `--diagnostic` with `ss_wcs -40 290 base`. For the 8 µm baseline pass
`--netlists "$old/baseline-netlists"`. For the 8 µm bypass use the netlists
from commit `048751f9`. For the merged 6 µm cell use the working tree and
`--loop`. Run `ngspice -b -o trace.log trace.cir` in each separate output
directory. The zero-volt probes record RSm, both loads, both tails and the
bypass current where present, together with the three node voltages and
squarer outputs. The local probe is diagnostic only. The six local
`klt sim` attempts with the wiring model reached the 600 s per-unit timeout
without collector readings. Those timeouts supply no R3 grade.
