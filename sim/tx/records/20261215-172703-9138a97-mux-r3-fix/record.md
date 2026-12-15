# mux2to1_cml R3 correction record 20261215-172703-9138a97-mux-r3-fix

**Sizing evidence, not a spec result and not a measurement.** **Simulated, not measured.** This record verifies the production correction of the mux collector overshoot (issue #249, the `Cvlm` bypass on the load return) against the pre-correction cell at the seven interior samples of `records/20261204-092628-09ffe70-mux-r3-swing/` (issue #339), each at the three recorded solver settings, both cells run on the batch fleet in one set. No `spec/` row is graded and nothing in `spec/` or `design/` changes here.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- klt: `5dbbad05ff42265c92a6f3d2f20d1bbcd2957d49`
- submitting client: klt 0.10.0 (`klt_signoff_install` in layout/toolchain.json, run through a throwaway `uvx` environment as `run_sizing.sh` KLT_SIM_CLIENT). The fleet runner moved to 0.10.0 and refuses the `klt_install` 0.9.0 client with `batch_runner_version_mismatch`; the pin bump is a separate change.
- corrected deck: `design/tx/netlists/mux2to1_cml.spice` sha256 `f4e8d18ab58f40533b3de73c7a4da311af7ee800e473b7de63b06e435b15e5de` inlined by `mux_r3_swing.py` from the working tree into `corrected/<case>.sp`
- baseline deck: `baseline-netlists/mux2to1_cml.spice` sha256 `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` (the cell at the pre-correction commit; `bias` and `predriver` beside it are unchanged), inlined into `baseline/<case>.sp`
- the sample list and settings come from `sim/tx/mux_r3_swing.py` (`SAMPLES`, `SETTINGS`); every request is `mux_r3_swing.py`'s own: the baseline decks and requests are byte-identical to the `20261204-092628-09ffe70-mux-r3-swing` archive at these samples (checked before the run)
- bench: ideal complementary 5 GHz clock about 0.6 V with 20 ps edges, A held 1 / B held 0 (vdd-referenced CML, 300 mV), the production predriver load with 20 fF per predriver output, 1.320 V, -40 C; the R3 observable is the largest voltage to ground at each mux collector over 6-10 ns (`vc_max_mux_outp`, `vc_max_mux_outn`), also over 6-8 ns (`_p2`) and 8-10 ns (`_p3`)

## Run
- one `--batch-set` of 42 one-unit requests, status **fail**, 42 submitted, 0 refused, max in flight 4
- batch client / fleet runner klt: `0.10.0` / `0.10.0`; 42 fleet jobs (`batch-set.json` carries every id)
- engine: `ngspice-47 : Circuit level simulation program`, binary sha256 `b53a1e335ff21d2f323fcc433dc74e6d3f28f8e1004ed3525c8511c3cf784c9e` (every member)

## Both collectors at the recorded samples (mV, 6-10 ns)

Each cell is outp / outn; margin is 1.32 V minus the higher collector of the pair (signed). The baseline column is the pre-correction cell re-run in the same set.

| sample | setting | baseline outp / outn | corrected outp / outn | corrected margin (mV) | baseline status | corrected status |
|---|---|---|---|---:|---|---|
| ss_wcs -40 C 290 mVpp | base | 1320.31 / 1320.32 | 1315.48 / 1315.50 | +4.50 | fail | pass |
| ss_wcs -40 C 290 mVpp | medium | 1320.31 / 1320.31 | 1315.47 / 1315.49 | +4.51 | fail | pass |
| ss_wcs -40 C 290 mVpp | fine | 1320.27 / 1320.28 | 1315.45 / 1315.46 | +4.54 | fail | pass |
| ss_wcs -40 C 295 mVpp | base | 1320.32 / 1320.32 | 1315.31 / 1315.32 | +4.68 | fail | pass |
| ss_wcs -40 C 295 mVpp | medium | 1320.31 / 1320.32 | 1315.30 / 1315.32 | +4.68 | fail | pass |
| ss_wcs -40 C 295 mVpp | fine | 1320.28 / 1320.28 | 1315.27 / 1315.29 | +4.71 | fail | pass |
| ss_wcs -40 C 300 mVpp | base | 1320.32 / 1320.32 | 1315.12 / 1315.14 | +4.86 | fail | pass |
| ss_wcs -40 C 300 mVpp | medium | 1320.31 / 1320.32 | 1315.12 / 1315.14 | +4.86 | fail | pass |
| ss_wcs -40 C 300 mVpp | fine | 1320.28 / 1320.28 | 1315.09 / 1315.11 | +4.89 | fail | pass |
| ss_wcs -40 C 305 mVpp | base | 1320.31 / 1320.32 | 1314.94 / 1314.96 | +5.04 | fail | pass |
| ss_wcs -40 C 305 mVpp | medium | 1320.31 / 1320.31 | 1314.93 / 1314.95 | +5.05 | fail | pass |
| ss_wcs -40 C 305 mVpp | fine | 1320.27 / 1320.28 | 1314.90 / 1314.92 | +5.08 | fail | pass |
| sf_typ -40 C 170 mVpp | base | 1319.98 / 1319.99 | 1315.31 / 1315.32 | +4.68 | pass | pass |
| sf_typ -40 C 170 mVpp | medium | 1320.01 / 1320.02 | 1315.31 / 1315.32 | +4.68 | fail | pass |
| sf_typ -40 C 170 mVpp | fine | 1320.00 / 1320.01 | 1315.31 / 1315.31 | +4.69 | fail | pass |
| sf_typ -40 C 175 mVpp | base | 1319.99 / 1319.99 | 1315.09 / 1315.10 | +4.90 | pass | pass |
| sf_typ -40 C 175 mVpp | medium | 1320.02 / 1320.02 | 1315.10 / 1315.10 | +4.90 | fail | pass |
| sf_typ -40 C 175 mVpp | fine | 1320.01 / 1320.01 | 1315.09 / 1315.09 | +4.91 | fail | pass |
| sf_typ -40 C 180 mVpp | base | 1319.98 / 1319.99 | 1314.86 / 1314.87 | +5.13 | pass | pass |
| sf_typ -40 C 180 mVpp | medium | 1320.02 / 1320.02 | 1314.87 / 1314.87 | +5.13 | fail | pass |
| sf_typ -40 C 180 mVpp | fine | 1320.00 / 1320.01 | 1314.86 / 1314.86 | +5.14 | fail | pass |

## Per sample: spread over the settings and half-window readings (mV)

Spread is the largest minus smallest reading per collector across base, medium and fine. The half-windows are the corrected cell's 6-8 ns and 8-10 ns maxima (outp / outn); the baseline's follow in brackets. Headroom is 1.32 V minus the highest corrected reading on either collector at any setting.

| sample | baseline spread p / n | corrected spread p / n | corrected 6-8 ns | corrected 8-10 ns | worst corrected | headroom (mV) |
|---|---|---|---|---|---:|---:|
| ss_wcs -40 C 290 mVpp | 0.04 / 0.04 | 0.03 / 0.04 | 1315.45/1315.46 [1320.27/1320.28] | 1315.45/1315.46 [1320.27/1320.28] | 1315.50 (`outn`, base) | +4.50 |
| ss_wcs -40 C 295 mVpp | 0.04 / 0.04 | 0.04 / 0.03 | 1315.27/1315.29 [1320.28/1320.28] | 1315.27/1315.28 [1320.28/1320.28] | 1315.32 (`outn`, base) | +4.68 |
| ss_wcs -40 C 300 mVpp | 0.04 / 0.04 | 0.03 / 0.03 | 1315.09/1315.11 [1320.28/1320.28] | 1315.09/1315.10 [1320.28/1320.28] | 1315.14 (`outn`, base) | +4.86 |
| ss_wcs -40 C 305 mVpp | 0.04 / 0.04 | 0.04 / 0.04 | 1314.90/1314.92 [1320.27/1320.28] | 1314.90/1314.91 [1320.27/1320.28] | 1314.96 (`outn`, base) | +5.04 |
| sf_typ -40 C 170 mVpp | 0.03 / 0.03 | 0.00 / 0.01 | 1315.31/1315.31 [1320.00/1320.01] | 1315.29/1315.29 [1319.99/1319.99] | 1315.32 (`outn`, base) | +4.68 |
| sf_typ -40 C 175 mVpp | 0.03 / 0.03 | 0.01 / 0.01 | 1315.09/1315.09 [1320.01/1320.01] | 1315.07/1315.07 [1320.00/1320.00] | 1315.10 (`outn`, base) | +4.90 |
| sf_typ -40 C 180 mVpp | 0.04 / 0.03 | 0.01 / 0.01 | 1314.86/1314.86 [1320.00/1320.01] | 1314.84/1314.85 [1320.00/1320.00] | 1314.87 (`outn`, base) | +5.13 |

- Reproduction: the baseline re-run differs from the `20261204-092628-09ffe70-mux-r3-swing` record's own values at these samples by at most **0.00 mV** over 21 paired readings (that record ran locally on ngspice 47 / klt 0.9.0; this one on the fleet).

### Conclusion

- **Both corrected collectors stay at or below 1.32 V at every recorded sample and setting. The highest reading is 1315.50 mV (`outn`, ss_wcs -40 C 290 mVpp, base setting), +4.50 mV against the ceiling, against -0.32 mV on the baseline at the same sample and setting.**

## What was corrected and what it costs

At the clock crossover both tail switches are half off, the load current through `RSm` collapses for about 30 ps, and the load return `vlm` rode from its 1.306 V settled level to within 2 mV of the rail while the predriver emitter, following the rising common mode, coupled about 40 uA back through `Cje` into the high collector. `Cvlm` (5 pF, 58 x 58 um MIM) holds `vlm` at its time-average across that deficit. It changes no DC current and no load value: the output swing, the tail current and the predriver input common mode are unchanged (the `-mos` bench of the same change compares switching and swing per corner). It lowers the settled high collector by the difference between `RSm` times the mean load current and `RSm` times the settled one, about 6 mV at 0.300 Vpp per input, which is the bypass's whole cost at this corner.

## Caveats

- Simulated, not measured. Two process pairings at one supply and temperature, at seven drives: the samples the issue names. The rest of the 0.100-0.400 Vpp drive range and the other PVT identities are #338's to verify; a drive below 0.200 Vpp has little tail current and so little `RSm` drop, and its collector rests near the rail whatever this change does.
- The bypass is an ideal capacitor with the PDK's 55 mOhm plate resistance and no interconnect: the layout's route from `vlm` to the plate adds resistance and inductance that this deck does not carry.
- The clock drive is an ideal source centred on 0.6 V, an assumption (DR-015, `Status: proposed`), not a spec value; clock delivery and the mux drive requirement stay with #338.
- Values are ngspice's own print (0.01 mV); the spread over the settings is the solver sensitivity at each sample, not a bound between samples.

## Replay

From the repository root after `scripts/setup-env.sh`; the fleet runner checks the submitting client's klt version, so name the `klt_signoff_install` pin when `klt_install` is behind it:

```sh
source scripts/env.sh
KLT_CLIENT="uvx --quiet --from klayout-tools==0.10.0 klt"   # the klt_signoff_install client the fleet runner requires, not the klt on PATH
scratch=$(mktemp -d)
python3 -I sim/tx/mux_r3_swing.py "$scratch" ss_wcs -40 300 fine
$KLT_CLIENT sim --backend batch --wait-for-capacity 600 --report-out "$scratch/replay.json" \
  "$scratch/ss_wcs_-40C_300mV_fine.request.json"
python3 -I sim/tx/mux_r3_swing.py "$scratch/old" ss_wcs -40 300 fine --netlists sim/tx/records/20261215-172703-9138a97-mux-r3-fix/baseline-netlists
$KLT_CLIENT sim --backend batch --wait-for-capacity 600 --report-out "$scratch/old-replay.json" \
  "$scratch/old/ss_wcs_-40C_300mV_fine.request.json"
```

The corrected replay is expected to exit 0 and the baseline replay 3 (R3 fail). Each row of the tables names its request by process, temperature, drive and setting.
