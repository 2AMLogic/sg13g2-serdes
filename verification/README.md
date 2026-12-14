# verification

- `testbench-inventory.json` is the T1 item 9 inventory, generated from `sim/bench/benches.json`
  (`python3 -I sim/bench/gen_inventory.py`); its attestation envelope is `manifests/evidence/item9.json`.
  Draft-spec scope, cold-start commands and declared gaps: `sim/README.md` "Testbenches".
- `evidence-map.md` is the T1 item 8 evidence table: committed TX and RX `klt sim` results mapped to
  the PROPOSED spec rows and validation-plan gates, each with its coverage class, the raw result and
  its status, corner, process, supply, termination, lane rate and simulation scope, then the remaining
  gaps. `evidence-map.json` is its hand-curated declaration (report path, pinned sha256, corner,
  measurements, row or gate, lane rate, termination, coverage); `gen_evidence_map.py` re-derives
  every value from the pinned raw reports and never from the declaration.

Regenerate the table from a clean checkout (python3 standard library only):

    python3 -I verification/gen_evidence_map.py

`python3 -I verification/gen_evidence_map.py --check` fails when the committed table differs, or when
a pinned report is `missing` (removed) or `incompatible` (substituted bytes, not a corner report, or
without the declared corner or measurement). `scripts/check-ci.sh harness` runs that check and the
self-test `verification/test_gen_evidence_map.py`, which also proves that a comparable group mixing
lane rates or terminations is rejected and that an AC probe cannot declare a lane rate.

The spec is not ratified (issue #2): every threshold in the table is provisional and the table is not
a signoff. Item 8 stays `unmet` in `manifests/sg13g2-serdes.signoff.json`.
