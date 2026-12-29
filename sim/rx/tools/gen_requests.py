#!/usr/bin/env python3
"""Generate the sim/rx bench bodies and `klt sim` request files.

    python3 -I sim/rx/tools/gen_requests.py            # write sim/rx/*.sp, *.request.json
    python3 -I sim/rx/tools/gen_requests.py --stage-offset OUTDIR   # snapshot verified fleet inputs
    python3 -I sim/rx/tools/gen_requests.py --debug OUTDIR
        # one-unit (typ, 27 C, 1.2 V) variants of every request for a quick
        # local check; never the grid, never a recorded result

Node-stress measurements are derived from the exported netlists in
design/rx/netlists/, so they follow the schematics: max collector voltage,
max Vce (against BVCEO 1.4 V, issue #242) and max reverse Vbe of every HBT.
Everything measured here is sizing evidence, not a spec result.
"""
import hashlib
import json
import os
from pathlib import Path
import re
from shutil import copyfile
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.join(HERE, "..")
NET = os.path.join(SIM, "..", "..", "design", "rx", "netlists")

sys.path.insert(0, os.path.join(SIM, "..", "tools"))
sys.path.insert(0, os.path.join(SIM, "..", "..", "layout", "analog"))
from gen_common import inline, ngspice_request, write_pair, write_request  # noqa: E402
from hbt_corners import CAP_LIB, DIO_LIB, HBT_LIB, SUPPLY_V, TEMPERATURE_C, corner_axes  # noqa: E402
from mos_corners import MOS_LIB, OSDI, RES_LIB, mos_processes  # noqa: E402
from rx_resistors import physical_resistor  # noqa: E402

VC_MAX = 1.32   # DR-003: no HBT collector node above this
VCE_MAX = 1.4   # DR-003: npn13G2 open-base BVCEO (target-spec HBT breakdown table), hard limit (issues #242, #256)
VBE_REV = 1.0   # DR-003: no reverse Vbe above this

# Differential input amplitudes of the ctle_tran bench (issue #256), as the
# single-ended half-swing A of each source about vcm: each side swings +-A, so
# the differential peak-to-peak swing is 4*A (mVppd). The spec declares no
# MAXIMUM RX input swing -- R8 gives only the minimum sensitivity -- so both
# levels are bench bounds named here and restated in the record, not spec
# limits:
# - lo: 50 mVppd -- R8 nominal RX input sensitivity (spec/target-spec.md R8),
#   the smallest swing the RX must resolve, so the stress floor.
# - hi: 800 mVppd -- R4 stretch TX output swing (the R4 maximum), taken as the
#   pad amplitude at zero channel loss: the committed channel model
#   (spec/channel/) has S11 = S22 = 0 and IL(f) -> 0 dB as f -> 0, so the
#   largest pad amplitude it admits is the TX swing itself.
CTLE_TRAN_SENS_V = 0.0125
CTLE_TRAN_MAX_V = 0.2


def parse_subckt(cell):
    """(ports, [(name, c, b, e)]) of the exported cell netlist."""
    ports, qs, inside = None, [], False
    for line in open(os.path.join(NET, cell + ".spice")):
        t = line.split()
        if not t or line.startswith("*"):
            continue
        if t[0] == ".subckt" and t[1] == cell:
            ports, inside = t[2:], True
        elif t[0] == ".ends":
            inside = False
        elif inside and t[0].startswith("XQ") or inside and t[0].startswith("XS"):
            if "npn13G2" in t:
                qs.append((t[0][1:], t[1], t[2], t[3]))
    return ports, qs


def stress_meas(inst, cell, portmap, prefix, kind, vce=True, vce_first=False):
    """`.meas` cards for max collector V, max Vce and max reverse Vbe of every HBT.

    kind "dc": operating-point value via a two-point dummy sweep (`at=0`);
    kind "tran": maximum over the run. Plain `spice` cards, because the fleet
    runner's `expr` support is not usable (see sim/rx/README.md). Unless
    `vce=False`, a third card per HBT, max Vce (DR-003/BVCEO), through another
    B source (issues #242, #256). `vce_first` only orders that card before
    `_vbe_rev_max`, as the ctle_tran request has it.
    """
    ports, qs = parse_subckt(cell)

    def node(n):
        if n in ("0", "vss"):
            return "0"
        if n in portmap:
            return portmap[n]
        return "%s.%s" % (inst.lower(), n)

    # ngspice limits par() to 99 calls per deck, so differences go through a
    # B source and the .meas reads that node (also keeps tran and dc alike).
    lines, out = [], []
    for q, c, b, e in qs:
        base = "%s_%s_%s" % (prefix, inst.lower(), q.lower())
        vbe = base + "_vbe_node"
        lines.append("B%s %s 0 V=v(%s)-v(%s)" % (vbe, vbe, node(e), node(b)))
        cards = [("_vc_max", "v(%s)" % node(c), VC_MAX)]
        if vce:
            vce_node = base + "_vce_node"
            lines.append("B%s %s 0 V=v(%s)-v(%s)" % (vce_node, vce_node, node(c), node(e)))
            vce_card = ("_vce_max", "v(%s)" % vce_node, VCE_MAX)
            vbe_card = ("_vbe_rev_max", "v(%s)" % vbe, VBE_REV)
            # Card order is kept per bench so every already-committed request
            # (and the record generated from it) stays byte-identical:
            # ctle_tran (issue #256) lists vce before vbe_rev, the others after.
            cards += [vce_card, vbe_card] if vce_first else [vbe_card, vce_card]
        else:
            cards.append(("_vbe_rev_max", "v(%s)" % vbe, VBE_REV))
        for suffix, sig, lim in cards:
            name = base + suffix
            if kind == "dc":
                card = ".meas dc %s find %s at=0" % (name, sig)
            else:
                card = ".meas tran %s max %s" % (name, sig)
            out.append({"name": name, "unit": "V", "spice": card, "limits": {"max": lim}})
    return lines, out


def request(netlist, analysis, measurements, corners, extra_options=None, lib=HBT_LIB):
    opts = dict(extra_options or {})
    return ngspice_request(netlist, lib, corners, analysis, measurements,
                           opts.pop("timeout_s", 120), **opts)


# ---------------------------------------------------------------- CTLE bench
def ctle_body():
    L = ["* CTLE sizing bench (issue #22): 8 copies of ctle, one per peaking code,",
         "* driven by the same ideal differential source. Sizing evidence, not a spec result.",
         "* vcm and the control levels track the supply (vcm = 0.7917 vdd; control",
         "* high = vdd, low = vdd - 0.25 V). Output load is a 80 fF placeholder per side",
         "* (stand-in for the four latch inputs; replaced by extraction in #24/#28).",
         ".include ../../design/rx/netlists/ctle.spice",
         "Vdd vdd 0 1.2",
         "Bvcm vcm 0 V=0.7917*v(vdd)",
         "Vip inp vcm dc 0 ac 0.5",
         "Vin inn vcm dc 0 ac -0.5"]
    for c in range(8):
        for k in range(3):
            bit = (c >> k) & 1
            hi, lo = "v(vdd)", "v(vdd)-0.25"
            L.append("Bk%d_%d c%dk%d 0 V=%s" % (c, k, c, k, hi if bit else lo))
            L.append("Bk%d_%db c%dk%db 0 V=%s" % (c, k, c, k, lo if bit else hi))
        L.append("Xd%d inp inn vcm vdd 0 c%dk0 c%dk0b c%dk1 c%dk1b c%dk2 c%dk2b op%d on%d ctle"
                 % (c, c, c, c, c, c, c, c, c))
        L.append("Clp%d op%d 0 80f" % (c, c))
        L.append("Cln%d on%d 0 80f" % (c, c))
        L.append("Bd%d dif%d 0 V=v(op%d)-v(on%d)" % (c, c, c, c))
    return "\n".join(L) + "\n"


def ctle_ac_meas():
    """Gains at 0.1, 2.5 and 5 GHz per code. Peaking (5 GHz minus 0.1 GHz) and
    the R10 comparison are formed in sim/rx/tools/make_record.py."""
    m = []
    for c in range(8):
        for tag, f in (("g0p1g", "1e8"), ("g2p5g", "2.5e9"), ("g5g", "5e9")):
            n = "ctle_c%d_%s_db" % (c, tag)
            m.append({"name": n, "unit": "dB",
                      "spice": ".meas ac %s find vdb(dif%d) at=%s" % (n, c, f)})
    return m


def ctle_op_body(extra=()):
    # same circuit; operating point read through a two-point dummy dc sweep
    return ctle_body().replace("Vip inp vcm dc 0 ac 0.5", "Vip inp vcm dc 0").replace(
        "Vin inn vcm dc 0 ac -0.5", "Vin inn vcm dc 0") + "Vdmy dmy 0 0\nRdmy dmy 0 1k\n" + "".join(l + "\n" for l in extra)


def ctle_op_meas():
    m, lines = [], []
    for c in range(8):
        pm = {"inp": "inp", "inn": "inn", "vcm": "vcm", "vdd": "vdd", "outp": "op%d" % c,
              "outn": "on%d" % c}
        for k in range(3):
            pm["c%d" % k] = "c%dk%d" % (c, k)
            pm["c%db" % k] = "c%dk%db" % (c, k)
        l_, m_ = stress_meas("Xd%d" % c, "ctle", pm, "ctle_c%d" % c, "dc")
        lines += l_
        m += m_
        m.append({"name": "ctle_c%d_outcm" % c, "unit": "V",
                  "spice": ".meas dc ctle_c%d_outcm find v(ocm%d) at=0" % (c, c)})
        lines.append("Bocm%d ocm%d 0 V=(v(op%d)+v(on%d))/2" % (c, c, c, c))
    return lines, m


def _tran_pwl(amp, sign):
    """PWL text for one source of the ctle_tran bench: +-`amp` about vcm,
    `sign` = +1 for the p side, -1 for the n side (the pair is complementary).
    Both polarities of the long run are exercised, so every device of the
    symmetric pair sees its settled worst-case collector level:
      0-2 ns      settled at -amp (the .op state)
      2-3 ns      5 cycles of 5 GHz alternation (200 ps, 20 ps edges), first
                  edge -amp -> +amp
      3-6 ns      held at +amp (3 ns > 8*tau of the 300 ps Rca*Cca feed-forward,
                  so hpp/hpn settle back to vcm)
      6-7 ns      5 cycles of 5 GHz alternation, first edge +amp -> -amp
      7-7.1 ns    held at +amp
    """
    E, P = 20e-12, 200e-12   # edge time, period
    pts = [(0.0, -amp)]

    def alt(t0, lvl):
        for i in range(5):
            t = t0 + i * P
            pts.extend([(t, lvl), (t + E, -lvl), (t + P / 2, -lvl), (t + P / 2 + E, lvl)])
        return t0 + 5 * P

    t = alt(2e-9, -amp)            # ends at -amp
    pts.extend([(t, -amp), (t + E, amp)])   # then held at +amp until alt() at 6 ns
    alt(6e-9, amp)                 # ends at +amp
    pts.append((7.1e-9, amp))
    return "pwl(" + " ".join("%.4gn %g" % (a * 1e9, sign * b) for a, b in pts) + ")"


def ctle_tran_body(extra=()):
    """16 copies of ctle (codes 0-7 at each of two differential input levels)
    driven by ideal differential PWL sources that exercise BOTH polarities of
    the settled long run (see _tran_pwl): the ctle input network is a
    symmetric pair with AC-coupled feed-forward paths, so a single-polarity
    long run under-stresses one half of it."""
    L = ["* CTLE transient node-stress bench (issue #256): ctle_op's stress cards",
         "* are quiescent (Vip/Vin at dc 0); this bench drives a real differential",
         "* swing so the R3 per-device table gets transient peaks. 16 copies of",
         "* ctle: codes 0-7 at each of two input levels (lo/hi below), same ideal",
         "* source, same placeholder 80 fF load as ctle_ac/ctle_op. Stimulus per",
         "* side (pwl, both polarities): 2 ns settled, 1 ns of 5 GHz alternation",
         "* (200 ps period, 20 ps edges), a 3 ns long run at the opposite polarity,",
         "* then 1 ns of 5 GHz alternation again. Sizing evidence, not a spec",
         "* result.",
         ".include ../../design/rx/netlists/ctle.spice",
         "Vdd vdd 0 1.2",
         "Bvcm vcm 0 V=0.7917*v(vdd)",
         "Vip inp vcm " + _tran_pwl(CTLE_TRAN_SENS_V, +1),
         "Vin inn vcm " + _tran_pwl(CTLE_TRAN_SENS_V, -1),
         "Vjp jnp vcm " + _tran_pwl(CTLE_TRAN_MAX_V, +1),
         "Vjn jnn vcm " + _tran_pwl(CTLE_TRAN_MAX_V, -1)]
    _ctle_copies(L, "l", "inp", "inn")
    _ctle_copies(L, "h", "jnp", "jnn")
    L += list(extra)
    return "\n".join(L) + "\n"


def _ctle_copies(L, tag, inp, inn):
    """Append the 8 peaking-code copies of ctle for one input source pair,
    with node names prefixed `tag` so the two amplitude levels of ctle_tran
    (and the ac/op benches) never collide."""
    for c in range(8):
        for k in range(3):
            bit = (c >> k) & 1
            hi, lo = "v(vdd)", "v(vdd)-0.25"
            L.append("Bk%s%d_%d %s%dk%d 0 V=%s" % (tag, c, k, tag, c, k, hi if bit else lo))
            L.append("Bk%s%d_%db %s%dk%db 0 V=%s" % (tag, c, k, tag, c, k, lo if bit else hi))
        L.append("Xd%s%d %s %s vcm vdd 0 %s%dk0 %s%dk0b %s%dk1 %s%dk1b %s%dk2 %s%dk2b op%s%d on%s%d ctle"
                 % (tag, c, inp, inn, tag, c, tag, c, tag, c, tag, c, tag, c, tag, c, tag, c, tag, c))
        L.append("Clp%s%d op%s%d 0 80f" % (tag, c, tag, c))
        L.append("Cln%s%d on%s%d 0 80f" % (tag, c, tag, c))
        L.append("Bd%s%d dif%s%d 0 V=v(op%s%d)-v(on%s%d)" % (tag, c, tag, c, tag, c, tag, c))


def ctle_tran_meas():
    """Stress cards (with Vce) per HBT per code per level, plus the
    differential output max/min per copy as nonzero-swing evidence."""
    lines, m = [], []
    for lvl, tag, inp, inn in (("lo", "l", "inp", "inn"), ("hi", "h", "jnp", "jnn")):
        for c in range(8):
            pm = {"inp": inp, "inn": inn, "vcm": "vcm", "vdd": "vdd",
                  "outp": "op%s%d" % (tag, c), "outn": "on%s%d" % (tag, c)}
            for k in range(3):
                pm["c%d" % k] = "%s%dk%d" % (tag, c, k)
                pm["c%db" % k] = "%s%dk%db" % (tag, c, k)
            l_, m_ = stress_meas("Xd%s%d" % (tag, c), "ctle", pm, "ctle_%s_c%d" % (lvl, c), "tran", vce_first=True)
            lines += l_
            m += m_
            for ext, fn in (("_dif_max_v", "max"), ("_dif_min_v", "min")):
                n = "ctle_%s_c%d%s" % (lvl, c, ext)
                m.append({"name": n, "unit": "V",
                          "spice": ".meas tran %s %s v(dif%s%d)" % (n, fn, tag, c)})
    return lines, m


# ----------------------------------------------------------- pad/term bench
# Routed RX pad metal capacitance to substrate per net (parasitics.nets[].capacitance_ff of
# padp / padn): a quasi-static extraction of the cell, which has no bondpads.
RX_PAD_EXTRACT = "layout/analog/pads/records/2026-12-11-t024451-9d0c761/extract-rx_term_pad.json"
RX_PAD_CAP_F = (("p", "26.284768"), ("n", "26.064676"))


def rx_term_pad(resistor=None):
    """The exported rx_term_pad cell with its two Cpad shunts set to the extracted pad
    capacitances and, given `resistor`, its four ideal resistors multiplied by that
    top-level parameter."""
    pad = inline(NET, "rx_term_pad")
    for leg, cap_ff in RX_PAD_CAP_F:
        pattern = rf"^(Cpad_{leg}\s+pad{leg}\s+vss\s+)\S+"
        pad, count = re.subn(pattern, rf"\g<1>{cap_ff}f", pad, flags=re.MULTILINE)
        if count != 1:
            raise ValueError(f"expected one Cpad_{leg} shunt from pad{leg} to vss")
    if resistor:
        pad, count = re.subn(r"^(R\w+\s+\S+\s+\S+\s+)(\d+)( m=1)$", rf"\g<1>'\g<2>*{resistor}'\g<3>",
                             pad, flags=re.MULTILINE)
        if count != 4:
            raise ValueError(f"expected four ideal resistors in rx_term_pad.spice, found {count}")
    return pad


def pad_body():
    # Substitute only the two schematic shunts in the R9 bench (as in the R6 pad deck).
    pad = rx_term_pad()
    L = ["* R9 termination + pad + CTLE (code 0), |Zdiff| at 0.1 and 5 GHz.",
         "* Cpad_p/n use parasitics.nets[].capacitance_ff for padp/n (metal to substrate):",
         "* " + RX_PAD_EXTRACT,
         "* RX cell without bondpads; ideal resistors, PDK clamp diodes, rail coupling omitted.",
         pad.rstrip(),
         ".include ../../design/rx/netlists/ctle.spice",
         "Vdd vdd 0 1.2",
         "Bvcm vcm 0 V=0.7917*v(vdd)",
         "Vip padp vcm dc 0 ac 0.5",
         "Vin padn vcm dc 0 ac -0.5",
         "Xpad padp padn vcm vdd 0 inp inn rx_term_pad",
         "Xc inp inn vcm vdd 0 kl klb kl klb kl klb op on ctle",
         "Bkl kl 0 V=v(vdd)-0.25",
         "Bklb klb 0 V=v(vdd)",
         "Clp op 0 80f", "Cln on 0 80f",
         "* The two shunts differ. Sense differential current as (I(Vip)-I(Vin))/2.",
         "Hip iz izn Vip 0.5", "Hin izn 0 Vin -0.5"]
    return "\n".join(L) + "\n"


def pad_meas(grade_rppd=False, probe="iz"):
    """For 1 V differential drive the probe magnitude is |Idiff| in A."""
    low_freq = {"name": "pad_idiff_0p1g_a", "unit": "A", "spice": ".meas ac pad_idiff_0p1g_a find vm(%s) at=1e8" % probe}
    if grade_rppd:
        # 90 <= |Zdiff| <= 110 ohm under a 1 V differential AC drive.
        low_freq["limits"] = {"min": 1 / 110, "max": 1 / 90}
    return [
        low_freq,
        {"name": "pad_idiff_5g_a", "unit": "A", "spice": ".meas ac pad_idiff_5g_a find vm(%s) at=5e9" % probe},
    ]


# ---------------------------------------------- rppd termination bench (#240)
# RX termination bench with the PDK's own rppd model (r3_cmc OSDI) in place of
# the ideal 50 ohm legs of design/rx/netlists/rx_term_pad.spice, run over the
# resistor corners (R9 gate G1 of #238). The tolerance figures and the p.11
# window members trace to spec/sources/rppd-tolerance-window.md. design/rx
# itself is unchanged (the termination re-point is #143). The rppd legs are a
# candidate: the assembled pad draws Rtp/Rtn and Rsp/Rsn in rsil. The series
# 4 ohm elements stay ideal here, as do the CTLE-internal resistors.
# Geometry: p.11 recommends w >= 2 um for precision resistors, and the layout
# minimums (SG13G2_os_layout_rules.pdf 6.3: 0.50 um GatPoly width and SalBlock
# length) rule out short single strips. Each r3_cmc strip has TWO metal-to-body
# contacts, each rz = rzspec/w = 35 R·um / w = 17.5 ohm (RCRPPD p.11, model
# rzspec = 35e-6), and the IHP wrapper adds 6 nm to w before the compact model
# applies its own xw = 6 nm, so the effective width is w + 0.012 um:
#   R_strip = 2*rz + rsh*l/(w + 0.012 um);  R_side = R_strip/m  (m strips in parallel).
# The contact term per side is therefore 2*rz/m (= 17.5 ohm at m=2 only; it is
# not a fixed unscaled-by-m term). First-order nominal at rsh = 260:
#   (35 + 260*0.5015/2.012)/2 = 49.90 ohm per side (not 50.000). The geometry is
# unchanged (l = 0.5015 um, m = 2 strips, l >= the 0.50 um minimum); the recorded
# AC values are the independent circuit result and stay as recorded.
RPPD_W, RPPD_L, RPPD_M = "2u", "0.5015u", 2
# Channel-only envelope at w = 2 um, pairing opposite p.11 sheet and width limits.
# The library corners leave the model's xw at 6 nm. The two sheet overrides
# emulate the resulting channel ratios with the bench width held fixed.
#   235 * 2.006/2.036 = 231.537,  285 * 2.006/1.976 = 289.327.
RSH_RPPD_P11_LO = 231.537
RSH_RPPD_P11_HI = 289.327
# The same width limit moves the contact term. RCRPPD is Ohm*um of width, so
# the model's rz = rzspec/w follows the strip width: the instance rzspec is
# overridden so each edge sees rz = 35 ohm*um/(2.036 um) (low sheet, widest) and
# 35/1.976 (high sheet, narrowest). One axis value p11x in {0, 1} selects the
# edge and the deck derives sheet AND contact from it, so the two terms cannot
# be paired inconsistently:  rsh_eff = sheet*2.006/width, rz = 35e-6*2/width.
P11_W_LO, P11_W_HI = 2.036, 1.976          # um, drawn 2 um + DWRPPD +36 / -24 nm (p.11)
P11_SHEET_LO, P11_SHEET_HI = 235.0, 285.0  # ohm/sq, RSRPPD min / max (p.11)
P11_X = [0, 1]


def pad_rppd_body(win=False, diff_probe=False, negative_control=False):
    L = ["* RX termination rppd corner bench (issue #240, R9 gate G1): the two ideal",
         "* 50 ohm legs of design/rx/rx_term_pad are replaced by PDK rppd instances",
         "* w=%s, l=%s, m=%d parallel strips, two contacts per strip." % (RPPD_W, RPPD_L, RPPD_M),
         "* Pinned model: R_side = (2*rz + rsh*l/(w + 0.012 um))/m, rz = 35 ohm*um/w.",
         "* At rsh = 260, first-order nominal is 49.903 ohm per side, 99.806 differential.",
         "* As in pad_ac: PLACEHOLDER pad capacitance, ideal 4 ohm series elements,",
         "* ideal CTLE-internal resistors, code-0 CTLE hanging on the pad.",
         "* Candidate termination: the assembled pad draws all four resistors in rsil.",
         "* l=%s is simulation-only (off the 0.005 um drawing grid)." % RPPD_L,
         "* NOT a return-loss result: R9 SDD11 is graded on extracted layout (#24/#28).",
         "* Tolerance figures trace to spec/sources/rppd-tolerance-window.md (PDK",
         "* process spec Rev. 1.2 p.11 vs cornerRES.lib; discrepancy reported, not",
         "* reconciled). Sizing evidence from a simulation, never a measurement."]
    if negative_control:
        L += ["* Deterministic fault: one of the two parallel strips on the negative leg is open.",
              "* The positive pad alone looks nominal; the differential impedance must exceed 110 ohm."]
    if win:
        L += ["* p.11 window member: the corners.params axis p11x (0 = low-sheet/wide edge,",
              "* 1 = high-sheet/narrow edge) selects the strip width, and from it BOTH the",
              "* body (rsh_rppd, width-delta folded as in the source note) and the contact",
              "* term (rzspec, RCRPPD in ohm*um of width) -- the deck-level params below."]
    L.append(".include ../../design/rx/netlists/ctle.spice")
    if win:
        L += [".param p11x = 0",
              ".param p11w = %g-%g*p11x" % (P11_W_LO, P11_W_LO - P11_W_HI),
              ".param p11sheet = %g+%g*p11x" % (P11_SHEET_LO, P11_SHEET_HI - P11_SHEET_LO),
              ".param rsh_rppd = p11sheet*2.006/p11w",
              ".param p11rzspec = 35e-6*2/p11w"]
    # rx_term_pad inlined: its ideal termination legs become rppd instances
    # (r3_cmc needs the body node bn, tied to ground), the cell's vss port maps
    # to ground exactly as the Xpad call in pad_ac does, and the subckt wrapper
    # is dropped. A changed netlist fails generation instead of substituting
    # silently.
    nsub = 0
    for line in (Path(NET) / "rx_term_pad.spice").read_text().splitlines():
        if line.startswith("**") or line.startswith(".subckt") or line.startswith(".ends"):
            continue
        t = line.split()
        if not t or line.startswith("*"):
            continue
        if t[0] in ("Rtp", "Rtn") and len(t) >= 4 and t[3] == "50":
            strips = 1 if negative_control and t[0] == "Rtn" else RPPD_M
            if win and diff_probe and t[0] == "Rtp":
                # A zero-volt ammeter in XRtp excludes the parallel pad, ESD and CTLE currents.
                L += [f"Vleg {t[1]} rtp_sense 0", "Hleg ileg 0 Vleg 1"]
                t[1] = "rtp_sense"
            L.append("X%s %s %s 0 rppd w=%s l=%s m=%d b=0%s"
                     % (t[0], t[1], t[2], RPPD_W, RPPD_L, strips, " rzspec=p11rzspec" if win else ""))
            nsub += 1
            continue
        L.append(" ".join("0" if x == "vss" else x for x in t))
    if nsub != 2:
        raise SystemExit("gen_requests.py: expected exactly 2 ideal termination legs in "
                         "rx_term_pad.spice, found %d -- the netlist changed, revisit the "
                         "rppd substitution" % nsub)
    L += ["Vdd vdd 0 1.2",
          "Bvcm vcm 0 V=0.7917*v(vdd)",
          "Vip padp vcm dc 0 ac 0.5",
          "Vin padn vcm dc 0 ac -0.5",
          "Xc inp inn vcm vdd 0 kl klb kl klb kl klb op on ctle",
          "Bkl kl 0 V=v(vdd)-0.25",
          "Bklb klb 0 V=v(vdd)",
          "Clp op 0 80f", "Cln on 0 80f",
          "Hip iz 0 Vip 1"]
    if diff_probe:
        # Independent leg mismatch breaks the symmetry that lets I(Vip) stand in
        # for the differential current (PR #247 review). Sense the negative pad
        # current with the same orientation and form (I(Vip) - I(Vin))/2 as a
        # complex quantity before taking the magnitude.
        L += ["* Differential probe: Hin senses I(Vin) with the same orientation as Hip;",
              "* Eid forms (iz - izn)/2 on the complex phasors, so vm(idf) = |I_diff|.",
              "Hin izn 0 Vin 1",
              "Eid idf 0 iz izn 0.5"]
    return "\n".join(L) + "\n"


# RES corner -> the HBT/CAP/DIO corner it is ganged with (same typ/bcs/wcs
# index, mirroring the TX MOS benches and the spec's ganging proposal).
RES_GANG = (("res_typ", "hbt_typ", "cap_typ", "dio_tt"),
            ("res_bcs", "hbt_bcs", "cap_bcs", "dio_ff"),
            ("res_wcs", "hbt_wcs", "cap_wcs", "dio_ss"))


def res_axes(debug=False):
    """The 27-point grid with the RES corner as the named process axis."""
    gang = RES_GANG[:1] if debug else RES_GANG
    return {
        "process": [
            {"name": res, "sections": [
                {"lib": RES_LIB, "section": res},
                {"lib": HBT_LIB, "section": hbt},
                {"lib": CAP_LIB, "section": cap},
                {"lib": DIO_LIB, "section": dio},
            ]}
            for res, hbt, cap, dio in gang
        ],
        "temperature_c": [27] if debug else [-40, 27, 125],
        "supply_v": {"vdd": [1.2] if debug else [1.08, 1.2, 1.32]},
    }


def p11win_axes(debug=False):
    """Cross the two p.11 channel edges with temperature at nominal supply.

    Debug: one edge (p11x=0) at 27 C."""
    res, hbt, cap, dio = RES_GANG[0]
    return {
        "process": [
            {"name": "res_typ_p11win", "sections": [
                {"lib": RES_LIB, "section": res},
                {"lib": HBT_LIB, "section": hbt},
                {"lib": CAP_LIB, "section": cap},
                {"lib": DIO_LIB, "section": dio},
            ]}
        ],
        "temperature_c": [27] if debug else [-40, 27, 125],
        "params": {"p11x": P11_X[:1] if debug else P11_X},
    }


def mc_axes(section, temps, extra=None):
    """Typical-ganged process axis with a statistical/mismatch RES section."""
    res, hbt, cap, dio = RES_GANG[0]
    d = {"process": [{"name": section, "sections": [
            {"lib": RES_LIB, "section": section},
            {"lib": HBT_LIB, "section": hbt},
            {"lib": CAP_LIB, "section": cap},
            {"lib": DIO_LIB, "section": dio}]}],
         "temperature_c": temps}
    d.update(extra or {})
    return d


# Monte Carlo sample count and seed for the statistical terms of the 90-110
# ohm grading (record Run section): local mismatch on each p.11 window edge, and
# the global res_typ_stat sheet-resistance sigma on the nominal deck. 125 C is
# the temperature at which the deterministic window edge is lowest. --debug
# collapses each request to one unit: 27 C, one edge, one sample.
MC_N, MC_SEED = 100, 20261207


def rppd_requests(debug=False):
    """RES corners and the two MC populations with a common deterministic fault control."""
    hot = [27] if debug else [125]
    edges = {"params": {"p11x": P11_X[:1] if debug else P11_X}}
    cases = [
        ("pad_ac_rppd", pad_rppd_body(), res_axes(debug), "iz", None),
        ("pad_ac_rppd_p11win", pad_rppd_body(win=True), p11win_axes(debug), "iz", None),
        ("pad_ac_rppd_mm", pad_rppd_body(win=True, diff_probe=True),
         mc_axes("res_typ_mismatch", hot, edges), "idf", "mismatch"),
        ("pad_ac_rppd_stat", pad_rppd_body(diff_probe=True),
         mc_axes("res_typ_stat", hot), "idf", "process"),
        ("pad_ac_rppd_control", pad_rppd_body(diff_probe=True, negative_control=True),
         mc_axes("res_typ", hot), "idf", None),
    ]
    requests = {}
    for name, body, corners, probe, vary in cases:
        meas = pad_meas(grade_rppd=True, probe=probe)
        if vary == "mismatch":
            meas.append({"name": "positive_rppd_current_a", "unit": "A",
                         "spice": ".meas ac positive_rppd_current_a find vm(ileg) at=1e8"})
        if name == "pad_ac_rppd_control":
            # Document that the original positive-only probe would miss this fault.
            meas.append({"name": "positive_pad_current_a", "unit": "A",
                         "spice": ".meas ac positive_pad_current_a find vm(iz) at=1e8"})
        req = request(name + ".sp", {"kind": "ac", "args": "lin 300 1e8 3e10"}, meas,
                      corners, {"osdi_preload": OSDI}, lib=RES_LIB)
        if vary:
            req["monte_carlo"] = {"n": 1 if debug else MC_N, "seed": MC_SEED, "vary": vary}
        requests[name] = body, req
    return requests


# ---------------------------------------------------------- R9 return loss
# Differential return loss of the RX input (issue #243, evidence gate G4, spec row R9): the
# pad_ac network from a 100 ohm differential port, as sim/bench/gen_r6_r20.py does for the TX.
# For a 1 V differential source SDD11 = 2*(v(padp)-v(padn)) - 1, so a band maximum is one
# .meas card on that node. A second copy of the network takes a 1 A differential AC current
# instead, where the pad differential voltage in volts is |Zdiff| in ohms: a plain vector,
# because par() in an ac card returns 0 without an error on ngspice 47.
# Every design/rx resistor is an ideal `res`, so the resistor corner is one scale on all four
# rx_term_pad resistors (one sheet resistance), swept as a corners.params row that klt applies
# with alterparam: 0.9 / 1.0 / 1.1, the +-10 % of the R9 window. The PDK's own sheet-resistance
# corners (cornerRES.lib res_bcs / res_wcs, -14 % / +14 % on rsh_rsil) are not run.
R9_RSCALE = "r9_rscale"
R9_RSCALE_ROWS = [0.9, 1.0, 1.1]
R9_PORT_CAP = "1m"
# 1 MHz steps from 1 MHz to 10 GHz, so every frequency the cards name is a sweep point and a
# band maximum is read at its band edge (a dec 40 grid stops at 4.73 GHz below 5 GHz).
R9_AC = {"kind": "ac", "args": "lin 10000 1e6 1e10"}
R9_FREQS = (("1m", "1e6"), ("0p1g", "1e8"), ("1g", "1e9"), ("2p5g", "2.5e9"),
            ("5g", "5e9"), ("7p5g", "7.5e9"))
R9_ZDIFF_FREQS = (("1m", "1e6"), ("0p1g", "1e8"), ("5g", "5e9"))
R9_SDD11_MAX_DB = -10.0   # target-spec R9 target: SDD11 <= -10 dB to 5 GHz


def _r9_network(prefix):
    """One termination + pad + code-0 CTLE copy of the pad_ac bench: instances `X<prefix>pad`
    and `X<prefix>c` on nodes `<prefix><name>`."""
    n = {k: prefix + k for k in ("padp", "padn", "inp", "inn", "op", "on")}
    return ["X%spad %s %s vcm vdd 0 %s %s rx_term_pad" % (prefix, n["padp"], n["padn"], n["inp"], n["inn"]),
            "X%sc %s %s vcm vdd 0 kl klb kl klb kl klb %s %s ctle"
            % (prefix, n["inp"], n["inn"], n["op"], n["on"]),
            "Clp%s %s 0 80f" % (prefix, n["op"]), "Cln%s %s 0 80f" % (prefix, n["on"])]


def r9_body():
    L = ["* R9 RX return loss bench (issue #243, evidence gate G4): SDD11 of the termination +",
         "* extracted pad + CTLE (code 0) from a 100 ohm differential port. A BENCH, not a",
         "* result: the record under sim/rx/records/ grades it. Simulated, never measured.",
         "* Two copies of the pad_ac network. Port copy: SDD11 = 2*(v(padp)-v(padn))/Vs - 1 for",
         "* Vs = 1 V differential (node s). Z copy: a 1 A differential AC current drives the pad,",
         "* so its differential voltage in volts is |Zdiff| in ohms (node vdiffz).",
         "* Cpad_p/n use parasitics.nets[].capacitance_ff for padp/n (metal to substrate):",
         "* " + RX_PAD_EXTRACT,
         "* RX cell without bondpads; PDK clamp diodes, rail coupling omitted.",
         "* Resistors are ideal and scaled together by the corners.params row %s (0.9, 1.0, 1.1):" % R9_RSCALE,
         "* one sheet resistance, so one resistor corner moves all four.",
         ".param %s=1" % R9_RSCALE,
         rx_term_pad(R9_RSCALE).rstrip(),
         ".include ../../design/rx/netlists/ctle.spice",
         "Vdd vdd 0 1.2",
         "Bvcm vcm 0 V=0.7917*v(vdd)",
         "Bkl kl 0 V=v(vdd)-0.25",
         "Bklb klb 0 V=v(vdd)"]
    L += _r9_network("")
    L += ["* 100 ohm differential AC port: 2 x 50 ohm. The coupling capacitors keep the DC point;",
          "* at 1 MHz they are 0.32 mohm in total, and leave -116 dB of SDD11 on a 100 ohm load.",
          "Vportp portp 0 dc 0 ac 0.5", "Vportn portn 0 dc 0 ac -0.5",
          "Rportp portp portcp 50", "Rportn portn portcn 50",
          "Cportp portcp padp %s" % R9_PORT_CAP, "Cportn portcn padn %s" % R9_PORT_CAP,
          "* SDD11 = 2*v(pad diff)/Vs - 1  (Vs = 1 V differential)",
          "Ed a 0 vol='2*(v(padp)-v(padn))'",
          "Vm s a dc 0 ac -1"]
    L += _r9_network("z")
    L += ["* 1 A differential AC current into the Z copy: vm(vdiffz) = |Zdiff| in ohm",
          "Iip 0 zpadp dc 0 ac 1", "Iin zpadn 0 dc 0 ac 1",
          "Evdiffz vdiffz 0 zpadp zpadn 1"]
    return "\n".join(L) + "\n"


def r9_meas():
    """SDD11 in dB at six frequencies and as a band maximum to 5 GHz (the R9 target, the only
    limit) and to 7.5 GHz (the stretch, reported); |Zdiff| in ohm at 1 MHz (the DC
    resistance), 0.1 GHz and 5 GHz (the two pad_ac frequencies)."""
    m = [{"name": "r9_sdd11_%s_db" % tag, "unit": "dB",
          "spice": ".meas ac r9_sdd11_%s_db find vdb(s) at=%s" % (tag, f)} for tag, f in R9_FREQS]
    m.append({"name": "r9_sdd11_max_to_5g_db", "unit": "dB",
              "spice": ".meas ac r9_sdd11_max_to_5g_db max vdb(s) from=1e6 to=5e9",
              "limits": {"max": R9_SDD11_MAX_DB}})
    m.append({"name": "r9_sdd11_max_to_7p5g_db", "unit": "dB",
              "spice": ".meas ac r9_sdd11_max_to_7p5g_db max vdb(s) from=1e6 to=7.5e9"})
    m += [{"name": "r9_zdiff_%s_ohm" % tag, "unit": "ohm",
           "spice": ".meas ac r9_zdiff_%s_ohm find vm(vdiffz) at=%s" % (tag, f)}
          for tag, f in R9_ZDIFF_FREQS]
    return m


def r9_corners(debug):
    """The 27-point HBT grid crossed with the resistor rows (81 corners); one +10 % row in debug."""
    return dict(corner_axes(debug), params={R9_RSCALE: [R9_RSCALE_ROWS[-1]] if debug else R9_RSCALE_ROWS})


# ------------------------------------------- physical resistors, Monte Carlo
# Issue #349: the DR-018 R3 collector-ceiling margins (latch 9.24 mV, clock buffer 13.09 /
# 17.77 mV, driven CTLE 5.49 mV) are ideal-resistor results with no resistor axis. The
# latch_regen_mc and ctle_tran_mc benches run the same stimuli with every plain `R` of the
# exported latch_cml, clk_buf_quad and ctle cells replaced by the implemented PDK resistor
# at the single-stripe dimensions given by the shared RX layout sizing rule, under the cornerRES.lib `res_<idx>_mismatch`
# sections ganged to the HBT / CAP / DIO index (target-spec PVT-full). Each instance then
# draws its own r3_cmc local mismatch through nsmm_rsh / nsmm_w / nsmm_l (Pelgrom, scaled by
# 1/sqrt(L*W): rsil smm_rsh 1.2 %, rppd 1.5 %, smm_w = smm_l = 0.01 um), independent per
# device -- not the ganged sheet skew. The models also carry the sheet corner and the
# temperature coefficient the ideal `res` lines have none of. HBT, CAP and DIO sections stay
# plain: the resistor axis is the one varied, so HBT mismatch is not in this campaign.
RES_OSDI = ["$PDK_ROOT/ihp-sg13g2/libs.tech/ngspice/osdi/r3_cmc.osdi"]
RES_INDEX = {"hbt_typ": "typ", "hbt_bcs": "bcs", "hbt_wcs": "wcs"}
R3_MC_N = 100           # samples per corner
R3_MC_SEED = 20261215
R3_MC_KSIGMA = 3        # mean + 3 sigma of every stress card gated against its R3 limit
R3_MC_QUANTILES = [1, 5, 50, 95, 99]


# Each of these schematic instances must contribute a physical device to the draw.
R3_RESISTORS = {
    "ctle": "Rt1a Rt1b RLa RLb Rca Rcb Rfa Rfb Ra0 Rb0 Ra1 Rb1 Ra2 Rb2".split(),
    "latch_cml": "Rts Rth Rsl RLp RLn".split(),
    "clk_buf_quad": ("Rti1 Rsi1 RLi1a RLi1b Rti2 Rsi2 RLi2a RLi2b "
                     "Rtq1 Rsq1 RLq1a RLq1b Rtq2 Rsq2 RLq2a RLq2b").split(),
}


def physical_cell(cell):
    """Replace the ideal resistors with the PDK stripes used by the RX layout."""
    out = []
    devices = []
    for line in inline(NET, cell).splitlines():
        t = line.split()
        if t and t[0].startswith("R"):
            r = physical_resistor(t)
            devices.append(r["name"])
            out.append("X%s %s %s %s %s l=%s w=%s b=0 m=1" % (
                r["name"], r["nodes"][0], r["nodes"][1], r["nodes"][2], r["model"], r["kv"]["l"], r["kv"]["w"]))
        else:
            out.append(line)
    if sorted(devices) != sorted(R3_RESISTORS[cell]):
        raise ValueError(f"{cell}: physical resistor instances differ from the expected census: {devices}")
    return "\n".join(out) + "\n"


def mc_corner_axes(debug, plus10_only=False):
    """The 27-point grid, each process bundle gaining its ganged `res_<idx>_mismatch` section;
    plus10_only keeps the 1.320 V row, where alone the R3 collector ceiling binds."""
    axes = corner_axes(debug)
    for proc in axes["process"]:
        proc["sections"].append({"lib": RES_LIB, "section": "res_%s_mismatch" % RES_INDEX[proc["name"]]})
    if plus10_only:
        axes["supply_v"] = {"vdd": [SUPPLY_V[-1]]}
    return axes


def mc_stress(meas):
    """`k_sigma` on every per-HBT stress card (the R3 rows), so each corner's mean + 3 sigma
    is gated against the card's limit; the regeneration cards keep their per-sample limits."""
    return [dict(m, k_sigma=R3_MC_KSIGMA) if m["name"].endswith(("_vc_max", "_vce_max", "_vbe_rev_max")) else m
            for m in meas]


def mc_request(name, ana, meas, axes, timeout_s, debug):
    req = request(name + ".sp", ana, mc_stress(meas), axes,
                  {"timeout_s": timeout_s, "osdi_preload": RES_OSDI})
    req["monte_carlo"] = {"n": 2 if debug else R3_MC_N, "seed": R3_MC_SEED, "vary": "mismatch",
                          "seed_scope": "point", "quantiles": R3_MC_QUANTILES}
    # The ceiling bound is the serial `timeout_s x units` sum, so cap the units per job.
    req["batch"] = {"max_units_per_job": 3480 // timeout_s}
    return req


def latch_mc_body(lat_lines):
    body = latch_body(lat_lines)
    for cell in ("ctle", "latch_cml", "clk_buf_quad"):
        body = body.replace(".include ../../design/rx/netlists/%s.spice" % cell, physical_cell(cell).rstrip())
    return ("* Physical-resistor Monte Carlo variant of latch_regen (issue #349): the same stimuli and\n"
            "* cards, with the three cells' ideal resistors replaced by the drawn PDK devices under\n"
            "* the cornerRES.lib res_<idx>_mismatch sections. Simulated, never measured.\n" + body)


def ctle_mc_body(tran_lines):
    body = ctle_tran_body(tran_lines)
    body = body.replace(".include ../../design/rx/netlists/ctle.spice", physical_cell("ctle").rstrip())
    return ("* Physical-resistor Monte Carlo variant of ctle_tran (issue #349): the same stimuli and\n"
            "* cards, with the ctle cell's ideal resistors replaced by the drawn PDK devices under\n"
            "* the cornerRES.lib res_<idx>_mismatch sections. Simulated, never measured.\n" + body)


# --------------------------------------------------------------- latch bench
def latch_body(extra=(), ctle_cm=True):
    """ctle_cm=True: a quiescent code-7 CTLE sets the corner-specific data common mode
    (the latch bench). ctle_cm=False: the fixed 0.8167 vdd common mode of main's
    lvl_cml2cmos MOS record, so that record's deck is unchanged."""
    L = ["* Latch + clock-buffer sizing bench (issue #22). Sizing evidence, not a spec result.",
         "* Ideal 5 GHz clock source (the SG13G2 clock candidates do not meet R20, see",
         "* spec/clock-requirement.md): common mode 0.8333 vdd, +-150 mV per phase, ideal",
         ] + ([
         "* quadrature and 50 % duty. Data: +-10 mV differential toggling every 200 ps",
         "* inside the hold phase. A quiescent code-7 CTLE supplies the corner-specific common mode.",
         ".include ../../design/rx/netlists/ctle.spice",
         ] if ctle_cm else [
         "* quadrature and 50 % duty. Opposite data legs swing +-10 mV about 0.8167 vdd",
         "* (the CTLE output common mode): +-20 mV differential, 40 mV peak to peak.",
         "* Transitions start every 200 ps inside the hold phase; the period is 400 ps.",
         ]) + [
         ".include ../../design/rx/netlists/latch_cml.spice",
         ".include ../../design/rx/netlists/clk_buf_quad.spice",
         "Vdd vdd 0 1.2"]
    for n, ph in (("ck0", 0), ("ck180", 180), ("ck90", 90), ("ck270", 270)):
        L.append("B%s %s 0 V=0.8333*v(vdd)+0.15*sin(2*3.14159265*5e9*time+%g*3.14159265/180)"
                 % (n, n, ph))
    L += ["Xclk ck0 ck180 ck90 ck270 vdd 0 b0 b180 b90 b270 clk_buf_quad",
          "Cb0 b0 0 20f", "Cb1 b180 0 20f", "Cb2 b90 0 20f", "Cb3 b270 0 20f",
          ] + ([
          "Bin_cm in_cm 0 V=0.7917*v(vdd)", "Bkl kl 0 V=v(vdd)-0.25",
          "Xref in_cm in_cm in_cm vdd 0 vdd kl vdd kl vdd kl op on ctle",
          "Bdcm dcm 0 V=(v(op)+v(on))/2",
          ] if ctle_cm else ["Bdcm dcm 0 V=0.8167*v(vdd)"]) + [
          "Vdp dp dcm pulse(-0.01 0.01 250p 20p 20p 180p 400p)",
          "Vdn dn dcm pulse(0.01 -0.01 250p 20p 20p 180p 400p)",
          "Xl dp dn b0 b180 vdd 0 qp qn latch_cml",
          "Bck ck 0 V=v(b0)-v(b180)",
          ] + (["Bqcm qcm 0 V=(v(qp)+v(qn))/2"] if ctle_cm else []) + [
          "Bq q 0 V=v(qp)-v(qn)"] + list(extra)
    return "\n".join(L) + "\n"


# Regeneration decision levels, in volts of |q|. Two fixed absolute levels are
# measured at every corner; neither is swing-relative (a `.meas` card cannot
# reference an earlier `.meas` result -- ngspice rejects it with "Undefined
# parameter" and aborts the whole deck -- and `measurements[].expr` is not
# usable on the fleet runner, klayout-tools#4217. See sim/rx/README.md).
#
# The converter interface uses 0.25 V. A missing crossing has no timing verdict.
DECISION_LEVEL_V = 0.25
# The independent floor checks regeneration speed at weaker corners. A missed
# floor fails the bench even if the decision-level miss is recorded as null.
FLOOR_LEVEL_V = 0.10


def latch_meas():
    # Regeneration time: from the clock edge that closes the sample phase (ck
    # falling through 0) to |q| reaching a decision level. The hold pair
    # regenerates only during that phase. First-look limit for both levels: the
    # half period at 5 GHz (100 ps), after which the next sample phase opens.
    # Cycle selection is by td= (data rises at 250 ps + 400 ps k and falls 200 ps later).
    #
    # Two levels per edge, both plain `.meas` cards:
    #   *_up / *_dn      at DECISION_LEVEL_V, `on_unreached: "null"` so a
    #                    corner whose swing never reaches it is recorded as
    #                    `not_reached` (an explicit "does not regenerate to the
    #                    decision level" verdict) instead of erroring the corner.
    #   *_up_lo / *_dn_lo at FLOOR_LEVEL_V, which every corner crosses, so a
    #                    regeneration speed is always returned. This separates
    #                    "too slow" from "too weak": a corner that misses the
    #                    decision level but returns a fast floor-level time is
    #                    swing-limited, not speed-limited.
    m = [
        {"name": "latch_t_regen_up", "unit": "s",
         "spice": ".meas tran latch_t_regen_up trig v(ck) val=0 fall=1 td=2.35n targ v(q) val=%g rise=1 td=2.35n" % DECISION_LEVEL_V,
         "limits": {"max": 100e-12}, "on_unreached": "null"},
        {"name": "latch_t_regen_dn", "unit": "s",
         "spice": ".meas tran latch_t_regen_dn trig v(ck) val=0 fall=1 td=2.55n targ v(q) val=%g fall=1 td=2.55n" % -DECISION_LEVEL_V,
         "limits": {"max": 100e-12}, "on_unreached": "null"},
        {"name": "latch_t_regen_up_lo", "unit": "s",
         "spice": ".meas tran latch_t_regen_up_lo trig v(ck) val=0 fall=1 td=2.35n targ v(q) val=%g rise=1 td=2.35n" % FLOOR_LEVEL_V,
         "limits": {"max": 100e-12}},
        {"name": "latch_t_regen_dn_lo", "unit": "s",
         "spice": ".meas tran latch_t_regen_dn_lo trig v(ck) val=0 fall=1 td=2.55n targ v(q) val=%g fall=1 td=2.55n" % -FLOOR_LEVEL_V,
         "limits": {"max": 100e-12}},
        {"name": "latch_input_cm_v", "unit": "V",
         "spice": ".meas tran latch_input_cm_v find v(dcm) at=2n"},
        {"name": "latch_output_cm_v", "unit": "V",
         "spice": ".meas tran latch_output_cm_v avg v(qcm) from=2n to=3n"},
        {"name": "latch_q_max_v", "unit": "V", "spice": ".meas tran latch_q_max_v max v(q) from=2n to=3n"},
        {"name": "latch_q_min_v", "unit": "V", "spice": ".meas tran latch_q_min_v min v(q) from=2n to=3n"},
    ]
    pm_clk = {"ck0": "ck0", "ck180": "ck180", "ck90": "ck90", "ck270": "ck270", "vdd": "vdd",
              "b0": "b0", "b180": "b180", "b90": "b90", "b270": "b270"}
    pm_lat = {"dp": "dp", "dn": "dn", "clkp": "b0", "clkn": "b180", "vdd": "vdd",
              "qp": "qp", "qn": "qn"}
    l1, m1 = stress_meas("Xclk", "clk_buf_quad", pm_clk, "clk", "tran")
    l2, m2 = stress_meas("Xl", "latch_cml", pm_lat, "latch", "tran")
    return l1 + l2, m + m1 + m2


# ----------------------------------------------------- level-converter bench
# lvl_cml2cmos is thin-oxide MOS (PSP103 via OSDI), so it runs on the MOS set
# of sim/tools/mos_corners.py (issue #241, evidence gate G3): each MOS corner
# ganged with an HBT / CAP / RES section, x 3 supplies x 3 temperatures, 45 corners.
def mos_corner_axes(debug=False):
    return {
        "process": mos_processes(debug),
        "temperature_c": [27] if debug else TEMPERATURE_C,
        "supply_v": {"vdd": [1.2] if debug else SUPPLY_V},
    }


# Half the 5 GHz clock period: from the hold edge that regenerates the bit to
# the next sample phase opening, the latch_regen limit. NOT a spec value --
# DR-008 item 3 leaves the converter unspecified -- it grades this record only.
FIRST_LOOK_S = 100e-12
LVL_LOAD_F = 20e-15   # d0 load; the CMOS deserializer behind it does not exist


def lvl_body():
    head = [
        "* lvl_cml2cmos sizing bench, driven by the latch it loads in rx_top (issue #241,",
        "* evidence gate G3). SIZING EVIDENCE, not a spec result.",
        "* Half-rate sizing stimulus: dp/dn alternate every 200 ps (5 Gb/s, +-20 mV",
        "* differential). Transitions occur during hold, before the d0 sample aperture.",
        "* In rx_top the transparent latch sees the 10 Gb/s CTLE output (100 ps UI).",
        "* At lock, d0/d180 close at eye centres; an alternating input gives about 50 ps",
        "* from crossing to decision. Only the favourable b0/b180 path is simulated.",
        "* On transitions the e90/e270 Alexander samplers close near zero differential:",
        "* settled d0 drive is an optimistic bound on swing and settling margin for them.",
        "* Load on d0: %gf to ground (assumption: the CMOS deserializer behind it does not"
        % (LVL_LOAD_F * 1e15),
        "* exist yet). The converter supply goes through the 0 V source Vddc so its current",
        "* is read alone. Threshold nodes: vdd/2 (on), 90 % (n90) and 10 % (n10) of vdd.",
    ]
    return "\n".join(head) + "\n" + latch_body([
        ".include ../../design/rx/netlists/lvl_cml2cmos.spice",
        "Vddc vdd cdd dc 0",
        "Xlvl qp qn cdd 0 d0 lvl_cml2cmos",
        "Cd0 d0 0 %gf" % (LVL_LOAD_F * 1e15),
        "Bon on 0 V=v(d0)-0.5*v(vdd)",
        "Bn90 n90 0 V=v(d0)-0.9*v(vdd)",
        "Bn10 n10 0 V=v(d0)-0.1*v(vdd)"], ctle_cm=False)


def lvl_meas():
    # Event times are absolute `when` crossings, combined in
    # tools/make_record_mos.py: ngspice pairs a TRIG with the first TARG after
    # TD, not after the trigger, so a late output edge pairs with the wrong
    # edge in a TRIG/TARG card. Latch output: q rises at ~2.33 ns (sample
    # phase), the hold edge (ck falling) is at 2.4146 ns, q falls at ~2.53 ns,
    # the next hold edge at 2.6146 ns. Every crossing that a dead converter
    # never makes is `not_reached`, never an error.
    def when(name, node, edge, td):
        return {"name": name, "unit": "s", "on_unreached": "null",
                "spice": ".meas tran %s when v(%s)=0 %s=1 td=%s" % (name, node, edge, td)}

    w = "from=2.1n to=2.95n"
    return [
        when("lvl_t_q_rise_s", "q", "rise", "2.25n"),
        when("lvl_t_q_fall_s", "q", "fall", "2.45n"),
        when("lvl_t_q_rise2_s", "q", "rise", "2.65n"),
        when("lvl_t_out_rise_s", "on", "rise", "2.36n"),
        when("lvl_t_out_fall_s", "on", "fall", "2.54n"),
        when("lvl_t_out_rise2_s", "on", "rise", "2.74n"),
        when("lvl_t_out_rise10_s", "n10", "rise", "2.36n"),
        when("lvl_t_out_hi90_s", "n90", "rise", "2.36n"),
        when("lvl_t_out_fall90_s", "n90", "fall", "2.54n"),
        when("lvl_t_out_lo10_s", "n10", "fall", "2.54n"),
        {"name": "lvl_tck_lh90_s", "unit": "s", "limits": {"max": FIRST_LOOK_S},
         "on_unreached": "null",
         "spice": ".meas tran lvl_tck_lh90_s trig v(ck) val=0 fall=1 td=2.35n "
                   "targ v(n90) val=0 rise=1 td=2.35n"},
        {"name": "lvl_tck_hl10_s", "unit": "s", "limits": {"max": FIRST_LOOK_S},
         "on_unreached": "null",
         "spice": ".meas tran lvl_tck_hl10_s trig v(ck) val=0 fall=1 td=2.55n "
                   "targ v(n10) val=0 fall=1 td=2.55n"},
        {"name": "lvl_out_hi_v", "unit": "V", "spice": ".meas tran lvl_out_hi_v max v(d0) " + w},
        {"name": "lvl_out_lo_v", "unit": "V", "spice": ".meas tran lvl_out_lo_v min v(d0) " + w},
        {"name": "lvl_hi_margin_v", "unit": "V", "limits": {"min": 0.0},
         "spice": ".meas tran lvl_hi_margin_v max v(n90) " + w},
        {"name": "lvl_lo_margin_v", "unit": "V", "limits": {"max": 0.0},
         "spice": ".meas tran lvl_lo_margin_v min v(n10) " + w},
        {"name": "lvl_q_max_v", "unit": "V", "spice": ".meas tran lvl_q_max_v max v(q) from=2n to=3n"},
        {"name": "lvl_q_min_v", "unit": "V", "spice": ".meas tran lvl_q_min_v min v(q) from=2n to=3n"},
        {"name": "lvl_qp_hi_v", "unit": "V", "spice": ".meas tran lvl_qp_hi_v max v(qp) from=2n to=3n"},
        {"name": "lvl_qp_lo_v", "unit": "V", "spice": ".meas tran lvl_qp_lo_v min v(qp) from=2n to=3n"},
        {"name": "lvl_idd_avg", "unit": "A", "spice": ".meas tran lvl_idd_avg avg i(vddc) from=2n to=3n"},
    ]


def bound_to_data_period(meas):
    """Stop each regeneration target one data period (400 ps) after its td=.

    A crossing in a later period is another bit, so it reads as unreached, not as a delay.
    Applied to latch_regen_mc; the ideal-resistor latch_regen request keeps its recorded cards.
    """
    ends = {"td=2.35n": "2.75n", "td=2.55n": "2.95n"}
    out = []
    for m in meas:
        if m["name"].startswith("latch_t_regen_"):
            m = dict(m, spice="%s to=%s" % (m["spice"], ends[m["spice"].split()[-1]]))
        out.append(m)
    return out


# ---------------------------------------------------------- latch offset bench (issue #457)
# The input-referred decision offset of latch_cml under per-device mismatch: the
# model input sim/bench/link_bench.py r8 had no transistor-level record for
# (DR-002). One Monte Carlo unit is one mismatch draw at one PVT point. Inside
# that unit's single ngspice process, two klt sim threshold searches
# (measurements[].search) bisect the test voltage, the differential input
# v(dp)-v(dn) at the latch port, so every probe of a unit sees the same devices:
#   latch_offset_up_v  prior state 0: the Vd above which the latch decides 1
#   latch_offset_dn_v  prior state 1: the Vd below which the latch decides 0
# The prior state is written by a +-OFFSET_SET_V input during the previous
# sample phase. A decision is the sign of q at the end of the hold phase: no
# absolute |q| level, because the six 1.080 V corners of the regeneration
# record never reach 0.25 V. The clock buffer and the quiescent code-7 CTLE
# that sets the data common mode are those of latch_regen.sp, at nominal
# devices: under an HBT `_mismatch` section every npn13G2 draws, so the two
# environment cells are inlined with their HBTs behind npn13G2_nom, which sets
# the PDK's own mm_ok=0 (0 spread). Only the latch's six HBTs and its five
# resistors (rsil devices under a RES `_mismatch` section) draw.
OFFSET_SET_V = 0.3                # prior-state input, differential V
OFFSET_LO_V, OFFSET_HI_V = -0.06, 0.06   # search bracket, differential V
OFFSET_TOL_V = 2e-4               # search resolution: final bracket width, V
OFFSET_TMAX = "0.5p"              # transient max step (regen bench: 0.1p for ps timing)
OFFSET_READ = "0.495n"            # same clock phase and elapsed time in both transients
OFFSET_KNOWN_ANSWER_V = 0.005     # series input source of the known-answer control
OFFSET_MC_N = 32
OFFSET_TIMEOUT_S = 240          # per unit: ~40k integration steps over 25 transients; 14 units per fleet job
OFFSET_MC_SEED = 20261226
# The typical point and the three worst regeneration corners of
# sim/rx/records/20261114-050716-eb34d10/latch_regen.report.json: slowest to the
# 0.25 V decision level (hbt_wcs/1.200V/-40C, 93.9 ps), next (hbt_bcs/1.080V/27C,
# 92.5 ps, 11 mV of swing margin) and the lowest swing, never reaching the
# decision level (hbt_wcs/1.080V/-40C, peak |q| 0.148 V).
OFFSET_CORNERS = (("hbt_typ", 1.2, 27), ("hbt_wcs", 1.2, -40), ("hbt_bcs", 1.08, 27), ("hbt_wcs", 1.08, -40))
OFFSET_OSDI = ["$PDK_ROOT/ihp-sg13g2/libs.tech/ngspice/osdi/r3_cmc.osdi"]


def _offset_search(name, source):
    return {"name": name, "unit": "V",
            "search": {"source": source, "lo": OFFSET_LO_V, "hi": OFFSET_HI_V, "tol": OFFSET_TOL_V, "max_iter": 20,
                       "analysis": {"kind": "tran", "args": "2p %s 0 %s" % (OFFSET_READ, OFFSET_TMAX)},
                       "predicate": {"expr": "v(q) > 0", "at": "end"}}}


def latch_offset_body(known_answer=False, reverse=False):
    """The latch offset deck; known_answer=True adds the series input source Vos."""
    latch_sha = hashlib.sha256((Path(NET) / "latch_cml.spice").read_bytes()).hexdigest()
    head = [
        "* Latch input-offset bench (issue #457). Sizing evidence, not a spec result.",
        f"* latch_cml.spice sha256 {latch_sha}",
        "* Clock buffer and common mode as latch_regen.sp: ideal 5 GHz clock source,",
        "* common mode 0.8333 vdd, +-150 mV per phase, ideal quadrature and 50 % duty;",
        "* a quiescent code-7 CTLE supplies the corner-specific data common mode.",
        "* Both cells are at nominal devices: their HBTs sit behind npn13G2_nom, which",
        "* sets the PDK's mm_ok=0, so under an HBT _mismatch section only the six",
        "* latch HBTs and its five rsil resistors draw.",
        "* Each search starts a fresh transient on this die from zero differential drive.",
        "* Apply opposite writes over the same 0-270 ps window, then probe at 495 ps.",
        "* Vd2 starts outside the search bracket. Altering it selects the second prior",
        "* state and its own test voltage, independent of the last Vd probe.",
        ".subckt npn13G2_nom c b e bn params: Nx=1",
        "Xq c b e bn npn13G2 Nx={Nx} mm_ok=0",
        ".ends",
    ]
    drive = "0.5*(v(setl)+v(probe)*(v(ctl)%s))" % ("+v(os)" if known_answer else "")
    tail = [
        "Vdd vdd 0 1.2",
    ]
    for n, ph in (("ck0", 0), ("ck180", 180), ("ck90", 90), ("ck270", 270)):
        tail.append("B%s %s 0 V=0.8333*v(vdd)+0.15*sin(2*3.14159265*5e9*time+%g*3.14159265/180)" % (n, n, ph))
    tail += [
        "Xclk ck0 ck180 ck90 ck270 vdd 0 b0 b180 b90 b270 clk_buf_quad",
        "Cb0 b0 0 20f", "Cb1 b180 0 20f", "Cb2 b90 0 20f", "Cb3 b270 0 20f",
        "Bin_cm in_cm 0 V=0.7917*v(vdd)", "Bkl kl 0 V=v(vdd)-0.25",
        "Xref in_cm in_cm in_cm vdd 0 vdd kl vdd kl vdd kl op on ctle",
        "Bdcm dcm 0 V=(v(op)+v(on))/2",
        f"Vwrite wr 0 PWL(0 0 0.02n {OFFSET_SET_V:g} 0.25n {OFFSET_SET_V:g} 0.27n 0)",
        "Vprobe probe 0 PWL(0 0 0.25n 0 0.27n 1)",
        f"Vd first 0 {-OFFSET_KNOWN_ANSWER_V if known_answer else 0:g}",
        "Vd2 second 0 1",
        "Bctl ctl 0 V=(v(second)>0.5) ? v(first) : v(second)",
        "Bset setl 0 V=v(wr)*((v(second)>0.5) ? %d : %d)" % ((1, -1) if reverse else (-1, 1)),
    ] + (["Vos os 0 %g" % OFFSET_KNOWN_ANSWER_V] if known_answer else []) + [
        "Bdp dp dcm V=" + drive,
        "Bdn dn dcm V=-" + drive,
        "Xl dp dn b0 b180 vdd 0 qp qn latch_cml",
        "Bq q 0 V=v(qp)-v(qn)",
        "Bqcm qcm 0 V=(v(qp)+v(qn))/2",
        "Bckcm ckcm 0 V=(v(b0)+v(b180))/2",
        "Bdin din 0 V=v(dp)-v(dn)",
    ]
    env = lambda cell: inline(NET, cell).replace(" npn13G2 ", " npn13G2_nom ").rstrip("\n").split("\n")  # noqa: E731
    return "\n".join(head + env("ctle") + physical_cell("latch_cml").splitlines() + env("clk_buf_quad") + tail) + "\n"


def latch_offset_measurements(reverse=False):
    # klt evaluates expr once on the initial transient, before altering Vd.
    # Its linearized grid starts at zero with a 1 ps step, so indices are ps.
    # File-scope .meas cards would also run on every bisection probe.
    return [
        _offset_search("latch_offset_dn_v" if reverse else "latch_offset_up_v", "Vd"),
        _offset_search("latch_offset_up_v" if reverse else "latch_offset_dn_v", "Vd2"),
        {"name": "latch_qcm_v", "unit": "V", "expr": "mean(v(qcm)[110,190])"},
        {"name": "latch_ckcm_v", "unit": "V", "expr": "mean(v(ckcm)[110,190])"},
        {"name": "latch_q_set_v", "unit": "V", "expr": "v(q)[190]"},
        {"name": "latch_q_vd0_v", "unit": "V", "expr": "v(q)[490]"},
        {"name": "latch_input_cm_v", "unit": "V", "expr": "v(dcm)[300]"},
        {"name": "latch_diag_drive_error_v", "unit": "V", "limits": {"max": 1e-6},
         "expr": "vecmax(abs(v(din)-v(setl)))"},
    ]


def _offset_sections(hbt, mismatch):
    return [{"lib": HBT_LIB, "section": hbt + ("_mismatch" if mismatch else "")},
            {"lib": CAP_LIB, "section": "cap_" + hbt[4:]},
            {"lib": DIO_LIB, "section": {"typ": "dio_tt", "bcs": "dio_ff", "wcs": "dio_ss"}[hbt[4:]]},
            {"lib": RES_LIB, "section": "res_" + hbt[4:] + ("_mismatch" if mismatch else "")}]


def latch_offset_requests(debug=False):
    """Population, nominal, known-answer, reversed-order and device-independence runs."""
    ana = {"kind": "tran", "args": "1p 0.5n 0 %s" % OFFSET_TMAX, "linearize": True}
    typ = OFFSET_CORNERS[:1]

    def req(netlist, points, n, mismatch=True, reverse=False):
        r = ngspice_request(
            netlist, HBT_LIB,
            {"units": [{"process": {"name": hbt, "sections": _offset_sections(hbt, mismatch)},
                        "temperature_c": temp, "supply_v": {"vdd": vdd}} for hbt, vdd, temp in points]},
            ana, latch_offset_measurements(reverse), OFFSET_TIMEOUT_S, osdi_preload=OFFSET_OSDI)
        r["monte_carlo"] = {"n": n, "seed": OFFSET_MC_SEED, "vary": "mismatch", "seed_scope": "point"}
        r["batch"] = {"job_ceiling_check": "split"}
        return r

    indep = ngspice_request(
        "hbt_mismatch_indep.sp", HBT_LIB,
        {"process": [{"name": "hbt_typ", "sections": [_offset_sections("hbt_typ", True)[0]]}],
         "temperature_c": [27]},
        {"kind": "dc", "args": "Vdmy 0 1m 1m"},
        [{"name": "hbt_indep_ic%d" % k, "unit": "A", "spice": ".meas dc hbt_indep_ic%d find i(Vc%d) at=0" % (k, k)}
         for k in range(1, 5)], 60)
    indep["monte_carlo"] = {"n": 24, "seed": OFFSET_MC_SEED, "vary": "mismatch", "seed_scope": "point"}
    requests = {
        "latch_offset": (latch_offset_body(),
                         req("latch_offset.sp", typ if debug else OFFSET_CORNERS, OFFSET_MC_N)),
        "latch_offset_ka": (latch_offset_body(known_answer=True),
                            req("latch_offset_ka.sp", typ, 8)),
        "latch_offset_nom": (None, req("latch_offset.sp", typ, 6, mismatch=False)),
        "latch_offset_rev": (latch_offset_body(reverse=True),
                             req("latch_offset_rev.sp", typ if debug else OFFSET_CORNERS, 2, reverse=True)),
        "latch_offset_nom_rev": (None, req("latch_offset_rev.sp", typ, 6, mismatch=False, reverse=True)),
        "hbt_mismatch_indep": (hbt_mismatch_indep_body(), indep),
    }
    if debug:
        for _, request in requests.values():
            request["monte_carlo"]["n"] = 1
            request["options"]["threads_per_worker"] = 1
    return requests


def hbt_mismatch_indep_body():
    """Four npn13G2 at one bias point, each with its own collector source: the
    per-instance independence check of the HBT mismatch draw (issue #457)."""
    L = ["* HBT mismatch independence probe (issue #457): four npn13G2 Nx=2 at one bias, each",
         "* with its own base and collector source, so the ratio of any two collector currents",
         "* moves from draw to draw only if every instance draws its own area factor.",
         "* Simulated, never measured."]
    for k in range(1, 5):
        L += ["Vb%d b%d 0 0.78" % (k, k), "Vc%d c%d 0 1.0" % (k, k),
              "XQ%d c%d b%d 0 0 npn13G2 Nx=2" % (k, k, k)]
    L.append("Vdmy dmy 0 0")
    return "\n".join(L) + "\n"


def stage_offset_inputs(dest):
    """Freeze the exact submitted requests and verify each deck against its sources before dispatch."""
    dest.mkdir()
    rx = Path(SIM).resolve()
    copyfile(Path(NET) / "latch_cml.spice", dest / "latch_cml.spice")
    copyfile(rx.parent / "pdk.json", dest / "pdk.json")
    for stem, (body, request) in latch_offset_requests().items():
        path = dest / f"{stem}.request.json"
        copyfile(rx / path.name, path)
        if json.loads(path.read_bytes()) != request:
            raise ValueError(f"{path.name} is stale. Regenerate it with gen_requests.py")
        if body is not None:
            deck = dest / request["netlist"]
            copyfile(rx / deck.name, deck)
            if deck.read_bytes() != body.encode():
                raise ValueError(f"{deck.name} is stale. Regenerate it with gen_requests.py")


def stage_rppd_inputs(dest):
    """Submit the archived request itself, with the deck path relative to the record."""
    rx = Path(SIM).resolve()
    for name, (body, request) in rppd_requests().items():
        path = rx / f"{name}.request.json"
        if json.loads(path.read_bytes()) != request or (rx / request["netlist"]).read_bytes() != body.encode():
            raise ValueError(f"{name} is stale. Regenerate it with gen_requests.py")
        request["netlist"] = "../../" + request["netlist"]
        write_request(dest, name, request)


def main(argv):
    if argv[1:2] in (["--stage-offset"], ["--stage-rppd"]):
        if len(argv) != 3:
            sys.exit(f"usage: gen_requests.py {argv[1]} OUTDIR")
        stage = stage_offset_inputs if argv[1] == "--stage-offset" else stage_rppd_inputs
        try:
            stage(Path(argv[2]))
        except (OSError, ValueError) as exc:
            sys.exit(f"gen_requests.py: {exc}")
        return 0
    debug = len(argv) > 1 and argv[1] == "--debug"
    out = argv[2] if debug else SIM
    os.makedirs(out, exist_ok=True)
    units = corner_axes(debug)
    mos_units = mos_corner_axes(debug)
    op_lines, op_meas = ctle_op_meas()
    tran_lines, tran_meas = ctle_tran_meas()
    lat_lines, lat_meas = latch_meas()
    files = {
        "ctle_ac": (ctle_body(), {"kind": "ac", "args": "lin 300 1e8 3e10"}, ctle_ac_meas()),
        "ctle_op": (ctle_op_body(op_lines), {"kind": "dc", "args": "Vdmy 0 1m 1m"}, op_meas),
        "ctle_tran": (ctle_tran_body(tran_lines), {"kind": "tran", "args": "2p 7.1n"}, tran_meas),
        "pad_ac": (pad_body(), {"kind": "ac", "args": "lin 300 1e8 3e10"}, pad_meas()),
        "r9_sdd11": (r9_body(), R9_AC, r9_meas()),
        "latch_regen": (latch_body(lat_lines), {"kind": "tran", "args": "2p 3n 0 0.1p"}, lat_meas),
        "latch_regen_mc": (latch_mc_body(lat_lines), {"kind": "tran", "args": "2p 3n 0 0.1p"},
                           bound_to_data_period(lat_meas)),
        "ctle_tran_mc": (ctle_mc_body(tran_lines), {"kind": "tran", "args": "2p 7.1n"}, tran_meas),
        "lvl_cml2cmos": (lvl_body(), {"kind": "tran", "args": "2p 3n 0 0.5p"}, lvl_meas()),
    }
    # 16 CTLE copies at 7.1 ns is a much larger transient deck than
    # latch_regen; give it a longer per-unit timeout than the default 120 s.
    timeouts = {"ctle_tran": {"timeout_s": 1800}}
    rel = os.path.relpath(NET, out)
    for name, (body, ana, meas) in files.items():
        if name == "lvl_cml2cmos":
            req = request(name + ".sp", ana, meas, mos_units,
                          {"timeout_s": 75, "osdi_preload": OSDI}, lib=MOS_LIB)
        elif name == "r9_sdd11":
            # 81 units of a 60 s timeout would exceed the batch fleet's whole-job ceiling
            # (3600 s) as one job: 27 per job keeps each under it.
            req = request(name + ".sp", ana, meas, r9_corners(debug), {"timeout_s": 60})
            req["batch"] = {"max_units_per_job": 27}
        elif name == "latch_regen_mc":
            # 27 corners x R3_MC_N samples; a unit runs 15 s on the fleet (latch_regen record).
            req = mc_request(name, ana, meas, mc_corner_axes(debug), 60, debug)
        elif name == "ctle_tran_mc":
            # the +10 % supply row x R3_MC_N samples; a unit runs 12-25 s on the fleet.
            req = mc_request(name, ana, meas, mc_corner_axes(debug, plus10_only=True), 120, debug)
        else:
            req = request(name + ".sp", ana, meas, units, timeouts.get(name))
        write_pair(out, name, body.replace("../../design/rx/netlists", rel), req)
    for name, (body, req) in latch_offset_requests(debug=debug).items():
        if body is None:
            write_request(out, name, req)       # nominal controls reuse the corresponding mismatch deck
        else:
            write_pair(out, name, body, req)
    for name, (body, req) in rppd_requests(debug).items():
        write_pair(out, name, body.replace("../../design/rx/netlists", rel), req)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
