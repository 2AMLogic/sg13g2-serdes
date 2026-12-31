"""Grade this record: python3 -I grade.py [reports.zip]

Writes switching.csv and r3.csv beside this file and prints the summary.
An alternate archive can supply just the six reports. Grade them against the
decks and requests in this record's reports.zip.
"""

import csv
import hashlib
import json
import math
import sys
from itertools import product
from operator import itemgetter
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
TARGET_V, CEILING_V = 0.033, 1.32
CELL = {"base": "baseline", "cand": "candidate"}
WAVE = {"t": "20ps", "s": "sine"}
SAMPLES = {"ss_wcs": (290, 295, 300, 305), "sf_typ": (170, 175, 180)}


def checked_corners(inputs, reports, stem):
    """Bind a report to its deck and return its corners in requested order."""
    def archived(name):
        data = inputs.read(name)
        if name in reports.namelist() and reports.read(name) != data:
            raise ValueError(f"{name}: replay input differs from the recorded input")
        return data

    request = json.loads(archived(f"{stem}.request.json"))
    if request["netlist"] != f"{Path(stem).name}.sp":
        raise ValueError(f"{stem}: request names a different deck")
    digest = hashlib.sha256(archived(f"{stem}.sp")).hexdigest()
    report = json.loads(reports.read(f"{stem}.report.json"))
    if (report["environment"]["netlist_sha256"] != digest
            or report["provenance"]["input"]["content_hash"] != f"sha256:{digest}"):
        raise ValueError(f"{stem}: report deck digest differs from the archived netlist")

    axes = request["corners"]
    # Each of these requests uses a single solver setting for every PVT point.
    options = {}
    for name, values in sorted(axes.get("options", {}).items()):
        options[name], = values
    suffix = "/options:" + ",".join(f"{k}={v:g}" for k, v in options.items()) if options else ""
    processes = [p["name"] for p in axes["process"]]
    expected = {
        f"{p}/{vdd:.3f}V/{temp:g}C{suffix}": (p, {"vdd": vdd}, temp, options)
        for p, vdd, temp in product(processes, axes["supply_v"]["vdd"], axes["temperature_c"])
    }
    found = {}
    for corner in report["corners"]:
        cid = corner["corner_id"]
        point = (corner["process"], corner["supply_v"], corner["temperature_c"], corner.get("options", {}))
        if point != expected.get(cid):
            raise ValueError(f"{stem}: unexpected corner {cid} with settings {point}")
        if cid in found:
            raise ValueError(f"{stem}: duplicate corner {cid}")
        found[cid] = corner
    missing = expected.keys() - found.keys()
    if missing:
        raise ValueError(f"{stem}: missing corners: {', '.join(sorted(missing))}")
    if report["corner_count"] != len(found):
        raise ValueError(f"{stem}: corner_count disagrees with the requested grid")
    return [found[cid] for cid in expected]


def measurements(corner):
    values = {}
    for measurement in corner["measurements"]:
        name, value = measurement["name"], measurement["value"]
        if (name in values or measurement["status"] not in ("pass", "fail")
                or type(value) not in (float, int) or not math.isfinite(value)):
            value = None
        values[name] = value
    return values


def grid_rows(cell, wave, corners):
    for corner in corners:
        v = measurements(corner)
        process, supply, temp = corner["corner_id"].split("/")
        highs = [v.get(f"sw400_max_{i:02}") for i in range(20)]
        lows = [v.get(f"sw400_min_{i:02}") for i in range(20)]
        vc = [v.get("vc_max_mux_outp"), v.get("vc_max_mux_outn")]
        row = dict(cell=CELL[cell], waveform=WAVE[wave], process=process,
                   supply=supply, temp=temp, status="open")
        if None not in highs and None not in lows:
            passed = sum(h >= TARGET_V and l <= -TARGET_V for h, l in zip(highs, lows))
            worst = min(min(highs), -max(lows))
            row.update(cycles_ok=passed, worst_peak_mv=1000 * worst, margin_mv=1000 * (worst - TARGET_V))
        if None not in vc:
            row.update(vc_outp_v=vc[0], vc_outn_v=vc[1], vc_margin_mv=1000 * (CEILING_V - max(vc)))
            if "cycles_ok" in row:
                row["status"] = "pass" if row["cycles_ok"] == 20 and max(vc) <= CEILING_V else "miss"
        yield row


def r3_rows(setting, corners):
    for corner in corners:
        process = corner["process"]
        v = measurements(corner)
        for who, cell in (("b", "baseline"), ("c", "candidate")):
            for mv in SAMPLES[process]:
                peaks = [v.get(f"vc_{node}_{who}{mv}") for node in ("mp", "mn")]
                if None in peaks:
                    raise ValueError(f"{setting}: missing collector reading for {process}/{cell}/{mv}")
                yield dict(
                    cell=cell, process=process, mvpp_per_input=mv, setting=setting,
                    vc_outp_v=peaks[0], vc_outn_v=peaks[1], margin_mv=1000 * (CEILING_V - max(peaks)),
                )


def dump(name, fields, rows, margin_digits):
    digits = {"worst_peak_mv": 4, "margin_mv": margin_digits, "vc_outp_v": 5,
              "vc_outn_v": 5, "vc_margin_mv": 2}
    with open(HERE / name, "w", newline="") as out:
        writer = csv.DictWriter(out, fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f"{v:.{digits[k]}f}" if k in digits else v for k, v in row.items()})


def main(path):
    saved = HERE / "reports.zip"
    with ZipFile(saved if saved.is_file() else path) as inputs, ZipFile(path) as reports:
        grid = [row for cell in CELL for wave in WAVE
                for row in grid_rows(cell, wave, checked_corners(inputs, reports, f"grid/{cell}-{wave}"))]
        r3 = [row for setting in ("base", "fine")
              for row in r3_rows(setting, checked_corners(inputs, reports, f"r3/r3-{setting}"))]
    dump("switching.csv", ["cell", "waveform", "process", "supply", "temp", "worst_peak_mv",
                           "margin_mv", "cycles_ok", "vc_outp_v", "vc_outn_v",
                           "vc_margin_mv", "status"], grid, margin_digits=4)
    dump("r3.csv", list(r3[0]), r3, margin_digits=2)
    for cell in CELL.values():
        for wave in WAVE.values():
            rows = [r for r in grid if (r["cell"], r["waveform"]) == (cell, wave)]
            done = [r for r in rows if r["status"] != "open"]
            summary = (f"units={len(rows)} pass={sum(r['status'] == 'pass' for r in done)} "
                       f"open={len(rows) - len(done)}")
            if done:
                worst = min(done, key=itemgetter("margin_mv"))
                vc = min(done, key=itemgetter("vc_margin_mv"))
                summary += " worst={margin_mv:.4f}mV@{process}/{supply}/{temp}".format_map(worst)
                summary += " vc_margin={vc_margin_mv:.2f}mV@{process}/{supply}/{temp}".format_map(vc)
            print(cell, wave, summary)
        rows = [r for r in r3 if r["cell"] == cell]
        worst = min(rows, key=itemgetter("margin_mv"))
        print(cell, "r3", f"samples={len(rows)} over={sum(r['margin_mv'] < 0 for r in rows)}",
              f"worst={worst['margin_mv']:.2f}mV@{worst['process']}/{worst['mvpp_per_input']}/{worst['setting']}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else HERE / "reports.zip")
