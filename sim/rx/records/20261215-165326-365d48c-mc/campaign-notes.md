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
