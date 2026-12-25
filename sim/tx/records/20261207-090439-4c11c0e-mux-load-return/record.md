# TX mux collector voltage with direct and series load returns

At 0.300 Vpp per input, 1.320 V and −40 °C, changing both load returns lowered the larger mux collector peak by **3.69 mV** on ngspice 47. With the series returns, the peak exceeded the 1.320 V R3 ceiling by 0.32 mV at `res_wcs` and 0.06 mV at `res_typ`. At `res_bcs` it cleared the ceiling by 0.31 mV.

## Controlled comparisons

All four transients used `mos_ss`, `hbt_wcs`, `cap_wcs` and the December sweep's default solver settings. The bench applied complementary 5 GHz trapezoids centred at 0.6 V with 20 ps full rise and fall times. The predriver loaded the mux, with 20 fF on each predriver output. The table gives simulated extrema over 6–10 ns. R3 headroom is 1.320 V minus the larger collector-to-ground peak.

| Load return | Resistor section | outp peak (V) | outn peak (V) | R3 headroom (mV) | Differential mux swing (mVpp) |
|---|---|---:|---:|---:|---:|
| Direct | res_wcs | 1.32398 | 1.32401 | −4.01 | 308.734 |
| Series | res_wcs | 1.32032 | 1.32032 | −0.32 | 308.907 |
| Series | res_typ | 1.32005 | 1.32006 | −0.06 | 284.254 |
| Series | res_bcs | 1.31969 | 1.31969 | +0.31 | 256.620 |

The first two rows isolate the combined effect of the predriver and mux load returns at this point. They reproduce the collector peaks and differential extrema of the November ngspice 46 and December ngspice 47 fleet reports respectively, to the reported precision. The other 134 drive/corner comparisons lack a same-engine control. [November report](../20261110-232100-f7361f7-ckswing/tx_mosck_mux2to1_cml_sw300.report.json) · [December report](../20261201-004324-4bdf179-ckswing/tx_mosck_mux2to1_cml_sw300.report.json)

The last three rows vary the resistor section across the whole circuit. The PDK's nominal `rsil` sheet resistances are 7.98, 7.00 and 6.02 Ω/square for `res_wcs`, `res_typ` and `res_bcs`. The originally paired `res_wcs` gives the highest collector peak of the three here. These deterministic results leave resistor mismatch, process correlation and the worst peak over the operating range open. The earlier fine-timestep study confirmed the `res_wcs` violation. [Lower-drive study](../20261204-092628-09ffe70-mux-r3-swing/record.md) · [R3 follow-up](https://github.com/2AMLogic/sg13g2-serdes/issues/338)

## Inputs and reproduction

The archive contains both decks, all four single-point requests and all four klt reports, including the three R3 failures. `direct.sp` is the November as-run deck from `45b710b` (SHA-256 `e0e7c4a82ab276652d4548ca149d12229c88c78f4241798af54954d5a69ca8ca`). `series.sp` is the December deck at `4c11c0e` (`bcbd14d89497afb661b0eb9bda4b4a322dc907eeac9bae489cda8dc007d817bc`). Each request retains the analysis, measurement cards and solver options of `tx_mosck_mux2to1_cml_sw300.request.json`. [Inputs and reports](inputs-and-reports.zip)

The runs used klt 0.9.0, ngspice 47 and the checksum-verified IHP-Open-PDK v0.3.0. The reports include the model-library and compiled OSDI hashes. On this worker, anonymous simulator temporary files used workspace storage because the system temporary filesystem was full. To replay from the repository root with the pinned tools and available temporary space, run the following. klt returns 3 for a completed run with a failing limit and 0 for the passing run.

```sh
source scripts/env.sh
scratch=$(mktemp -d)
unzip -q sim/tx/records/20261207-090439-4c11c0e-mux-load-return/inputs-and-reports.zip -d "$scratch"
for tag in direct-wcs series-wcs series-typ series-bcs; do
  OMP_THREAD_LIMIT=1 klt sim --backend local --report-out "$scratch/$tag.replay.json" "$scratch/$tag.request.json"
done
```
