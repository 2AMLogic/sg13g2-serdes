"""Statistical-eye core and fit inputs for the link benches (DR-002 step c).

Everything here is SIMULATED / EXTRAPOLATED. Nothing is measured. numpy plus a
pinned scipy (bench_install in layout/toolchain.json): scipy.special.erfc below
is the compiled path; the math.erfc fallback is kept so the bench still runs on
a bare host, but it is a per-element Python loop, ~5x slower on the r8 hot path
-- a degraded fallback, not an equivalent option (issue #170).

Chain (DR-002): transistor-level record -> behavioural model -> statistical eye
over the R14 channel -> dual-Dirac tail extrapolation.
  * channel   : spec/channel/channel_model.py (R14), zero-dispersion phase (pure delay,
                so the pulse is symmetric about its peak: pessimistic precursor ISI).
  * CTLE      : per-corner piecewise-linear |H| fitted to the ctle_ac record's
                gain at 0.1 / 2.5 / 5 GHz; -20 dB/dec beyond 5 GHz (UNFITTED).
  * sampler   : R8 requires a latch mismatch record with matched prior-state conditioning and
                passing reversed-order controls (#457). R8 reports any withdrawal reason.
                With no record or a withdrawn fit, the fallback is an UNFITTED 5 mV assumption.
                Sampler noise has no record.

Both link benches (link_bench.py and link_sensitivity.py) compose their figures from the
primitives here, so the compositions and grading rules they share -- the per-corner eye
(corner_eye), the R11 lock rule (lock_word) and the R12 SJ mask (r12_mask) -- have exactly one
definition, in this file. A bench that re-states one of them puts a graded value in two places.
"""
import hashlib
import importlib.util
import json
import math
import pathlib
import sys

import numpy as np

import loop_inputs

try:
    from scipy.special import erfc as _erfc
except ImportError:  # pragma: no cover
    _erfc = np.frompyfunc(math.erfc, 1, 1)

REPO = pathlib.Path(__file__).resolve().parents[2]
M = 64                      # samples per UI of the pulse response
NUI = 256                   # pulse record length, UI
KCUR = 24                   # cursors each side

ASSUMPTIONS = {             # UNFITTED: no transistor-level record exists for these
    "sigma_noise_mv": 2.0,  # sampler input-referred rms noise, differential, at the latch input
    "sigma_offset_mv": 5.0, # sampler input-referred offset, 1 sigma -- used while no usable latch
                            # offset record exists (sampler_offset() below returns None)
    "rj_ui": 0.02,          # random jitter, rms
    "dj_uipp": 0.0625,      # dual-Dirac deterministic jitter, pk-pk
}


def qfun(x):
    return 0.5 * np.asarray(_erfc(np.asarray(x, dtype=float) / math.sqrt(2.0)), dtype=float)


def qinv(p):
    """Inverse Q for scalar p in (0, 0.5], by bisection."""
    lo, hi = 0.0, 40.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if 0.5 * math.erfc(mid / math.sqrt(2.0)) > p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, REPO / path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


channel_model = load_module("spec/channel/channel_model.py", "channel_model")
serdes_ref = load_module("rtl/tests/serdes_ref.py", "serdes_ref")


# ---- inputs read from the repo, never re-typed -------------------------------------------
# The parsers live in loop_inputs.py so scripts/cdr-loop-analysis.py can read the same
# values without importing the eye model (issue #154). Re-exported here: the benches and
# cdrmodel.py keep calling lc.rtl_loop_params() / lc.dr007_delays().
rtl_loop_params = loop_inputs.rtl_loop_params
dr007_delays = loop_inputs.dr007_delays


CTLE_NETLIST = "design/rx/netlists/ctle.spice"


def latest_rx_record():
    recs = sorted(p for p in (REPO / "sim/rx/records").iterdir() if (p / "ctle_ac.report.json").exists())
    if not recs:
        raise SystemExit("linkcore: no sim/rx/records/*/ctle_ac.report.json")
    return recs[-1]


def ctle_fits(record=None):
    """{corner_id: {code: (g0.1, g2.5, g5) dB}} from the ctle_ac record, plus the record id.

    A record is bound to the CTLE it measured: the netlist hash in its report must equal the
    committed netlist's, so a stale record stops the bench instead of describing another circuit."""
    rec = pathlib.Path(record) if record else latest_rx_record()
    rep = json.loads((rec / "ctle_ac.report.json").read_text())
    closure = rep.get("environment", {}).get("netlist_closure", [])
    measured = next((e.get("sha256") for e in closure if e.get("path") == CTLE_NETLIST), None)
    have = hashlib.sha256((REPO / CTLE_NETLIST).read_bytes()).hexdigest()
    if measured != have:
        raise SystemExit(
            f"linkcore: the CTLE record {rec.name} is stale: it was measured on {CTLE_NETLIST} sha256 "
            f"{measured}, but the committed CTLE is {have}. Re-run sim/rx/run_sizing.sh.")
    fits = {}
    for c in rep["corners"]:
        if c.get("status") != "pass":
            continue
        v = {m["name"]: m["value"] for m in c["measurements"] if m["value"] is not None}
        fits[c["corner_id"]] = {k: (v[f"ctle_c{k}_g0p1g_db"], v[f"ctle_c{k}_g2p5g_db"], v[f"ctle_c{k}_g5g_db"])
                                for k in range(8)}
    return fits, rec.name


# ---- sampler offset: optional qualified latch mismatch record (issue #457) ----
LATCH_NETLIST = "design/rx/netlists/latch_cml.spice"
OFFSET_SUMMARY = "sim/rx/records/*-latch-offset/offset-summary.json"


def latest_offset_record():
    """Path of the newest latch offset record's offset-summary.json, or None if absent."""
    recs = sorted(REPO.glob(OFFSET_SUMMARY))
    return recs[-1] if recs else None


def sampler_offset(record=None):
    """The latch input-offset record (issue #457) as a dict, else None when absent or withdrawn and
    the offset stays an UNFITTED ASSUMPTION. A record is bound to the latch it measured: its
    latch_netlist_sha256 must equal the committed latch netlist, and a stale record stops the
    bench instead of silently feeding an offset measured on another latch."""
    path = pathlib.Path(record) if record else latest_offset_record()
    if path is None:
        return None
    try:
        rec = json.loads(path.read_text())
    except (OSError, ValueError) as exc:
        raise SystemExit(f"linkcore: cannot read latch offset record {path}: {exc}") from exc
    if not isinstance(rec, dict):
        raise SystemExit(f"linkcore: unqualified latch offset record {path}")
    if rec.get("latch_netlist") != LATCH_NETLIST:
        raise SystemExit(f"linkcore: {path} does not identify the canonical latch {LATCH_NETLIST}")
    have = hashlib.sha256((REPO / LATCH_NETLIST).read_bytes()).hexdigest()
    if rec.get("latch_netlist_sha256") != have:
        raise SystemExit(
            f"linkcore: the latch offset record {path.name} in {path.parent.name} is stale: it was "
            f"measured on {rec['latch_netlist']} sha256 {rec.get('latch_netlist_sha256')}, but the committed "
            f"latch is {have}. Re-run sim/rx/run_sizing.sh offset; the sampler offset would not describe this latch.")
    if "withdrawal" in rec:
        withdrawal = rec["withdrawal"]
        reason = withdrawal.get("reason") if isinstance(withdrawal, dict) else None
        if not isinstance(reason, str) or not reason.strip():
            raise SystemExit(f"linkcore: unqualified latch offset record {path}: missing withdrawal reason")
        print(f"R8 rejected withdrawn latch offset record {path.parent.name}: {reason}")
        return None
    controls = rec.get("controls", {})
    checks = ("negative", "known_answer", "independence", "order_mismatch", "order_nominal")
    if (rec.get("schema") != 5 or rec.get("qualified") is not True
            or rec.get("diagnostics") != [] or not rec.get("link") or not isinstance(controls, dict)
            or not all(isinstance(controls.get(k), dict) and controls[k].get("ok") is True for k in checks)):
        raise SystemExit(f"linkcore: unqualified latch offset record {path}. See its record.md diagnostics.")
    rec["record_id"] = path.parent.name
    rec["path"] = str(path.relative_to(REPO)) if path.is_relative_to(REPO) else str(path)
    return rec


def offset_corner(offset, cid):
    """(mean, sigma) in mV that R8 corner `cid` draws its sampler offset from, by the record's
    stated rule: a measured corner uses its own pooled trip-point population, any other corner
    takes the measured corner with the largest pooled sigma."""
    link = offset["link"]
    c = offset["corners"].get(cid) or offset["corners"][link["default_corner"]]
    return c["pooled_mv"]["mean"], c["pooled_mv"]["sigma"]


def edge_corners(fits):
    """PVT-edge: both slow/fast HBT corners at the low-V/hot and high-V/cold extremes."""
    want = [(p, v, t) for p in ("hbt_bcs", "hbt_wcs") for (v, t) in ((1.08, 125), (1.32, -40))]
    out = []
    for cid in fits:
        p, v, t = cid.split("/")
        if (p, float(v[:-1]), int(t[:-1])) in want:
            out.append(cid)
    return out


# ---- pulse response ----------------------------------------------------------------------
def ctle_gain_db(f_ghz, pts):
    lf = np.log10(np.maximum(f_ghz, 1e-3))
    xs = np.log10([0.1, 2.5, 5.0])
    g = np.interp(lf, xs, pts)
    hi = f_ghz > 5.0
    g = np.where(hi, pts[2] - 20.0 * np.log10(np.maximum(f_ghz, 5.0) / 5.0), g)
    return g


def pulse_response(channel, rate_gbps, ctle_pts):
    """Single-bit response of TX (rect, 1 UI, unit level) -> channel -> CTLE. Returns (p, centre index)."""
    ui_ns = 1.0 / rate_gbps
    n = M * NUI
    dt = ui_ns / M
    rect = np.zeros(n)
    rect[:M] = 1.0
    f = np.fft.rfftfreq(n, dt)                       # GHz
    gain_db = -channel_model.il_db(channel, f, np.sqrt) + (ctle_gain_db(f, ctle_pts) if ctle_pts is not None else 0.0)
    p = np.fft.irfft(np.fft.rfft(rect) * 10 ** (gain_db / 20.0), n)
    c0 = int(np.argmax(p))
    return p, c0


def isi_pmfs(p, c0, nbins=4096):
    """Per sampling phase m (tau=(m-M/2)/M UI): (h0, x, pmf) with ISI support x (unit level, V per V of
    symbol amplitude), PRBS-31 treated as independent +-1 symbols over +-KCUR cursors."""
    out = []
    for m in range(M):
        base = c0 + m - M // 2
        h = np.array([p[(base + k * M) % len(p)] for k in range(-KCUR, KCUR + 1)])
        h0 = h[KCUR]
        isi = np.abs(np.delete(h, KCUR))
        vmax = float(isi.sum()) + 1e-12
        half = nbins // 2 - 4
        dv = vmax / half
        pmf = np.zeros(nbins)
        pmf[nbins // 2] = 1.0
        for b in isi:
            s = b / dv
            if s < 1e-3:
                continue
            i, fr = int(s), s - int(s)
            pmf = 0.5 * ((1 - fr) * np.roll(pmf, i) + fr * np.roll(pmf, i + 1)
                         + (1 - fr) * np.roll(pmf, -i) + fr * np.roll(pmf, -i - 1))
        keep = pmf > 1e-18
        out.append((h0, (np.nonzero(keep)[0] - nbins // 2) * dv, pmf[keep] / pmf[keep].sum()))
    return out


def ber_phase(pm, amp_v, sigma_v, offset_v):
    """BER at one sampling phase for symbol amplitude amp_v (V, i.e. Vppd/2 at the pad), noise sigma_v and
    sampler offset offset_v, both at the latch input. ISI taken from pmf pm = (h0, x, pmf)."""
    h0, x, w = pm
    v = amp_v * (h0 + x)
    return 0.5 * float(np.dot(w, qfun((v - offset_v) / sigma_v) + qfun((v + offset_v) / sigma_v)))


def jitter_kernel(rj_ui, dj_uipp):
    """Dual-Dirac (+-dj/2) x Gaussian rj on the 1/M UI grid: {grid shift: weight}."""
    g = 1.0 / M
    if rj_ui < 0.5 * g:
        raise SystemExit(f"linkcore: rj {rj_ui} UI is below the {g / 2:.4f} UI grid resolution")
    half = int(round(dj_uipp / 2 / g))
    k = np.arange(-int(8 * rj_ui / g) - 1, int(8 * rj_ui / g) + 2)
    w = np.exp(-0.5 * ((k * g) / rj_ui) ** 2)
    w /= w.sum()
    ker = {}
    for s in (-half, half):
        for ki, wi in zip(k, w):
            ker[s + int(ki)] = ker.get(s + int(ki), 0.0) + 0.5 * wi
    return ker


def bathtub(pmfs, amp_v, sigma_v, offset_v, kernel):
    """BER vs sampling phase (index m on the 1/M UI grid), jitter-convolved. Returns array length M."""
    b0 = np.array([ber_phase(pm, amp_v, sigma_v, offset_v) for pm in pmfs])
    out = np.zeros(M)
    for s, wi in kernel.items():
        out += wi * np.roll(b0, -s)          # sample phase m+s sees BER0 at m+s
    return out


def wall_extrapolate(tau, ber, target=1e-12, lo=1e-9, hi=1e-4):
    """Dual-Dirac Q-scale fit of each bathtub wall (DR-002 step 4). tau in UI (ascending, one UI centred on
    the best phase). Returns dict(width, tl, tr, residual, fit_range, ok, reason)."""
    i0 = int(np.argmin(ber))
    res = {"ok": False, "fit_range": f"BER {lo:.0e}..{hi:.0e}", "floor": float(ber[i0])}
    if ber[i0] > lo:
        res["reason"] = f"bathtub floor {ber[i0]:.2e} never reaches {lo:.0e}: no data to extrapolate from"
        return res
    fits = []
    for side in (-1, 1):
        idx = [i for i in (range(i0, -1, -1) if side < 0 else range(i0, len(ber))) if lo <= ber[i] <= hi]
        if len(idx) < 3:
            res["reason"] = f"{'left' if side < 0 else 'right'} wall has {len(idx)} points in the fit range (need 3)"
            return res
        q = np.array([qinv(float(ber[i])) for i in idx])
        t = tau[idx]
        a, b = np.polyfit(t, q, 1)
        if a * side >= 0:
            res["reason"] = "wall slope has the wrong sign"
            return res
        fits.append((a, b, float(np.sqrt(np.mean((np.polyval([a, b], t) - q) ** 2)))))
    q12 = qinv(target)
    tl, tr = (q12 - fits[0][1]) / fits[0][0], (q12 - fits[1][1]) / fits[1][0]
    res.update(ok=True, tl=tl, tr=tr, width=tr - tl, residual=max(f[2] for f in fits))
    return res


def amp_extrapolate(amps, bers, target=1e-12, lo=1e-9, hi=1e-4):
    """Q-scale fit of BER vs amplitude (mV) at the best phase. Returns (amp at target or None, reason, residual)."""
    idx = [i for i, b in enumerate(bers) if lo <= b <= hi]
    if len(idx) < 3:
        return None, f"only {len(idx)} amplitude points with BER in {lo:.0e}..{hi:.0e} (need 3)", None
    q = np.array([qinv(float(bers[i])) for i in idx])
    a, b = np.polyfit(np.asarray(amps)[idx], q, 1)
    if a <= 0:
        return None, "Q does not grow with amplitude", None
    return (qinv(target) - b) / a, "", float(np.sqrt(np.mean((np.polyval([a, b], np.asarray(amps)[idx]) - q) ** 2)))


# ---- compositions and rules shared by the link benches -----------------------------------
def eye_kernel(rj_ui, dj_uipp, extra_rj_ui=0.0):
    """Jitter kernel for the statistical eye. extra_rj_ui (the recovered clock's rms error) enters in
    quadrature with the sampler's own random jitter -- the one place that convention is written down;
    link_bench r15 and the sensitivity sweep both fold the CDR in this way."""
    return jitter_kernel(float(np.hypot(rj_ui, extra_rj_ui)), dj_uipp)


def corner_eye(pmfs, amp_v, sigma_v, offset_v, kernel):
    """One corner's jitter-convolved bathtub plus its dual-Dirac wall extrapolation: the two-step
    composition every graded eye figure in this repo comes from. The best phase is rolled to the centre
    of the UI first, so tau is the one UI centred on it (wall_extrapolate's contract).
    Returns (ber over the 1/M UI phase grid, wall_extrapolate dict)."""
    ber = bathtub(pmfs, amp_v, sigma_v, offset_v, kernel)
    order = np.roll(np.arange(M), M // 2 - int(np.argmin(ber)))        # centre the best phase
    tau = (np.arange(M) - M // 2) / M
    return ber, wall_extrapolate(tau, ber[order])


# ---- R11 lock rule: one definition (link_bench r11 grades it, link_sensitivity reports it) ----
LOCK_AVG_WORDS = 64        # moving-average window of the lock rule, words
LOCK_THRESH_UI = 0.05      # the averaged |phase error| must stay inside this band to the end of the run


def lock_word(e_ui):
    """Word at which the loop counts as locked: the last word whose LOCK_AVG_WORDS-word mean error is
    still outside +-LOCK_THRESH_UI, plus half a window (mode='same' puts the average at its window's
    centre, and the half window at each end is unusable); 0 if the band is never left.
    e_ui is the per-word phase error in UI."""
    half = LOCK_AVG_WORDS // 2
    m = np.convolve(e_ui, np.ones(LOCK_AVG_WORDS) / LOCK_AVG_WORDS, mode="same")
    out = np.nonzero(np.abs(m[half:-half]) >= LOCK_THRESH_UI)[0]
    return int(out[-1]) + half + 1 if len(out) else 0


def lock_limit(n_words):
    """R11's pass limit: the loop must be locked within the first half of the run."""
    return n_words // 2


# ---- R12 sinusoidal-jitter mask ----------------------------------------------------------
def r12_mask(f_hz):
    """Proposed R12 SJ tolerance mask, UIpp: a 1.5 UIpp.MHz slope down to a 0.15 UIpp floor. The single
    source of truth for a ratified grading value -- link_bench r12 grades tolerance against it and
    link_sensitivity's slew table is ratioed to it, so neither may re-state the amplitudes."""
    return max(0.15, 1.5e6 / f_hz)


def label_fit(rec_id, extra=""):
    return f"simulated (behavioural, fitted to sim/rx/records/{rec_id}/ctle_ac){extra}"
