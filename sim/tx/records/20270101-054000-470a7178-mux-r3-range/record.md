# TX mux collector voltage across clock drive after the squarer changes

**Both collectors stayed below 1.320 V in all 13,901 transients.** At the
former 300 mVpp failure the fine run gives **1.29597 V on each collector**,
24.03 mV below the ceiling. The smallest margin was **16.58 mV** at
400 mVpp per input, `ss.bcs.bcs`, 1.320 V, −40 °C. On that fine run,
outp reached 1.30341 V and outn 1.30342 V.

Schematic simulation for [#338](https://github.com/2AMLogic/sg13g2-serdes/issues/338).
The [proposed R3 row](../../../../spec/target-spec.md) limits **each collector
to 1.320 V relative to ground**. The [operator ruling](https://github.com/2AMLogic/sg13g2-serdes/issues/249)
kept that ceiling. The 1.4 V collector–emitter screen (open-base BVCEO) and
1.0 V reverse base–emitter screen apply separately to each of the four mux HBTs.
Across the whole study the largest Vce was 0.979871 V (0.420129 V margin)
and the largest emitter voltage minus base voltage was −0.104393 V.

## Range

At each of 13 drives from 100 through 400 mVpp in 25 mV steps, we crossed
five MOS sections (tt, ss, ff, sf, fs), three HBT sections and three resistor
sections (typ, bcs, wcs), three supplies (1.08, 1.20, 1.32 V) and three
temperatures (−40, 27, 125 °C). CAP follows RES. There are no diodes in
the mux bench. In the CSVs `ss.wcs.bcs` means `mos_ss`, `hbt_wcs`,
`res_bcs` and `cap_bcs`. Each 405-point grid includes the full proposed
135-point subset with HBT, CAP and RES tied, covering all 15 MOS/HBT pairs.
The [original sweep](../20261201-004324-4bdf179-ckswing/record.md) had five
pairs and 45 points per drive.

At 1.320 V we filled in every intervening 5 mV step at all 135 process
and temperature combinations. That gives 61 × 135 = 8,235 high-rail
transients and 13 × 135 = 1,755 on each lower rail. The [drive table](drives.csv)
lists the corner with the higher collector peak and the output swing at that
corner. The switching count and worst switching margin use the whole grid.

| Vdd (V) | Step (mVpp) | Runs | Smallest base margin (mV) | Largest adjacent change (mV) | Largest half-window change (mV) |
|---:|---:|---:|---:|---:|---:|
| 1.08 | 25 | 1,755 | 249.76 | 31.117 | 1.07 |
| 1.20 | 25 | 1,755 | 132.29 | 41.330 | 1.42 |
| 1.32 | 5 | 8,235 | 17.09 | 11.870 | 0.04 |

For each collector at fixed PVT, we compared adjacent drives and the
6–8 ns and 8–10 ns maxima. The lower rails have over three times as much
headroom as their largest observed step. At 1.320 V, where headroom is
tightest, the largest step came between 100 and 105 mVpp at
`ff.typ.wcs`, 125 °C, with both readings at or below 1.21432 V. At the
worst corner the fine peaks at 390, 395 and 400 mVpp were 1.30313,
1.30328 and 1.30342 V. These comparisons support the sampled range.
A narrower peak between grid points remains possible.

At 1.08 V, 100 of 1,755 points missed the switching screen, including
three at 300 mVpp (`mos_ss`, `res_bcs`, −40 °C with all three HBT sections).
At 400 mVpp, 405/405 passed with a worst switching margin of 21.08 mV,
consistent with [#520](../20261231-074500-30b4148a-mux-inv1/record.md).
The proposed 400 mVpp per loaded input stays unchanged.

## Rechecking the two former peaks

Each row below is a separate fine run at 1.320 V and −40 °C. In both
brackets the collectors now rise with drive. The old `sf_typ` and
`ss_wcs` points both included CAP and RES tied to the HBT section.

| MOS.HBT.RES | mVpp/input | Fine outp | Fine outn | Fine margin (mV) |
|---|---:|---:|---:|---:|
| sf.typ.typ | 170 | 1.29443 | 1.29443 | 25.57 |
| sf.typ.typ | 175 | 1.29474 | 1.29475 | 25.25 |
| sf.typ.typ | 180 | 1.29505 | 1.29505 | 24.95 |
| ss.wcs.wcs | 290 | 1.29555 | 1.29555 | 24.45 |
| ss.wcs.wcs | 295 | 1.29575 | 1.29576 | 24.24 |
| ss.wcs.wcs | 300 | 1.29597 | 1.29597 | 24.03 |
| ss.wcs.wcs | 305 | 1.29619 | 1.29619 | 23.81 |

The [solver comparison](regression.csv) includes 38 points at three settings.
It covers the seven rows above, the seven formerly marginal points, the
largest collector peak at each of the 13 full-grid drives, the interior
maximum at `sf.bcs.bcs` and the 390 and 395 mVpp neighbours of the 400 mVpp
peak. Each row gives both 2 ns half-windows. Spread is max minus min per
collector across the settings.

At −40 °C, `sf.bcs.bcs` has a shallow local peak. The higher collector
reaches 1.30131 V at 305–310 mVpp on base settings and 1.30161 V at
315–325 mVpp on fine settings. The fine values at 300 and 350 mVpp are
1.30156 and 1.30152 V. The peak location depends on the solver.
The largest spread across all 38 points is 0.78 mV on outp at 350 mVpp
in this corner. The largest medium-to-fine change is 0.38 mV at
`ss.wcs.wcs`, 27 °C, 200 mVpp. At the worst 400 mVpp point the spread
is 0.51 mV and the last step changes either collector by 0.02 mV.
These are observed differences. They cannot bound the solver error at
untested points.

## Resistor sensitivity

At the seven formerly marginal points, the two original peak centres
(175 and 300 mVpp) and the high-rail `ss.bcs.bcs` peak at 400 mVpp, we ran
two separate 100-draw populations with base solver settings. The only model
section changed was RES. The process column identifies the reference corner.
The local run uses its `res_*_mismatch` section. The global run uses
`res_typ_stat` with typical sheet centres, even when the reference corner
uses best- or worst-case resistors. The change applies to resistors in all
three cells. We used klt sequential seeds 20270101–20270200 at each point
and the first eight seeds with deterministic sections as a control.

In the pinned PDK, `cornerRES.lib` selects `resistors_mod_mismatch.lib`
for the local runs. Its `rsil` and `rppd` subcircuits default to `mm_ok=1`
and draw sheet resistance, width and length terms. The global section
uses `resistors_stat.lib` and `resistors_mod.lib`. klt leaves mismatch
activity unverified in the report's `family_mismatch` field.

[Resistor results](resistors.csv) give each collector's minimum, mean,
sample standard deviation and maximum. The 1,000 local and 1,000 global
draws peaked at 1.30295 V and 1.30259 V respectively. Across seeds, each
collector at a given point had one distinct value in the controls, 12–20
in the local runs and 76–96 in the global runs. Small changes can include
solver effects. These samples leave yield, joint process and mismatch
variation, MOS and HBT mismatch and per-device independence unverified.

The swing and collector peak can move in opposite directions. For
`mos_ss`, `hbt_wcs`, 300 mVpp, 1.320 V, −40 °C, stepping **both** RES
and CAP through wcs, typ and bcs gives 590.254, 549.293 and 502.863 mVpp
differential output on base settings. The corresponding higher peaks are
1.29586, 1.29709 and 1.29851 V. This comparison includes the CAP change.

## Bench and scope

The [December 4 study](../20261204-092628-09ffe70-mux-r3-swing/record.md)
found the overshoot on the cell with 8 µm second-stage NMOS devices.
The [December 27 change](../20261227-162959-0ad7e272-mux-w6-pvt/record.md)
narrowed those to 6 µm. The [December 31 change](../20261231-074500-30b4148a-mux-inv1/record.md)
widened the first inverter to 12 µm PMOS and 6 µm NMOS. These runs use
both changes from `470a7178` and the same series-return loads. The production
[`mux_deck`](../../make_tb.py) inlines the following cells.

| Netlist under `design/tx/netlists/` | SHA-256 |
|---|---|
| `mux2to1_cml.spice` | `b3642d0421fc2cd406e0d3da4fb4b4382678f87d8e8e5e651afb8fa7eee55da6` |
| `predriver.spice` | `7560c58c40f02776081d1eb27b67d3373c5750c9abd18d81932261b45b32f331` |
| `bias.spice` | `65855605637769fa33445dfe22c55dedce04b7577ac83a211286d0336e3a47e0` |

Each point starts a fresh 10 ns transient with ideal complementary 5 GHz
clocks centred on 0.6 V, 20 ps linear ramps and 80 ps flats. Drives are
peak-to-peak **per input**. A stays high and B low. The mux drives the
production predriver with 20 fF per predriver output. We take maxima on
`mp` (outp) and `mn` (outn) from 6 to 10 ns, and repeat in the two 2 ns
halves. Margin in mV is `1000 × (1.320 − max(outp, outn))` with peaks in V.
Output swing is max minus min of `v(mp)-v(mn)` in that window. The separate
switching screen needs both +33 and −33 mV in **each** of its 20 cycles.
At low drive timing crossings can be absent. The sweep uses cycle extrema
and keeps the switching failures in the reports.

As a cross-check, we also ran the four standard 45-point requests outside
this archive. All 12 shared readings per corner (10 stress measurements
and the two output extrema) matched the corresponding base runs exactly.
At 1.08 V, `ss_wcs` had no ±30 mV rise/fall pair at 100 mVpp (−40 and
27 °C) or 200 mVpp (−40 °C). Those timing cards produced three corner
errors in the standard requests. Both 300 and 400 mVpp passed 45/45.

| Setting | Transient | reltol | abstol (A) | vntol (V) |
|---|---|---:|---:|---:|
| Base | `.tran 2p 10n` | 1e−3 | 1e−12 | 1e−6 |
| Medium | `.tran 2p 10n 0 0.5p` | 1e−4 | 1e−13 | 1e−7 |
| Fine | `.tran 2p 10n 0 0.1p` | 1e−5 | 1e−14 | 1e−8 |

These are the [earlier solver settings](../../mux_r3_swing.py), with
ngspice defaults on the base run. Report resolution near the ceiling is
0.01 mV. At `fs.wcs.bcs`, 1.320 V, 125 °C all 61 base runs recovered
the DC operating point with true gmin stepping after dynamic stepping
failed. Four global resistor draws had singular matrix warnings and
recovered with dynamic stepping. All solves completed with the requested
measurements. The schematic and fixed data pattern leave out start-up
stress outside the graded window, extracted parasitics, clock source
impedance, other waveforms or loads, or R4 at the pads.

## Replay

Local ngspice 47, klt 0.10.0 and [IHP-Open-PDK v0.3.0](../../../pdk.json).
The setup script verified the PDK archive and built all four OSDI models.
[reports.zip](reports.zip) holds the exact decks, requests and 167 raw klt
reports. Each report records hashes of its deck, model libraries and OSDI
files. Regrade without a PDK from the repository root.

```sh
d=sim/tx/records/20270101-054000-470a7178-mux-r3-range
out=$(mktemp -d)
python3 -I "$d/grade.py" "$out"
```

`peaks.csv` in the output directory gives both collector maxima, half windows,
device stress, switching and seed for each transient. The other three CSVs
reproduce the tables linked above. The grader checks the archived inputs
against a single SHA-256 over each request followed by its deck, in sorted
stem order. Each report has to match its deck, limits, PVT identities,
solver options and sample seeds. Missing or invalid observations stop
the replay. A numeric stress violation gives exit 3.

To rerun, first use `scripts/setup-env.sh`. The generator reads the production
netlists at this record's commit. Alternatively, unpack the archived requests
and decks into the scratch directory. From the same shell run the following.

```sh
source scripts/env.sh
export OMP_THREAD_LIMIT=1
python3 -I "$d/make_requests.py" "$out"
for req in "$out"/*.request.json; do
    klt sim "$req" --backend local-parallel --max-workers 10 \
        --report-out "${req%.request.json}.report.json" || [ "$?" = 3 ] || exit 1
done
python3 -I "$d/grade.py" "$out/regraded" --replay "$out"
```

An individual klt exit 3 means a declared limit missed. The grader checks
stress independently of the switching count.
