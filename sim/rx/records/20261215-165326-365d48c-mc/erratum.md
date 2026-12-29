## Erratum (2026-12-29, issue #349, PR #424)

Commit `a4743560` integrates the CTLE changes from `main` into both live physical-resistor decks.
The archived CTLE used 220 Ω tail resistors, 2 kΩ high-pass returns and 10 × 10 µm capacitors.
The new decks use 300 Ω, 450 Ω and 8 × 8 µm respectively. The latch bench also uses the CTLE to
set its input common mode. The figures in this record describe the archived circuit only.

| File under `sim/rx/` | Campaign SHA-256 at `365d48c` | SHA-256 at `a4743560` |
|---|---|---|
| `latch_regen_mc.sp` | `6d4b1f346797f970a4826a3d93c9c6c35862f910ef774dd47de2f180e27d94de` | `d6df130362d489c31346972f139e280b479ab3cde5ed677dc9b4ffbed84130a2` |
| `ctle_tran_mc.sp` | `c76ce9d3a3f66524273a2a2ecde3a761f2a6b7bfc5eea6e317bb2a308018b2ac` | `b1eae8d394e9755ffdba53382d3fc34551153470a1ed5153124ed66c63d1da32` |

Both as-run decks and their requests are in the [campaign input archive](inputs.tar.gz).
The [paired-window probes](../20261229-232900-r3-timestep/record.md) replay those bytes.
