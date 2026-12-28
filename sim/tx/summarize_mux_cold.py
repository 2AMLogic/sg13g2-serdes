"""Print the per-swing CSV from the cold mux record's inputs-and-reports.zip."""

import csv
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile


def summarize(archive, output):
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        (
            "run",
            "input_mVpp_per_side",
            "weakest_high_mV",
            "weakest_low_mV",
            "margin_to_33mV",
            "passing_cycles_of_20",
        )
    )
    for path in sorted(archive.namelist()):
        if not (path.startswith("cold/") and path.endswith(".report.json")):
            continue
        stem = path.removesuffix(".report.json")
        report = json.loads(archive.read(path))
        req = json.loads(archive.read(stem + ".request.json"))
        deck = archive.read("cold/" + req["netlist"])
        if hashlib.sha256(deck).hexdigest() != report["environment"]["netlist_sha256"]:
            raise ValueError(f"Deck hash mismatch for {stem}")
        (corner,) = report["corners"]
        if corner["corner_id"].split("/options:")[0] != "ss_wcs/1.080V/-40C":
            raise ValueError(f"Unexpected corner {corner['corner_id']}")
        values = {m["name"]: m["value"] for m in corner["measurements"]}
        for card in req["measurements"]:
            if not card["name"].endswith("_max_00"):
                continue
            prefix = card["name"].split("_")[0]
            highs = [values[f"{prefix}_max_{i:02}"] for i in range(20)]
            lows = [values[f"{prefix}_min_{i:02}"] for i in range(20)]
            limit = card["limits"]["min"]
            margin = min(min(highs), -max(lows)) - limit
            passed = sum(h >= limit and l <= -limit for h, l in zip(highs, lows))
            writer.writerow(
                (
                    Path(stem).name,
                    prefix.removeprefix("sw"),
                    f"{1000 * min(highs):.4f}",
                    f"{1000 * max(lows):.4f}",
                    f"{1000 * margin:.4f}",
                    passed,
                )
            )


if __name__ == "__main__":
    with ZipFile(sys.argv[1]) as archive:
        summarize(archive, sys.stdout)
