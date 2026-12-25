"""serdes_eye_mon behind serdes_prbs_gen -> serdes_prbs_chk (eye_lock_top).

A point is flagged invalid when the checker loses lock on a counted word. The
checker drops `locked` one clock after the word that loses it, so a loss on
the last counted word reaches the eye monitor one clock after its last look.

Standalone: needs cocotb, the three RTL files and eye_lock_top.v. Inputs are
driven at a falling edge and registered outputs are read at the next one. A
clock k is the k-th rising edge after the one that takes `start`.
"""
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge

DWELL = 32                                # eye_lock_top: dwell
SETTLE = 16                               # serdes_eye_mon SETTLE
PIPE = 4                                  # serdes_prbs_chk: rx_word -> word_valid, in clocks
FIRST = SETTLE + 1 - PIPE                 # injection clock that reaches the first counted word
LAST = SETTLE + DWELL - PIPE              # ... and the last counted word


async def start(dut, reset_cycles=4):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    for n in ("start", "invert"):
        getattr(dut, n).value = 0
    dut.rst_n.value = 0
    for _ in range(reset_cycles):
        await FallingEdge(dut.clk)
    dut.rst_n.value = 1


async def point(dut, invert_at):
    """One measurement with the word on the line inverted in clock `invert_at`
    (0: none), after the checker has locked. Returns (invalid, err_cnt,
    bit_cnt, the clock `done` rose, `chk_locked` read with `done`)."""
    while not int(dut.chk_locked.value):
        await FallingEdge(dut.clk)
    dut.invert.value = 0
    dut.start.value = 1
    await FallingEdge(dut.clk)                  # clock 0 takes start
    dut.start.value = 0
    done_at = None
    for c in range(1, 200):
        dut.invert.value = int(c == invert_at)
        await FallingEdge(dut.clk)              # clock c has just risen
        if int(dut.done.value):
            done_at = c
            break
    dut.invert.value = 0
    assert done_at is not None, "done never rose"
    return (int(dut.invalid.value), int(dut.err_cnt.value), int(dut.bit_cnt.value),
            done_at, int(dut.chk_locked.value))


@cocotb.test()
async def no_error_point_is_valid(dut):
    await start(dut)
    inv, err, bits, done_at, locked = await point(dut, 0)
    assert (inv, err, bits) == (0, 0, 16 * DWELL), (inv, err, bits)


@cocotb.test()
async def loss_before_the_last_word_is_invalid(dut):
    await start(dut)
    inv, err, bits, done_at, locked = await point(dut, LAST - 1)
    assert (inv, err, bits) == (1, 16, 16 * DWELL), (inv, err, bits)


@cocotb.test()
async def loss_on_the_last_counted_word_is_invalid(dut):
    await start(dut)
    inv, err, bits, done_at, locked = await point(dut, LAST)
    assert (inv, err, bits) == (1, 16, 16 * DWELL), (inv, err, bits, done_at, locked)


@cocotb.test()
async def loss_after_the_dwell_is_valid(dut):
    await start(dut)
    inv, err, bits, done_at, locked = await point(dut, LAST + 1)
    assert (inv, err, bits) == (0, 0, 16 * DWELL), (inv, err, bits, done_at, locked)


@cocotb.test()
async def sweep_table(dut):
    """Log one row per injection clock and check the end of the dwell."""
    await start(dut)
    rows = {}
    for at in range(FIRST - 6, LAST + 5):
        inv, err, bits, done_at, locked = await point(dut, at)
        rows[at] = (inv, err, bits)
        cocotb.log.info("inject %2d: done@%2d invalid=%d err=%2d bits=%3d locked@done=%d",
                        at, done_at, inv, err, bits, locked)
    for at in (LAST - 1, LAST):
        assert rows[at][0] == 1, f"inject {at}: lock lost on a counted word, invalid clear"
    for at in range(LAST + 1, LAST + 5):
        assert rows[at][0:3] == (0, 0, 16 * DWELL), f"inject {at}: {rows[at]}"
