"""Time-domain behavioural bang-bang CDR (DR-002 step d), word-rate (625 MHz).

The loop filter IS rtl/tests/serdes_ref.CdrFilter (bit-exact against rtl/serdes_cdr_filter.v) built with
KP/KI/FMAX/FRAC/DECIM parsed from the RTL (the DR-011 second-order loop); the loop delay is DR-007's digital
value plus its ASSUMED analog value.
Data is the real PRBS-31 sequence (serdes_ref.prbs_bits). Phase unit: 1 LSB = 1/8192 UI.
SIMULATED, never measured. The PD decision noise and the analog delay are UNFITTED assumptions.
"""
import functools
import math
import sys

import numpy as np

from loop_inputs import HALF_UI, PPM_LSB, REPO, UI, UI_PER_WORD, dr007_delays, rtl_loop_params

sys.path.insert(0, str(REPO / "rtl/tests"))
import serdes_ref  # noqa: E402

WORD_S = 1.6e-9                    # 625 MHz word clock


@functools.lru_cache(maxsize=4)
def transitions(n_words):
    """Transitions per 16-bit word of the PRBS-31 line sequence (previous word's last bit included)."""
    bits = np.array(serdes_ref.prbs_bits(31, 16 * n_words + 1), dtype=np.int8)
    return (bits[1:] != bits[:-1]).reshape(n_words, 16).sum(axis=1)


class ArchFilter(serdes_ref.CdrFilter):
    """MODEL-ONLY loop filter for the DR-011 gear-shift what-if (not the RTL): the reference
    filter's arithmetic with acquisition gains for the first `gear[2]` words, then kp/ki.
    gear = (kp_acq, ki_acq, words). frac / decim are the reference filter's own parameters."""

    def __init__(self, kp, ki, fmax, phase_init, frac, decim, gear=None):
        super().__init__(kp, ki, fmax, phase_init, frac, decim)
        self.gear, self.n = gear, 0

    def update(self, corr):
        kp, ki = self.kp, self.ki
        if self.gear is not None and self.n < self.gear[2]:
            self.kp, self.ki = self.gear[0], self.gear[1]
        super().update(corr)
        self.kp, self.ki = kp, ki
        self.n += 1


def make_filter(kp=None, ki=None, fmax=None, frac=None, decim=None, gear=None):
    """The loop filter of a run: rtl/tests/serdes_ref.CdrFilter (bit-exact against the RTL) with the
    RTL's KP / KI / FMAX / FRAC / DECIM unless overridden. Only the gear-shift what-if needs ArchFilter."""
    p = rtl_loop_params()
    args = (p["KP"] if kp is None else kp, p["KI"] if ki is None else ki, p["FMAX"] if fmax is None else fmax,
            p["PHASE_INIT"], p["FRAC"] if frac is None else frac, p["DECIM"] if decim is None else decim)
    return ArchFilter(*args, gear=gear) if gear is not None else serdes_ref.CdrFilter(*args)


def run(n_words, ppm=0.0, sj_uipp=0.0, sj_hz=0.0, init_offset_ui=0.0, vote_noise_ui=0.02, analog_delay=None,
        fmax=None, seed=1, kp=None, ki=None, frac=None, decim=None, gear=None, vote="sum", digital_delay=None, pi_shift=7):
    """Returns e (phase error, LSB) per word. Slip = |e| >= 0.5 UI.
    kp/ki/fmax/frac/decim default to the RTL values (DR-011 second-order loop); an override is a MODEL what-if
    (the RTL is unchanged). Other model-only options: gear (ArchFilter timer gear shift), vote='sign' (majority
    of the word's PD decisions, +-1 per word), digital_delay (words, default DR-007's 7), pi_shift (PI step
    2^pi_shift LSB, default 7 = 1/64 UI)."""
    dl = dr007_delays()
    L = (dl["digital"] if digital_delay is None else digital_delay) + (dl["analog_assumed"] if analog_delay is None else analog_delay)
    D = max(L - 1, 0)
    flt = make_filter(kp, ki, fmax, frac, decim, gear)
    rng = np.random.default_rng(seed)
    nt = transitions(n_words)
    delay = [0] * D
    unw = float(flt.phase)
    theta0 = flt.phase + init_offset_ui * UI
    sj_amp = sj_uipp / 2 * UI
    e = np.empty(n_words)
    sigma = vote_noise_ui * UI
    for n in range(n_words):
        theta = theta0 + ppm * PPM_LSB * n
        if sj_amp:
            theta += sj_amp * math.sin(2 * math.pi * sj_hz * WORD_S * n)
        err = theta - (1 << pi_shift) * (int(unw) >> pi_shift)
        e[n] = err
        k = int(nt[n])
        if k == 0:
            corr = 0
        elif sigma == 0:
            corr = k if err > 0 else (-k if err < 0 else 0)
        else:
            p_late = 0.5 * math.erfc(err / sigma / math.sqrt(2))   # P(e + noise < 0)
            late = int(rng.binomial(k, p_late))
            corr = k - 2 * late
        if vote == "sign":
            corr = (corr > 0) - (corr < 0)
        delay.append(corr)
        u = delay.pop(0)
        old = flt.phase
        flt.update(u)
        unw += ((flt.phase - old + 8192) % 16384) - 8192
    return e


def slips(e, start):
    return int(np.count_nonzero(np.abs(e[start:]) >= HALF_UI))
