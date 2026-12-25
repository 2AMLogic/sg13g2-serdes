"""serdes_prbs_chk vs serdes_ref.PrbsChk, bit-exact on every word, plus the
behavioural properties the reference alone does not prove (exact error counts,
lock from an arbitrary seed, no lock on stuck-at-0, loss of lock, the sticky
lost-lock flag)."""
import random

import cocotb
from cocotb.triggers import FallingEdge

import bench_util as bu
import serdes_ref as ref


async def setup(dut, sel31):
    dut.en.value = 0
    dut.clear.value = 0
    dut.rx_word.value = 0
    dut.sel31.value = sel31
    await bu.start(dut)


DRAIN = 8      # clocks for a word to leave the pipeline and be counted


class Drv:
    """One word per clock into the DUT and the register-level model
    (serdes_ref.PrbsChk), compared after every clock edge: lock flag, the sticky
    lost-lock flag, word_err, word_valid and the resolved counters. flush() clocks
    idle cycles (en = 0) until the last word has been counted."""

    def __init__(self, dut, order):
        self.d, self.m = dut, ref.PrbsChk(order)

    def check(self):
        d, m = self.d, self.m
        got = (int(d.locked.value), int(d.lock_lost.value), int(d.word_valid.value),
               int(d.word_err.value), int(d.err_cnt.value), int(d.bit_cnt.value))
        want = (int(m.locked), int(m.lock_lost), int(m.word_valid), m.word_err, m.err, m.bits)
        if got != want:
            bu.fail("model", f"locked/lock_lost/word_valid/word_err/err/bits got {got}, want {want}")

    async def word(self, w):
        """Feed one word; compare all DUT outputs to the model after the edge."""
        d = self.d
        d.rx_word.value = w
        d.en.value = 1
        self.m.clock(w)
        await FallingEdge(d.clk)
        self.check()
        return self.m

    async def flush(self):
        self.d.en.value = 0
        for _ in range(DRAIN):
            self.m.clock(None)
            await FallingEdge(self.d.clk)
            self.check()
        self.d.en.value = 1


def stream(order, nwords, seed_state=None, errors=(), shift=0):
    """Words from the PRBS stream, optionally starting at an arbitrary state, a
    bit offset `shift` (deserialiser misalignment) and with bit errors at the
    given absolute bit positions."""
    h = ref.mask(order) if seed_state is None else seed_state
    bits = ref.prbs_bits(order, nwords * 16 + shift, h)[shift:]
    for pos in errors:
        bits[pos] ^= 1
    return [ref.pack(bits[i * 16:(i + 1) * 16]) for i in range(nwords)]


@cocotb.test()
async def clean_prbs7_locks(dut):
    await setup(dut, 0)
    c = Drv(dut, 7)
    for w in stream(7, 40):
        m = await c.word(w)
    await c.flush()
    if not m.locked or m.lock_lost or m.err != 0 or m.bits == 0:
        bu.fail("lock", f"PRBS-7 clean stream: locked={m.locked} lock_lost={m.lock_lost} "
                        f"err={m.err} bits={m.bits}")


@cocotb.test()
async def clean_prbs31_locks(dut):
    await setup(dut, 1)
    c = Drv(dut, 31)
    for w in stream(31, 40):
        m = await c.word(w)
    if not m.locked or m.err != 0:
        bu.fail("lock", f"PRBS-31 clean stream: locked={m.locked} err={m.err}")


@cocotb.test()
async def lock_from_arbitrary_seed_and_alignment(dut):
    rng = random.Random(23)
    for order in (7, 31):
        for trial in range(6):
            await setup(dut, 1 if order == 31 else 0)
            c = Drv(dut, order)
            st = rng.randrange(1, ref.mask(order) + 1)
            for w in stream(order, 50, st, shift=rng.randrange(16)):
                m = await c.word(w)
            await c.flush()
            if not m.locked or m.err != 0:
                bu.fail("lock", f"PRBS-{order} seed {st:#x}: locked={m.locked} err={m.err}")


@cocotb.test()
async def injected_errors_counted_once(dut):
    """Single line errors after lock are counted exactly once each (the
    free-running reference does not multiply them by the number of taps)."""
    rng = random.Random(7)
    for order in (7, 31):
        await setup(dut, 1 if order == 31 else 0)
        c = Drv(dut, order)
        nwords = 400
        pos = sorted(rng.sample(range(16 * 60, 16 * nwords - 16, 1), 25))
        # keep errors far enough apart that no word reaches the loss-of-lock threshold
        pos = [p for i, p in enumerate(pos) if i == 0 or p - pos[i - 1] > 40]
        for w in stream(order, nwords, errors=pos):
            m = await c.word(w)
        await c.flush()
        if m.err != len(pos) or not m.locked or m.lock_lost:
            bu.fail("count", f"PRBS-{order}: injected {len(pos)}, counted {m.err}, "
                             f"locked={m.locked} lock_lost={m.lock_lost}")


@cocotb.test()
async def stuck_at_zero_never_locks(dut):
    await setup(dut, 0)
    c = Drv(dut, 7)
    for _ in range(100):
        m = await c.word(0)
    if m.locked:
        bu.fail("stuck0", "checker locked onto an all-zero line")


@cocotb.test()
async def random_data_does_not_hold_lock(dut):
    rng = random.Random(5)
    await setup(dut, 0)
    c = Drv(dut, 7)
    locked_words = 0
    for _ in range(300):
        m = await c.word(rng.getrandbits(16))
        locked_words += m.locked
    if locked_words > 5:
        bu.fail("randlock", f"locked for {locked_words} of 300 random words")


@cocotb.test()
async def loss_of_lock_and_relock(dut):
    await setup(dut, 0)
    c = Drv(dut, 7)
    rng = random.Random(9)
    for w in stream(7, 40):
        m = await c.word(w)
    assert m.locked
    for _ in range(12):                  # loss is decided a few words late
        m = await c.word(rng.getrandbits(16))
    if m.locked:
        bu.fail("loss", "lock not dropped under random data")
    await c.flush()
    err_before = m.err
    for w in stream(7, 60, 0x55):
        m = await c.word(w)
    await c.flush()
    if not m.locked or m.err != err_before:
        bu.fail("relock", f"relock failed: locked={m.locked} err {m.err} vs {err_before}")


@cocotb.test()
async def lock_loss_leaves_a_sticky_flag(dut):
    """`lock_lost` (issue #462) rises on the clock `locked` falls to a loss and
    stays set through an idle gap and the relock; `clear` is the only thing
    besides reset that clears it. The hunt before the first lock and line errors
    below the loss threshold leave it clear."""
    for order, s31 in ((7, 0), (31, 1)):
        await setup(dut, s31)
        c = Drv(dut, order)
        ws = stream(order, 400, errors=[16 * 50 + 3, 16 * 130 + 9, 16 * 131 + 1])
        m = None
        for w in ws[:140]:
            m = await c.word(w)
        if (m.locked, m.lock_lost, m.err) != (True, False, 3):
            bu.fail("lost-clean", f"PRBS-{order}: clean window with 3 isolated errors: "
                                  f"locked={m.locked} lock_lost={m.lock_lost} err={m.err}")
        # one inverted word on the line: 16 mismatches >= LOSS_THR (8)
        m = await c.word(ws[140] ^ 0xFFFF)
        k = 141
        while m.locked:
            m = await c.word(ws[k])
            k += 1
        if not m.lock_lost:
            bu.fail("lost-set", f"PRBS-{order}: lock dropped, lock_lost not set on the same clock")
        if m.err != 19:
            bu.fail("lost-count", f"PRBS-{order}: err {m.err} at the drop, want 19 (3 + 16)")
        await c.flush()
        if not m.lock_lost:
            bu.fail("lost-idle", f"PRBS-{order}: lock_lost cleared by an idle gap")
        err_drop = m.err
        for w in ws[k:]:
            m = await c.word(w)
        await c.flush()
        if (m.locked, m.lock_lost) != (True, True):
            bu.fail("lost-sticky", f"PRBS-{order}: after the relock locked={m.locked} "
                                   f"lock_lost={m.lock_lost}")
        cocotb.log.info("PRBS-%d: lock dropped at word %d, err %d at the drop, %d after the relock",
                        order, k, err_drop, m.err)
        dut.clear.value = 1
        await FallingEdge(dut.clk)
        dut.clear.value = 0
        c.m.clear()
        got = (int(dut.lock_lost.value), int(dut.locked.value))
        if got != (0, 0):
            bu.fail("lost-clear", f"PRBS-{order}: clear left lock_lost/locked = {got}")
        for w in ws[:80]:
            m = await c.word(w)
        await c.flush()
        if (m.locked, m.lock_lost) != (True, False):
            bu.fail("lost-reclear", f"PRBS-{order}: after clear and relock locked={m.locked} "
                                    f"lock_lost={m.lock_lost}")


@cocotb.test()
async def clear_and_saturation(dut):
    await setup(dut, 0)
    c = Drv(dut, 7)
    for w in stream(7, 40):
        await c.word(w)
    await c.flush()
    # the counters are split registers with registered carries: set them all
    dut.el.value, dut.eh.value, dut.pe.value, dut.pend.value = 0x18, (1 << 27) - 1, 0x7, 0
    dut.bit_cnt.value, dut.pb.value = 0xFFFFFFF8, 0x7
    c.m.err = c.m.bits = 0xFFFFFFF8
    # continue the stream from the model state, one flipped bit in every word
    for w in stream(7, 50)[40:]:   # 8 errors to saturate from ...F8 (+1 per word), 10 words
        await c.word(w ^ 1)
    await c.flush()
    got = (int(dut.err_cnt.value), int(dut.bit_cnt.value))
    if got != (0xFFFFFFFF, 0xFFFFFFFF):
        bu.fail("saturate", f"err/bits {got[0]:#x}/{got[1]:#x}, want both 0xffffffff")
    dut.clear.value = 1
    dut.en.value = 1
    await FallingEdge(dut.clk)
    dut.clear.value = 0
    c.m.clear()
    got = (int(dut.err_cnt.value), int(dut.bit_cnt.value), int(dut.locked.value),
           int(dut.lock_lost.value))
    if got != (0, 0, 0, 0):
        bu.fail("clear", f"clear left err/bits/locked/lock_lost = {got}")
