"""Write the decks and requests of this record.

python3 -I make_requests.py <out-dir>      (from any directory inside the repo)

grid/{base,cand}-{t,s}: 405 units each (t = 20 ps linear edges, s = 5 GHz sinusoid).
r3/r3-{base,fine}: the #249/#338 interior-drive collector samples at 1.32 V, -40 C, both
cells and all seven drives as independent instances in one deck (ss_wcs and sf_typ).
"cand" inlines the netlists of the working tree; "base" is the same deck with the
XMP1 / XMN1 widths put back to the 30b4148a values (12u -> 8u, 6u -> 4u).
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "sim" / "tx"))
import make_tb as tb  # noqa: E402
import mux_cold  # noqa: E402

SINE = (
    ("pulse(0.4 0.8 0 20p 20p 80p 2e-10)", "sin(0.6 0.2 5e9)"),
    ("pulse(0.8 0.4 0 20p 20p 80p 2e-10)", "sin(0.6 -0.2 5e9)"),
)


def baseline(deck):
    for device, new, old in (("XMP1", "12u", "8u"), ("XMN1", "6u", "4u")):
        deck, n = re.subn(rf"(?m)^({device}[ab] .*?\bw=){new} ", rf"\g<1>{old} ", deck)
        if n != 2:
            raise ValueError(f"Recheck the baseline rewrite of {device}")
    return deck


DRIVES_MV = (170, 175, 180, 290, 295, 300, 305)  # sf_typ first three, ss_wcs the rest
R3_PROCESSES = ("ss_wcs", "sf_typ")


def deck_at(mv):
    return tb.mux_deck(mv / 1000)


def r3_deck(make):
    """One deck with an independent bias + mux + predriver per (cell, drive) pair.

    Only Vdd is shared (ideal source). Instance suffix: <c|b><drive in mV>.
    """
    text = make(DRIVES_MV[0])
    cut = text.rindex(".ends") + text[text.rindex(".ends"):].index("\n") + 1
    head, lines = text[:cut], []
    # base copy of the mux subckt under its own name
    mux = re.search(r"(?ms)^\.subckt mux2to1_cml .*?^\.ends[^\n]*\n", head).group(0)
    head += baseline(mux).replace(".subckt mux2to1_cml ", ".subckt mux_base ")
    ics = []
    for who, cell in (("c", "mux2to1_cml"), ("b", "mux_base")):
        for mv in DRIVES_MV:
            k = f"{who}{mv}"
            lo, hi = 0.6 - mv / 2000, 0.6 + mv / 2000
            lines += [
                f"Vckp{k} ckp{k} 0 pulse({lo:.4g} {hi:.4g} 0 20p 20p 80p 2e-10)",
                f"Vckn{k} ckn{k} 0 pulse({hi:.4g} {lo:.4g} 0 20p 20p 80p 2e-10)",
                f"Bdap{k} dap{k} 0 V='v(vdd)'", f"Bdan{k} dan{k} 0 V='v(vdd)-0.3'",
                f"Bdbp{k} dbp{k} 0 V='v(vdd)-0.3'", f"Bdbn{k} dbn{k} 0 V='v(vdd)'",
                f"Xbias{k} vdd 0 vbn{k} bias",
                f"Xmux{k} vdd 0 ckp{k} ckn{k} dap{k} dan{k} dbp{k} dbn{k} mp{k} mn{k} {cell}",
                f"Xprem{k} vdd 0 mp{k} mn{k} vbn{k} pp{k} pn{k} predriver",
                f"Cpp{k} pp{k} 0 20f", f"Cpn{k} pn{k} 0 20f",
            ]
            ics.append(f".ic v(vbn{k})=0.9 " + " ".join(
                f"v(xmux{k}.{n})=0.55" for n in ("nca", "mida", "ncb", "midb")))
    return head + "\n".join(lines + ics) + "\n"


def r3_request(setting):
    part = {"base": "base", "fine": "tmax0p1"}[setting]
    req = tb.vc_request(part)
    processes = tb.mos_request("mux2to1_cml")["corners"]["process"]
    req["corners"]["process"] = [p for p in processes if p["name"] in R3_PROCESSES]
    req["corners"]["temperature_c"] = [-40]
    if setting == "fine":
        ladder = req["corners"]["options"]
        for key in ladder:
            ladder[key] = [ladder[key][2]]
    req["measurements"] = [
        tb.mos_mm(f"vc_{node}_{who}{mv}",
                  f".meas tran vc_{node}_{who}{mv} max v({node}{who}{mv}) from=6e-09 to=1e-08")
        for who in "cb" for mv in DRIVES_MV for node in ("mp", "mn")]
    req["options"]["timeout_s"] = 3000
    req["backend"] = "batch"
    return req


def write(out, stem, deck, req):
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{stem}.sp").write_text(deck)
    req = dict(req, netlist=f"{stem}.sp")
    (out / f"{stem}.request.json").write_text(json.dumps(req, indent=1) + "\n")


def grid_request():
    _, deck, req = mux_cold.inputs("control", True)
    lib = "libs.tech/ngspice/models/corner%s.lib"
    req["corners"]["process"] = [
        {"name": f"{m}.{h}.{r}", "sections": [
            {"lib": lib % kind, "section": section}
            for kind, section in (("MOSlv", f"mos_{m}"), ("HBT", f"hbt_{h}"),
                                  ("CAP", f"cap_{r}"), ("RES", f"res_{r}"))]}
        for m in ("tt", "ss", "ff", "sf", "fs")
        for h in ("typ", "bcs", "wcs")
        for r in ("typ", "bcs", "wcs")
    ]
    return deck, req


def main(out):
    deck, req = grid_request()
    for who, text in (("cand", deck), ("base", baseline(deck))):
        write(out / "grid", f"{who}-t", text, req)
        sine = text
        for old, new in SINE:
            if sine.count(old) != 1:
                raise ValueError(f"Clock source not found: {old}")
            sine = sine.replace(old, new)
        write(out / "grid", f"{who}-s", sine, req)
    for setting in ("base", "fine"):
        write(out / "r3", f"r3-{setting}", r3_deck(deck_at), r3_request(setting))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
