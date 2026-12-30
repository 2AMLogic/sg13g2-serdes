# Cold-corner mux switching at 5 GHz

**Simulated schematic sizing evidence for #336.** At `ss_wcs`, 1.08 V, −40 °C, the production mux first passes the output criterion at **0.641 Vpp per clock input** on a 1 mV input grid (1.282 Vpp differential). The adjacent 0.640 Vpp point fails. In the bench, narrowing each second-inverter NMOS from 8 to 6 µm lets the mux pass at the **0.400 Vpp target**. The cold-corner failure remains open in DR-015 pending full-PVT verification and ratification.

## Switching criterion and stimulus

Before running the sweep we set the threshold at +33 mV and −33 mV on `v(mp)-v(mn)`. Every one of the 20 consecutive 200 ps periods in the final 4 ns of a 10 ns settling/observation interval must reach both levels. This adds 3 mV to each existing ±30 mV timing threshold. The margin below is the smaller of the weakest positive peak and the magnitude of the weakest negative peak, minus 33 mV. This criterion tests alternating output amplitude.

The bench holds A high and B low, drives complementary 5 GHz clocks about 0.6 V with 20 ps transitions, and uses the production predriver load with 20 fF on each predriver output. A single transient increases input swing from 0.400 through 0.800 Vpp per side in 0.010 V steps, holding each for 10 ns. The first passing plateau is 0.650 Vpp. Independent fixed-amplitude runs restart from the original bench initial conditions at each 1 mV step from 0.640 through 0.650 Vpp. The exact continuous threshold within the 1 mV bracket is unresolved.

| Cell and drive per input | Weakest high (mV) | Weakest low (mV) | Margin (mV) | Cycles passing |
|---|---:|---:|---:|---:|
| Production, fixed 0.400 Vpp | 1.9312 | −1.6901 | −31.3099 | 0/20 |
| Production, fixed 0.640 Vpp | 32.7865 | −32.7206 | −0.2794 | 0/20 |
| Production, fixed 0.641 Vpp | 33.1487 | −33.0905 | +0.0905 | 20/20 |
| Production, fixed 0.650 Vpp | 36.5294 | −36.5376 | +3.5294 | 20/20 |
| 6 µm NMOS, fixed 0.400 Vpp | 37.8468 | −37.1707 | +4.1707 | 20/20 |

Repeating the fixed 0.640 and 0.641 Vpp points with 0.5 ps maximum timestep, reltol 0.0001, abstol 1e−13 A and vntol 1e−7 V gives margins of −0.2720 and +0.0973 mV respectively. The 6 µm trial has +4.1797 mV margin under those settings. The summary gives the weakest high, weakest low and number of passing cycles for every stimulus and sizing trial. [Swing summary](swing.csv)

## What limits switching

The second clock-squarer stage underdrives the NMOS tail switches. On the production cell both gates peak near 0.52 V and the tail currents average only 7 µA per side. The conducting HBT on either input pair retains at least 0.709 V collector-emitter headroom. The default bench's 4.106 mVpp output matches the [archived fleet run](../20261123-211956-ee22e3c-vce/tx_mos_mux2to1_cml.report.json).

At fixed 0.400 Vpp drive, all four trials use the same HBT pairs, collector loads, tail devices and degeneration resistors. Only the widths of `XMN2a` and `XMN2b` vary. Zero-volt sources in series with the two degeneration resistors measure the tail source currents. The table gives settled-window quantities, with the output extrema taken over the whole 4 ns window.

| NMOS width per device (µm) | Tail A gate min–max (V) | Average tail A/B (µA) | Min conducting HBT Vce, A/B (V) | Differential output (mVpp) | Average bench supply current (mA) |
|---:|---|---|---|---:|---:|
| 8 (production) | 0.264–0.525 | 7.21 / 6.76 | 0.711 / 0.709 | 4.106 | 3.279 |
| 6 | 0.545–0.737 | 238.92 / 234.96 | 0.816 / 0.816 | 76.571 | 3.643 |
| 4 | 0.870–1.015 | 1154.88 / 1152.47 | 0.783 / 0.783 | 66.495 | 4.539 |
| 2 | 1.018–1.100 | 1415.13 / 1412.29 | 0.768 / 0.769 | 25.027 | 4.668 |

The 6 µm trial shifts the gate levels upward enough to steer current into the load. At 2 µm both tails remain strongly on through the cycle. The 4 µm case also misses the per-polarity criterion despite exceeding 66 mVpp across the whole window.

## Design trade-off and physical impact

Keeping the 8 µm devices requires at least 0.641 Vpp per input on the refined grid, 60.25% above the 0.400 Vpp target. Narrowing the two second-inverter NMOS devices to 6 µm keeps that target at this corner. It adds 0.364 mA (0.393 mW at 1.08 V) to the simulated supply draw of the loaded bench. The input drive is ideal in both simulations.

Both candidate devices retain two fingers and L = 0.13 µm. Each finger would narrow from 4 to 3 µm. Adoption requires updating the xschem cell and its standalone and top-level exported netlists, regenerating the mux devices in the TX layout, and checking extracted widths, connectivity, DRC and LVS. The current mux layout is shelf-packed. The candidate exists only in these test decks. [TX layout generator](../../../../layout/analog/tx/gen_tx_core.py)

## Provenance and reproduction

The inputs are from generator commit `4dd9cdc`. The production mux netlist SHA-256 is `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f`. The single-corner runs used klt 0.9.0, ngspice 47 and IHP-Open-PDK v0.3.0 with the verified tarball SHA-256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`. Raw reports include deck, model library and OSDI hashes. [Tool pin](../../../../layout/toolchain.json) · [PDK pin](../../../pdk.json)

The [input and report archive](inputs-and-reports.zip) includes the SPICE decks, exact requests, unmodified klt reports and the batch submit diagnostics. The `first-attempt` control timed out at 75 s. The sweep and concurrent width trial were interrupted and restarted with a one-thread OpenMP limit. The host's full temporary filesystem required redirecting the simulator's anonymous temporary files to the worktree. Simulation exit codes, including the expected absent ±30 mV crossings at 8 and 2 µm, are in [the run log](exit-codes.txt).

These commands reproduce the summary and replay one saved request from the repository root with the pinned tools.

```sh
source scripts/env.sh
rec=sim/tx/records/20261203-192946-4dd9cdc-cold-ckswing
python3 -I sim/tx/summarize_mux_cold.py "$rec/inputs-and-reports.zip" | diff - "$rec/swing.csv"
scratch=$(mktemp -d)
unzip -q "$rec/inputs-and-reports.zip" -d "$scratch"
OMP_THREAD_LIMIT=1 klt sim --backend local --report-out "$scratch/replay.json" "$scratch/cold/control_641.request.json"
```

## Outstanding 45-corner regression

The saved control and 6 µm requests each validated as 45 batch units (five process pairings × three supplies × three temperatures). Both uploads failed before execution because this host lacks the `batch-runner-submit` profile. A batch-enabled worker can run the archived requests from the same scratch directory.

```sh
for tag in control w6; do
  klt sim --backend batch --wait-for-capacity 600 \
    --report-out "$scratch/$tag.pvt.report.json" "$scratch/batch/$tag.request.json"
done
```

Compare all 45 identities for switching, collector voltage, reverse Vbe and Vce, retain errors and compare the loaded-bench current and output swings against control. The full-PVT result and a separate ratified decision on DR-015 are pending.

## Erratum (2026-12-15, issue #249)

"The production mux netlist SHA-256" under "Provenance and reproduction"
above, `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f`, is
the **pre-correction** mux. Commit `effce40` (2026-12-15, *fix(tx): bypass the
mux load return so both collectors stay under R3*) added one device,
`XCvlm vlm vss cap_cmim w=58u l=58u m=1` (about 5 pF from the load return
`vlm` to ground); the netlist at `main` is now
`f4e8d18ab58f40533b3de73c7a4da311af7ee800e473b7de63b06e435b15e5de`. The
bypass changes neither the clock squarer nor the tail devices this record
examines, and draws no DC current.

This record's figures were taken against the pre-correction cell. Per figure:

- **The default bench's `ss_wcs`, 1.08 V, −40 °C corner** (the 4.106 mVpp this
  record cites from the archived fleet run): **unchanged at the committed
  cell.** `records/20261215-172210-ec3ecec-mos/` re-ran that bench and reports
  the same extrema, 0.002146 / −0.00196 V, with the same two missing ±30 mV
  crossings.
- **The fixed 0.400 Vpp control, the 0.641 Vpp threshold, the 6 µm trial and
  the tail currents** (this record's own bench, 1.9312 / −1.6901 mV for the
  control): **not re-run.** They describe the pre-correction cell and are not
  superseded; whether the bypass moves the threshold by a measurable amount is
  untested.
Nothing was re-simulated for this record and no number in it changes. The
original text above is unchanged.

## Erratum (2026-12-27, issue #336, PR #491, commit 5689840b)

The `design/tx/netlists/mux2to1_cml.spice` sha256 `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` cited in this record are the **8 µm** revisions: both second-inverter NMOS devices of `mux2to1_cml` were `w=8u`. Commit `5689840b` (2026-12-27, *fix(tx): adopt the 6 µm second-inverter NMOS in the mux cell*; issue #336, the operator ruling of 2026-12-03 on DR-015) narrows `XMN2a` and `XMN2b` to 6 µm. The change is substantive, not a comment edit; no other device changes. The only other changed lines are header comments (a new `** klt-netlist-inputs:` line and the `** sch_path:` / `** sym_path:` paths).

    -XMN2a sqa mida vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2a sqa mida vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1
    -XMN2b sqb midb vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2b sqb midb vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1

Cited -> committed (`5689840b`):

- `design/tx/netlists/mux2to1_cml.spice`: `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` -> `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e`

This record's `control` is the 8 µm production cell at generator commit `4dd9cdc` (its 0.640 and 0.641 Vpp brackets, the 7 µA tail currents and the gain table); its `w6` deck is the cell now adopted. The 45-corner regression the last section lists as outstanding is `records/20261227-162959-0ad7e272-mux-w6-pvt/`, paired corner by corner. The archived decks reproduce from `inputs-and-reports.zip` in this directory, not from the current netlist; `sim/tx/mux_cold.py` at `5689840b` emits `control` as the 6 µm cell.

Nothing in this record was re-simulated and no number in it changes. The original text is left as recorded.
