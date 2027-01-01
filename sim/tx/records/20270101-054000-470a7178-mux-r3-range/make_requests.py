"""Fixed-drive production TX mux sweeps for #338. Run at this record's commit."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import make_tb as tb
from mos_corners import RES_LIB
from mux_cold import cycle_measurements
from mux_r3_swing import SETTINGS

CORNERS = ("typ", "bcs", "wcs")
PROCESSES = list(product(("tt", "ss", "ff", "sf", "fs"), CORNERS, CORNERS))


def process(mos, hbt, res):
    # As in #520, vary RES independently of HBT. CAP stays with RES.
    return {"name": f"{mos}.{hbt}.{res}", "sections": [
        {"lib": tb.MOS_LIB, "section": f"mos_{mos}"},
        {"lib": tb.HBT_LIB, "section": f"hbt_{hbt}"},
        {"lib": tb.CAP_LIB, "section": f"cap_{res}"},
        {"lib": RES_LIB, "section": f"res_{res}"},
    ]}


def request(mv, setting="base"):
    part, rung = SETTINGS[setting]
    req = tb.vc_request(part)
    if rung is not None:
        for key, ladder in req["corners"]["options"].items():
            req["corners"]["options"][key] = [ladder[rung]]
    # Keep both half windows. Fixed-threshold edge timing can be undefined
    # at low drive, so test switching directly on every settled cycle.
    cards = [m for m in tb.mux_meas()
             if m["name"].startswith(("vc_max_", "vce_max_", "vbe_rev_max_", "out_diff_"))]
    cards.extend(m for m in req["measurements"] if m["name"].endswith(("_p2", "_p3")))
    cards.extend(cycle_measurements(mv, 6000))
    req["measurements"] = cards
    return req


# Seven formerly marginal points, both old peaks, and the high-drive
# corner with the least headroom in #520. PVT order is MOS.HBT.RES, °C.
SAMPLES = {
    ("ss.wcs.wcs", -40): (100, 200, 300),
    ("sf.typ.typ", -40): (100, 175, 200),
    ("fs.typ.typ", -40): (200,),
    ("tt.typ.typ", -40): (200,),
    ("ss.wcs.wcs", 27): (200,),
    ("ss.bcs.bcs", -40): (400,),
}
# Complete the old 5 mV peak brackets, repeat the highest collector
# point at each full-grid drive, and refine the interior and endpoint peaks.
EXTRA = {
    ("ss.wcs.wcs", -40): (290, 295, 305),
    ("sf.typ.typ", -40): (170, 180),
    ("ff.bcs.wcs", -40): (100,),
    ("ff.wcs.bcs", -40): (125, 150),
    ("sf.wcs.bcs", -40): (175, 200),
    ("sf.bcs.bcs", -40): (225, 250, 275, *range(300, 351, 5)),
    ("ss.bcs.bcs", -40): (350, 375, 390, 395),
}


def targeted(mode, proc, temp, mv):
    req = request(mv, mode if mode in SETTINGS else "base")
    p = process(*proc.split("."))
    if mode not in SETTINGS:
        # Only the RES section changes. In particular res_typ_stat has
        # nominal sheet centres even when the deterministic RES was wcs.
        res = p["sections"][-1]
        if mode == "mismatch":
            res["section"] += "_mismatch"
        elif mode == "process":
            res["section"] = "res_typ_stat"
        req["monte_carlo"] = dict(n=8 if mode == "control" else 100, seed=20270101,
                                  seed_mode="sequential",
                                  vary="process" if mode == "process" else "mismatch")
    req["corners"].update(process=[p], supply_v={"vdd": [1.32]}, temperature_c=[temp])
    return f"{mode}-{mv}-{proc}-{temp}C", mv, req


def cases():
    for mv in range(100, 401, 5):
        req = request(mv)
        req["corners"].update(process=[process(*p) for p in PROCESSES],
                              supply_v={"vdd": tb.SUPPLY_V if mv % 25 == 0 else [1.32]},
                              temperature_c=tb.TEMPERATURE_C)
        yield f"base-{mv}", mv, req

    for points, modes in ((SAMPLES, ("control", "mismatch", "process", "medium", "fine")),
                          (EXTRA, ("medium", "fine"))):
        for (proc, temp), drives in points.items():
            for mv, mode in product(drives, modes):
                yield targeted(mode, proc, temp, mv)


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    for name, mv, req in cases():
        req["netlist"] = name + ".sp"
        tb.write_pair(out, name, tb.mux_deck(mv / 1000), req)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
