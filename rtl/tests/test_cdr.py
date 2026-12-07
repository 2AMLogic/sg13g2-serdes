"""serdes_cdr_filter: bit-exact against serdes_ref.CdrFilter, saturation, hold,
clear, the group-boundary rule of the fractional integral path, and a +-300 ppm
(R13) drive at the filter-input level.

The ppm run closes the loop around a bench plant (data phase drifting at the
offset, a bang-bang detector with random transition density). It checks the
FILTER's arithmetic and tracking at the filter input only; it is not the
statistical link/CDR behavioural model (DR-002) and is not link evidence."""
import random

import cocotb
from cocotb.triggers import FallingEdge

import bench_util as bu
import serdes_ref as ref

WORD_UI = 16
LSB_PER_UI = 16384 / 2            # one clock period = 2 UI (half rate)

LAG = 2            # pi_code (F2, F3) and freq_o / freq_sat (integrator stages A, B)
                   # trail the model by two clocks
RESET = (0x40, 0, 0)
hist = []          # model (pi_code, freq, sat) after each clock, oldest first


async def setup(dut, **inp):
    hist[:] = [RESET] * (LAG + 1)
    dut.clear.value = 0
    dut.en.value = 1
    dut.hold.value = 0
    dut.corr_valid.value = 0
    dut.corr.value = 0
    await bu.start(dut)


def sgn(sig):
    v = sig.value
    return v.to_signed() if hasattr(v, "to_signed") else int(v)


async def step(dut, m, corr, valid=1, acc=None, check=True):
    """One clock with `corr` driven. `acc` says whether the RTL accepts the word (default: a valid
    word, en high, hold low); the model advances exactly as the RTL does. Outputs are compared with
    the model's values LAG clocks back."""
    dut.corr.value = corr
    dut.corr_valid.value = valid
    await FallingEdge(dut.clk)
    if int(dut.clear.value):            # clear flushes the pipeline: outputs are at reset value now
        m.clear()
        hist[:] = [RESET] * (LAG + 1)
    else:
        if acc is None:
            acc = valid
        m.update(corr) if acc else m.idle()   # a clock without an accepted word still advances the pipeline
        hist.append((m.pi_code, m.freq, int(m.sat)))
    if check:
        got = (int(dut.pi_code.value), sgn(dut.freq_o), int(dut.freq_sat.value))
        want = hist[-1 - LAG]
        if got != want:
            bu.fail("model", f"pi/freq/sat got {got}, want {want}")


async def idle(dut, m, n):
    for _ in range(n):
        await step(dut, m, 0, valid=0, check=False)


def outputs(dut):
    return (int(dut.pi_code.value), sgn(dut.freq_o), int(dut.freq_sat.value))


def expect_t(kind, got, want, what):
    if got != want:
        bu.fail(kind, f"{what}: got {got}, want {want}")


@cocotb.test()
async def reset_state(dut):
    await setup(dut)
    await FallingEdge(dut.clk)
    m = ref.CdrFilter()
    bu.expect("reset", int(dut.pi_code.value), m.pi_code, "pi_code at reset (mid-scale)")
    if sgn(dut.freq_o) != 0 or int(dut.freq_sat.value):
        bu.fail("reset", "freq/sat not clear at reset")


@cocotb.test()
async def random_votes_match_model(dut):
    rng = random.Random(3)
    await setup(dut)
    m = ref.CdrFilter()
    for _ in range(20000):
        c = rng.randint(-16, 16)
        valid = rng.random() < 0.9
        await step(dut, m, c, valid)
    if m.sat:
        bu.fail("random", f"the random run railed the integrator (fint {m.fint}): it no longer covers the linear range")


@cocotb.test()
async def group_boundary_frequency_arrives_three_clocks_late(dut):
    """DR-011 boundary rule. Sixteen accepted votes of -4 close the first group: the
    integrator takes -64 (2^-6 LSB units, freq_o -1). The RTL's integrator adder is a
    two-stage pipeline behind the vote sum, so the phase accumulator adds the frequency
    as it was three clocks earlier: words 17 and 18 still add 0 (phase 8192 - 16*32 =
    7680, pi_code 60), and word 19 is the first to add -1 (7679, pi_code 59). Adding
    the just-updated frequency on word 16 (the DR-011 sweep model's ArchFilter rule)
    would give 7679 / 59 three words earlier; these numbers pin the RTL's rule."""
    await setup(dut)
    m = ref.CdrFilter()
    expect_t("defaults", (m.kp, m.ki, m.fmax, m.frac, m.decim), (8, 1, 1023, 6, 16), "reference defaults")
    for _ in range(16):
        await step(dut, m, -4)
    expect_t("boundary", (m.phase, m.pi_code, m.fint, m.freq, m.sat), (7680, 60, -64, -1, False),
             "model after the closing word")
    expect_t("boundary", outputs(dut), (60, 0, 0), "RTL at the closing word's clock edge: freq_o still 0")
    for want in (7680, 7680, 7679):       # words 17, 18: the phase sum still adds 0; word 19: -1
        await step(dut, m, 0)             # step() also checks freq_o: -1 from two clocks after the close
        expect_t("arrival", (m.phase, m.pi_code), (want, want >> 7), "model, zero votes after the close")
    await idle(dut, m, LAG)
    expect_t("arrival", outputs(dut), (59, -1, 0), "RTL once the integrator step has reached the phase")


@cocotb.test()
async def decimation_counts_accepted_words_only(dut):
    """The integral path updates once per 16 ACCEPTED words: held and invalid words
    do not advance the vote accumulator or the group count."""
    await setup(dut)
    m = ref.CdrFilter()
    for _ in range(8):
        await step(dut, m, -4)
    dut.hold.value = 1
    await step(dut, m, -4, acc=0)
    await step(dut, m, -4, acc=0)
    dut.hold.value = 0
    await step(dut, m, -4, valid=0)
    await step(dut, m, -4, valid=0)
    if m.fint != 0:
        bu.fail("decim", f"integrator moved before 16 accepted words: {m.fint}")
    for _ in range(7):
        await step(dut, m, -4)
    if m.fint != 0:
        bu.fail("decim", f"integrator moved after 15 accepted words: {m.fint}")
    await step(dut, m, -4)
    bu.expect("decim", m.fint, -64, "integrator after the 16th accepted word")
    await idle(dut, m, LAG)
    expect_t("decim", outputs(dut), (60, -1, 0), "RTL after the closing word")


@cocotb.test()
async def freq_o_is_the_whole_lsb_view(dut):
    """freq_o = fint >> FRAC (floor): +16 votes give 16/64 (freq_o 0), the next
    group of -1 votes returns to 0, a further one gives -16/64 (freq_o -1)."""
    await setup(dut)
    m = ref.CdrFilter()
    for c in (1, -1, -1):
        for _ in range(16):
            await step(dut, m, c)
        await idle(dut, m, LAG)
        bu.expect("freq_o", sgn(dut.freq_o), m.freq, f"freq_o with fint {m.fint}")
    expect_t("freq_o", (m.fint, sgn(dut.freq_o), int(dut.freq_sat.value)), (-16, -1, 0), "floor view")


@cocotb.test()
async def saturation_and_recovery(dut):
    """+-16 per word: each group moves the integrator 256/64 = 4 LSB, so it rails at
    +FMAX after 256 groups (the 256th crosses the clamp) and at -FMAX 512 groups
    later; freq_sat clears with the first group back inside the clamp."""
    await setup(dut)
    m = ref.CdrFilter()
    for _ in range(16 * 255):
        await step(dut, m, 16)
    expect_t("pre-rail", (m.freq, m.sat), (1020, False), "one group below the rail")
    for _ in range(16):
        await step(dut, m, 16)
    expect_t("rail+", (m.freq, m.fint, m.sat), (1023, 1023 << 6, True), "clamped at +FMAX")
    await idle(dut, m, LAG)
    if sgn(dut.freq_o) != 1023 or not int(dut.freq_sat.value):
        bu.fail("saturate+", f"RTL at the rail: {outputs(dut)}")
    for _ in range(16 * 512):
        await step(dut, m, -16)
    expect_t("rail-", (m.freq, m.fint, m.sat), (-1023, -(1023 << 6), True), "clamped at -FMAX")
    await idle(dut, m, LAG)
    if sgn(dut.freq_o) != -1023 or not int(dut.freq_sat.value):
        bu.fail("saturate-", f"RTL at the rail: {outputs(dut)}")
    for _ in range(16):                # recover: sat clears with the first group inside the clamp
        await step(dut, m, 1)
    expect_t("recover", (m.freq, m.sat), (-1023, False), "off the rail, sat clear")
    await idle(dut, m, LAG)
    if sgn(dut.freq_o) != -1023 or int(dut.freq_sat.value):
        bu.fail("recover", f"RTL off the rail: {outputs(dut)}")


@cocotb.test()
async def hold_clear_enable(dut):
    await setup(dut)
    m = ref.CdrFilter()
    for c in (5, -3, 7, 7, 2):
        await step(dut, m, c)
    dut.hold.value = 1
    for c in (9, 9, 9):
        await step(dut, m, c, acc=0)       # held: the word is not accepted
    dut.hold.value = 0
    dut.en.value = 0
    for c in (9, 9):
        await step(dut, m, c, acc=0)       # disabled
    dut.en.value = 1
    await step(dut, m, 4)
    dut.clear.value = 1
    await step(dut, m, 4)
    dut.clear.value = 0
    bu.expect("clear", int(dut.pi_code.value), 64, "pi_code after clear")
    await idle(dut, m, 2 * LAG)
    if outputs(dut) != RESET:
        bu.fail("clear", f"outputs after clear: {outputs(dut)}")


@cocotb.test()
async def clear_flushes_the_integral_pipeline(dut):
    """`clear` one clock after a group-closing word, with the integrator's stages A
    and B still in flight: nothing lands, and the next group needs 16 fresh words."""
    await setup(dut)
    m = ref.CdrFilter()
    for _ in range(16):
        await step(dut, m, -16)
    dut.clear.value = 1
    for _ in range(4):
        await step(dut, m, 0)           # in-flight update must not land
    dut.clear.value = 0
    for _ in range(15):
        await step(dut, m, 8)
    await idle(dut, m, LAG)
    if sgn(dut.freq_o) != 0 or int(dut.freq_sat.value):
        bu.fail("clear-flush", f"integrator after clear and 15 words: {outputs(dut)}")
    await step(dut, m, 8)
    await idle(dut, m, LAG)
    bu.expect("clear-flush", sgn(dut.freq_o), 2, "freq_o after the first full group (16*8/64)")


async def ppm_run(dut, ppm, words, seed):
    rng = random.Random(seed)
    await setup(dut)
    m = ref.CdrFilter()
    drift = 8e-6 * ppm * 16384         # phase LSB per word
    data_ph = float(m.phase)           # data starts aligned with the clock
    worst = 0.0
    worst_after = 0.0
    for w in range(words):
        data_ph += drift
        err = ((m.phase - data_ph + 8192) % 16384) - 8192     # clock minus data, LSB
        ntrans = sum(rng.getrandbits(1) for _ in range(WORD_UI))
        corr = -ntrans if err > 0 else ntrans   # clock late (err>0) -> advance (neg)
        await step(dut, m, corr)
        worst = max(worst, abs(err))
        if w > 6000:
            worst_after = max(worst_after, abs(err))
    return m, worst, worst_after


@cocotb.test()
async def tracks_plus_300ppm(dut):
    m, worst, after = await ppm_run(dut, +300, 62500, 1)    # 62500 words = 1e6 UI
    slip = 0.5 * LSB_PER_UI                                 # half a UI
    cocotb.log.info("+300 ppm: freq %d (ideal 39), worst err %.0f LSB, after-acq %.0f LSB, slip limit %.0f",
                    m.freq, worst, after, slip)
    if worst >= slip:
        bu.fail("slip", f"+300 ppm: phase error {worst:.0f} LSB reached half a UI ({slip:.0f})")
    if abs(m.freq - 39) > 6:
        bu.fail("freq", f"+300 ppm: integrator {m.freq}, ideal ~39")


@cocotb.test()
async def tracks_minus_300ppm(dut):
    m, worst, after = await ppm_run(dut, -300, 62500, 2)
    slip = 0.5 * LSB_PER_UI
    cocotb.log.info("-300 ppm: freq %d (ideal -39), worst err %.0f LSB, after-acq %.0f LSB", m.freq, worst, after)
    if worst >= slip:
        bu.fail("slip", f"-300 ppm: phase error {worst:.0f} LSB reached half a UI ({slip:.0f})")
    if abs(m.freq + 39) > 6:
        bu.fail("freq", f"-300 ppm: integrator {m.freq}, ideal ~-39")
