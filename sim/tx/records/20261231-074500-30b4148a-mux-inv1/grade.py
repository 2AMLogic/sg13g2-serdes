"""Grade this record from reports.zip: python3 -I grade.py [reports.zip]

Writes switching.csv and r3.csv beside this file and prints the summary.
Members: grid/{base,cand}-{t,s}.report.json and r3/r3-{base,fine}.report.json.
"""

import csv
import json
import sys
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
TARGET_V, CEILING_V = 0.033, 1.32
CELL = {"base": "baseline", "cand": "candidate"}
WAVE = {"t": "20ps", "s": "sine"}
SAMPLES = {"ss_wcs": (290, 295, 300, 305), "sf_typ": (170, 175, 180)}


def grid_rows(cell, wave, report):
    for corner in report["corners"]:
        v = {m["name"]: m["value"] for m in corner["measurements"]}
        process, supply, temp = corner["corner_id"].split("/")[:3]
        highs = [v.get(f"sw400_max_{i:02}") for i in range(20)]
        lows = [v.get(f"sw400_min_{i:02}") for i in range(20)]
        vc = [v.get("vc_max_mux_outp"), v.get("vc_max_mux_outn")]
        if None in highs or None in lows or None in vc:
            yield dict(cell=CELL[cell], waveform=WAVE[wave], process=process,
                       supply=supply, temp=temp, status="open")
            continue
        passed = sum(h >= TARGET_V and l <= -TARGET_V for h, l in zip(highs, lows))
        worst = min(min(highs), -max(lows))
        yield dict(
            cell=CELL[cell], waveform=WAVE[wave], process=process, supply=supply,
            temp=temp, worst_peak_mv=f"{1000 * worst:.4f}",
            margin_mv=f"{1000 * (worst - TARGET_V):.4f}", cycles_ok=passed,
            vc_outp_v=f"{vc[0]:.5f}", vc_outn_v=f"{vc[1]:.5f}",
            vc_margin_mv=f"{1000 * (CEILING_V - max(vc)):.2f}",
            status="pass" if passed == 20 else "miss",
        )


def r3_rows(setting, report):
    for corner in report["corners"]:
        process = corner["corner_id"].split("/")[0]
        v = {m["name"]: m["value"] for m in corner["measurements"]}
        for who, cell in (("b", "baseline"), ("c", "candidate")):
            for mv in SAMPLES[process]:
                peaks = [v[f"vc_{node}_{who}{mv}"] for node in ("mp", "mn")]
                yield dict(
                    cell=cell, process=process, mvpp_per_input=mv, setting=setting,
                    vc_outp_v=f"{peaks[0]:.5f}", vc_outn_v=f"{peaks[1]:.5f}",
                    margin_mv=f"{1000 * (CEILING_V - max(peaks)):.2f}",
                )


def dump(name, fields, rows):
    with open(HERE / name, "w", newline="") as out:
        writer = csv.DictWriter(out, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main(path):
    with ZipFile(path) as archive:
        def load(member):
            return json.loads(archive.read(member))

        grid = [row for cell in CELL for wave in WAVE
                for row in grid_rows(cell, wave, load(f"grid/{cell}-{wave}.report.json"))]
        r3 = [row for setting in ("base", "fine")
              for row in r3_rows(setting, load(f"r3/r3-{setting}.report.json"))]
    dump("switching.csv", ["cell", "waveform", "process", "supply", "temp", "worst_peak_mv",
                           "margin_mv", "cycles_ok", "vc_outp_v", "vc_outn_v",
                           "vc_margin_mv", "status"], grid)
    dump("r3.csv", list(r3[0]), r3)
    for cell in CELL.values():
        for wave in WAVE.values():
            rows = [r for r in grid if (r["cell"], r["waveform"]) == (cell, wave)]
            done = [r for r in rows if r["status"] != "open"]
            worst = min(done, key=lambda r: float(r["margin_mv"]))
            vc = min(done, key=lambda r: float(r["vc_margin_mv"]))
            key = lambda r: f"{r['process']}/{r['supply']}/{r['temp']}"
            print(cell, wave, f"units={len(rows)} pass={sum(r['status'] == 'pass' for r in rows)}",
                  f"open={len(rows) - len(done)}",
                  f"worst={worst['margin_mv']}mV@{key(worst)}",
                  f"vc_margin={vc['vc_margin_mv']}mV@{key(vc)}")
        rows = [r for r in r3 if r["cell"] == cell]
        worst = min(rows, key=lambda r: float(r["margin_mv"]))
        print(cell, "r3", f"samples={len(rows)} over={sum(float(r['margin_mv']) < 0 for r in rows)}",
              f"worst={worst['margin_mv']}mV@{worst['process']}/{worst['mvpp_per_input']}/{worst['setting']}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else HERE / "reports.zip")
