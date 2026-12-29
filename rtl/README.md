# rtl

CMOS digital partition of the single-lane SerDes: everything at or below the
625 MHz word clock (DR-001 decision 3). T1 item 1 (design sources, *Digital*),
issue #23. The spec is still PROPOSED (#2); rows R11, R13, R15 and R22 are read
as the draft. **Nothing here is a measurement**, and nothing here is a PLL or VCO.

## Modules

| File | Function |
|---|---|
| `serdes_prbs_gen.v` | PRBS-7 / PRBS-31 generator, 16 bits per clock |
| `serdes_prbs_chk.v` | self-synchronising PRBS-7 / PRBS-31 checker, lock, error and bit counters, sticky lost-lock flag |
| `serdes_cdr_pd.v` | word-level Alexander (bang-bang) phase-detector reduction |
| `serdes_cdr_filter.v` | CDR digital loop filter: second-order (proportional + fractional integral, DR-011) |
| `serdes_loopback.v` | TX source mux, registered TX word, parallel-loopback mux |
| `serdes_eye_mon.v` | eye-monitor dwell controller (host steps phase / sampler offset) |
| `serdes_ctrl.v` | SPI control/readout interface and register file |
| `serdes_digital_top.v` | the partition; boundary ports to the analog partition |

Conventions that cross the analog boundary (also in the module headers):

- A word is 16 bits at 625 MHz; **bit 0 is the first bit on the line**, both directions.
- PRBS polynomials (the spec does not name them): PRBS-7 `x^7+x^6+1`, PRBS-31 `x^31+x^28+1`,
  seed all-ones. Registers and reset values: header of `serdes_ctrl.v`.
- `edge[k]` is the edge sample between `data[k-1]` and `data[k]`. `corr > 0` asks the loop to
  delay the sampling clock (raise the PI code). The PI code is 7 bits, 128 codes per 5 GHz
  clock period (2 UI).
- Pins (R22, at most 8): `clk, rst_n, spi_cs_n, spi_sclk, spi_mosi, spi_miso, spi_miso_oe, status_o`.
  `test_top.pin_budget` parses the port list and enforces it.
- Scope: the CML last two serialiser stages, the 5 GHz clock path and the samplers are
  analog (#21, #22). The only serialiser state here is the 16-bit TX word register; the
  bit-0-first serialiser and the deserialiser are **bench models** in `tests/test_top.py`
  that check word ordering at every misalignment.

## Verification

```
rtl/tests/run.sh            # all benches, one at a time (about 30 s)
rtl/tests/run.sh prbs_chk   # one bench
```

cocotb is provisioned per run in a throwaway `uvx` environment at the version pinned in
`layout/tools.json`; Icarus and Yosys come from the worker and their versions are checked
against the same file. Each module is compared **bit-exact against `tests/serdes_ref.py`**
(plain Python, no dependencies): PRBS sequences, checker lock and counts, phase-detector
votes, loop-filter fixed-point arithmetic. Beyond the reference:

- PRBS-7 period 127 and balance; lock from arbitrary seed and bit alignment; each injected
  line error counted exactly once; stuck-at-0 never locks; loss of lock and re-lock;
  counter saturation; the sticky lost-lock flag (issue #462): set on the clock lock falls,
  held through an idle gap and the relock, cleared by `clear` only, while the hunt before
  the first lock and isolated errors below the loss threshold leave it clear.
  `serdes_ref.PrbsChk` is a register-level model of the pipelined checker
  (`clock(word)` per edge), compared after every clock.
- Loop filter (the DR-011 second-order loop, #134): bit-exact over 20 000 random votes with
  held and invalid words, saturation at +-FMAX and recovery, hold, clear and clear-flush of the
  integral pipeline, the decimation count (one integral step per 16 accepted words), the
  whole-LSB `freq_o` view, and the group-boundary rule (the integral step reaches the phase
  accumulator four clocks after the group-closing word; `test_cdr.py` pins the vector). `cdr_guard`
  is the negative control for the elaboration check that refuses KI = 1 without fractional bits.
  A +-300 ppm (R13) run of 62 500 words (1e6 UI) around a bench plant gives no slip, at the
  filter input and again through PD + filter in the top. **This checks the filter arithmetic
  and tracking only. It is not the behavioural CDR model of DR-002 and is not link evidence.**
  On the top bench's 7-clock loop the second-order loop settles: worst phase error after
  acquisition 616 LSB, mean integrator 39.3 (the former KP 16 / KI 1 integer loop rang at
  1618 LSB and 39.8; half a UI = 4096 LSB is the no-slip bound the bench enforces). The loop
  analysis and the link-level grading are DR-007 / DR-010 / DR-011 (`sim/bench/`).
- Eye monitor: settle and dwell counting, idle gaps between words, error and bit counts
  against the bench model, dwell 0 counted as one word, restart while busy ignored
  (`test_eye`, which drives `chk_locked` itself). `eye_lock` is the bench that connects
  the monitor to the real checker (`serdes_prbs_gen` -> `serdes_prbs_chk` ->
  `serdes_eye_mon`, one word inverted on the line in a chosen clock). The checker drops
  `locked` one clock after the word that loses it, so a loss on the last counted word
  reaches the monitor in its closing cycle only; the monitor reads `chk_locked` there
  too (issue #451). The sweep moves the inverted word one clock per row: every counted
  word that loses lock flags the point, the word after the dwell does not.
- SPI: reset values, round trips, field masking, write-1 pulses, snapshot, aborted frames;
  STATUS[5] reads back the checker's lost-lock flag with or without `chk_locked` and ignores
  writes.
- Lost-lock flag over SPI (`test_top`, issue #462). A checker that drops lock hunts and
  relocks by itself, and STATUS[0] shows only the live level, so a host could read a locked
  checker and a small ERR count after a dropout, with the hunting words in neither ERR nor
  BIT. `dropout_between_reads_leaves_lost_flag_set` puts two inverted words on the serial
  path between two SPI reads (PRBS-7 and PRBS-31): the status pin is low for 4 clocks, and
  the second read, after a snapshot, is locked with STATUS[5] set and ERR 32. `chk_clear`
  clears it. Against the RTL before the fix the same bench fails (STATUS 0x1 for 0x21).
  `clean_window_leaves_lost_flag_clear` runs the host's clean window (clear, lock, dwell
  with three isolated line errors, snapshot, read) and reads STATUS 0x0001 and ERR 3; the
  serial-path and parallel-loopback benches check the same bit.
- `top_gl` runs the top bench against the committed gate-level netlist (functional
  `sg13g2_stdcell` models from the repo-local PDK fetch, `scripts/setup-env.sh`). It passes
  with the same closed-loop numbers as the RTL.

## Synthesis (`synth/`)

`synth/request.json` is the `klt synthesize` request (`sg13g2_stdcell`, `typ_1p20V_25C`, 1.6 ns
target = 625 MHz). Committed beside it: the gate-level netlist `serdes_digital_top_synth.v` and
the envelope `serdes_digital_top.synth.json`.

```
scripts/synth-regen.sh         # after ANY edit under rtl/*.v or to the request; then commit rtl/synth/
scripts/check-synth-fresh.sh   # exit 0 fresh, 3 stale (klt synthesize --check); also checks the netlist hash
```

Both run the klt pinned in `layout/toolchain.json` through `uvx`, never the host install.
The check hashes the RTL files byte for byte, so even a comment edit needs a regenerate.

Last regeneration (klt `0.10.0` = `9152898a`, Yosys 0.67; RTL at `18654b5`, issue #462): 4934
cells, 74 622 um2 (37 329 um2 sequential), no latches, loops or multiple drivers. Gate-level STA
(OpenSTA via `klt sta`, `scripts/sta-paths.sh`; typ_1p20V_25C, ideal clock, no wires or placement,
so a pre-layout *estimate* at **one corner**, not a post-route or PVT number) puts the worst setup
slack at **+0.070 ns** against the 1.6 ns period (fmax 653.7 MHz, 0 violating endpoints, hold
+0.20 ns). That is a margin of about 4 %: layout parasitics and clock skew will consume it, so
this shows the RTL *can* be structured for 625 MHz, not that the placed design meets it.
Before issue #36 the worst slack was -2.09 ns (DR-005). Record: `synth/sta/`; the change and
what it cost: `spec/decisions/DR-006-digital-timing-restructure.md`.
Worst setup slack by endpoint module: checker +0.19 ns, phase detector +0.19 ns, eye monitor
+0.07 ns, loop filter +0.16 ns, loopback +0.52 ns, control +0.13 ns, PRBS generator +0.27 ns.
The global worst path is now the eye monitor's: the checker's `word_valid` register through the
bit-count carry chain to `bit_cnt[31]` (`u_chk/_2099_` -> `u_eye/_1048_` in this netlist).

Issue #462 (the sticky lost-lock flag) cost 78 cells and 1 090 um2 (+1.5 %) and bought that
slack. Its first netlist, the flag added to the `case` readback mux and nothing else, read
**-0.021 ns** with 3 violating endpoints, all in the control block: the address register through
the address decode and the mux to the shifter, the path that was the worst at +0.014 ns in the
regeneration before (RTL at `1daf0af`, 4856 cells, 73 532 um2: checker +0.08, phase detector
+0.19, eye monitor +0.07, loop filter +0.16, loopback +0.42, control +0.01, PRBS generator
+0.27 ns) and the one before that (klt 0.9.0, RTL at `e582a86`, 4840 cells, 73 474 um2: checker
+0.07, phase detector +0.20, eye monitor +0.09, loop filter +0.16, loopback +0.43, control
+0.01, PRBS generator +0.27 ns, same global +0.014 ns). A +0.014 ns path does not survive abc
re-mapping the design around a new mux input. `serdes_ctrl` now keeps the read address as a
one-hot `sel` and the readback mux is an AND-OR over it, so the decode lies on the load path of
`sel` (7 -> 18 flip-flops), not between an address register and the shifter. `sel` loads on the
clock `a` did, so the read timing is unchanged. The control block's worst path is now its frame
counter through the `nrise == 8` decode to the shifter (+0.13 ns).

Pipeline latency added by the restructure (all in clocks of the 625 MHz word clock):
RX words registered in `serdes_loopback` (+1), phase detector 1 -> 3 stages, filter `pi_code`
at +3 from `corr` (was +1), checker `word_valid` at +4 (was +1) and `locked` at +1 (was 0);
SPI control writes take effect one clock later (registered in the top). CDR loop delay from
the RX word to `pi_code`: 2 -> 7 clocks. The loop filter's integral path (#134) adds its own
pipeline on top: `freq_o` shows an integral step three clocks after the group-closing word,
and the phase accumulator adds it from the fourth clock on. SPI reads add no stage (issue
#462 moved the address decode, not the read).
(`klt synthesize`'s own integrated `sta` stays null: it cannot analyse a hierarchical netlist.)
