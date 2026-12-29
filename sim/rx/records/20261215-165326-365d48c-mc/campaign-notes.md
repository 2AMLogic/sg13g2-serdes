# Campaign notes: 20261215-165326-365d48c-mc

History of this one run, kept out of `record.md` because `make_record_mc.py` renders only what a run's own
files show. Simulated, never measured.

- Bench commit `365d48c` (generator `sim/rx/tools/gen_requests.py`). The staged model libraries include
  `resistors_mod_mismatch.lib` (sha256 `f0aa7d90...`); `r3_cmc.osdi` was runner-resolved from the fleet image.
- `reports.tar.gz` holds both raw `klt` reports (every sample's measurements) and the latch run's
  `batch-complete.json` (its 47 fleet jobs; the CTLE run used 32).
- The latch run's first client was killed at its tool timeout after launching 37 of 47 shards;
  `klt sim --resume` collected those and launched the other 10, so the latch report is one resume (`--resume`
  is refused a changed fingerprint; the request and decks are the committed ones).
- The first latch submit was refused `outdir_locked` by the concurrent CTLE client sharing
  `sim/rx/.klt/sim`; no unit ran. `run_sizing.sh mc` runs the two requests in sequence, so that cannot arise
  there. `exit-codes.txt` keeps the three client exits of this campaign.
- The CTLE run's two errored units were `timestep_too_small` aborts at 125 C: hbt_typ/125C/mc12 and
  hbt_bcs/125C/mc72.
- Local debug probe on the submitting host (1 corner x 2 samples, `--backend local`): the two samples moved
  `latch_xl_qs1_vc_max` by 6.5 mV under the same sections.

## Archived run observations

- The archived `family_mismatch` metadata reports `other` with `active: null`. The latch collector's
  standard deviation at hbt_bcs/1.320 V/125 °C was 0.96 mV under plain HBT and CAP sections. See the
  local probe above and the [upstream resistor classification issue](https://github.com/2AMLogic/klayout-tools/issues/9479).
- Cold latch-deck aborts included `timestep_too_small` and `singular_matrix` at an `r3_cmc` `dt` node,
  including `xclk.xrlq1b.dt`. The converged sample counts leave the clock bindings open.
- At the hot latch binding, the ideal-resistor collector peak was 1.31076 V (9.24 mV margin).
  The physical-resistor mean rose 7.65 mV to 1.318415 V. The input common mode fell from 0.7417 V to
  0.68306 V in that comparison. At the 125 °C reference corners the `rsil` temperature coefficient is
  3100 ppm/°C.
- At the 0.25 V decision level, hbt_bcs/1.200 V/−40 °C reached the threshold in 44 rising and 39 falling
  crossings out of 100 attempts. At hbt_wcs/1.080 V/125 °C the counts were 13 rising and 28 falling.
  The ideal-resistor peak magnitudes used for comparison were 0.2549 V and 0.241 V, respectively.
- The driven CTLE had a 3.15 mV margin at 3 sigma with a window at all nine corners. The 60 ohm loads
  were retained for this design increment on the resistor-mismatch evidence recorded in DR-018.

2026-12-25: `record.md` and `r3-mc-summary.json` re-rendered from the same archived reports. No campaign was re-run. The reports came from unbounded `.meas` cards; the renderer now counts a regeneration crossing later than 400 ps as unreached, and `latch_regen_mc.request.json` bounds the target with `to=` for future runs.

To reproduce both rendered files, unpack `reports.tar.gz` in a fresh directory and copy
`numerics-note.md`, `erratum.md` and `campaign-notes.md` alongside the reports. Run
`python3 -I sim/rx/tools/make_record_mc.py <directory>` from the repository root.
