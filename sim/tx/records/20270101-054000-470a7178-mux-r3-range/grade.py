"""Regrade the #338 archive, or a directory of replayed klt reports, into a fresh directory."""

import argparse
import csv
import hashlib
import json
import math
import statistics
from collections import Counter
from itertools import product
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
CEILING = 1.320
# Bind the full set of request names, solver cards, model sections, limits and
# production decks even when the design generators subsequently change.
INPUT_SHA256 = "152f7f8c10b038a4884952f43f59fc60e688027c56409749971dbf5995e7efac"


def inputs(archive, replay):
    digest = hashlib.sha256()
    names = archive.namelist()
    if len(names) != len(set(names)):
        raise ValueError("duplicate archive member")
    stems = sorted(n.removesuffix(".request.json") for n in names if n.endswith(".request.json"))
    for stem in stems:
        for suffix in (".request.json", ".sp"):
            name = stem + suffix
            data = archive.read(name)
            if replay and (replay / name).read_bytes() != data:
                raise ValueError(f"{name}: replay input differs from this record")
            digest.update(data)
    if digest.hexdigest() != INPUT_SHA256:
        raise ValueError("missing or changed sweep input")
    return stems


def names_deck(source, name):
    """klt gives a null path to a deck outside the repository. Its digests still bind it."""
    if source["path"] is None:
        return source["scope"] == "external"
    return Path(source["path"]).name == name


def checked_corners(stem, request, deck, report):
    """Require exactly one result for each requested corner, solver setting and seed."""
    env = report["environment"]
    sha = hashlib.sha256(deck).hexdigest()
    if (request["netlist"] != stem + ".sp" or not names_deck(report["netlist"], stem + ".sp")
            or env["netlist_sha256"] != sha or report["provenance"]["input"]["content_hash"] != "sha256:" + sha):
        raise ValueError(f"{stem}: wrong deck")
    axes = request["corners"]
    options = {}
    for key, values in sorted(axes.get("options", {}).items()):
        options[key], = values
    suffix = "/options:" + ",".join(f"{k}={v:g}" for k, v in options.items()) if options else ""
    mc = request.get("monte_carlo", {})
    if bool(mc) != bool(env.get("monte_carlo")) or any(env["monte_carlo"][k] != v for k, v in mc.items()):
        raise ValueError(f"{stem}: wrong Monte Carlo settings")
    expected = {}
    for p, vdd, temp, i in product(axes["process"], axes["supply_v"]["vdd"], axes["temperature_c"],
                                   range(mc.get("n", 1))):
        cid = f"{p['name']}/{vdd:.3f}V/{temp:g}C{suffix}" + (f"/mc{i}" if mc else "")
        expected[cid] = (p["name"], {"vdd": vdd}, temp, i if mc else None, mc["seed"] + i if mc else None)
    if report["corner_count"] != len(expected) or report["status"] not in ("pass", "fail"):
        raise ValueError(f"{stem}: incomplete report")
    for c in report["corners"]:
        cid = c["corner_id"]
        sample = c.get("monte_carlo") or {}
        actual = (c["process"], c["supply_v"], c["temperature_c"], sample.get("sample_index"), sample.get("seed"))
        if actual != expected.pop(cid, None) or c.get("options", {}) != options:
            raise ValueError(f"{stem}: unexpected or duplicate corner {cid}")
        if c["status"] not in ("pass", "fail") or c["engine_exit_code"] != 0:
            raise ValueError(f"{stem}: incomplete solve at {cid}")
        yield c
    if expected:
        raise ValueError(f"{stem}: missing corner {next(iter(expected))}")


def grade(stem, cards, corner):
    mode, drive, *_ = stem.split("-")
    v = {}
    for m in corner["measurements"]:
        name, value = m["name"], m["value"]
        if (name in v or m["status"] not in ("pass", "fail") or m["unit"] != "V"
                or type(value) not in (int, float) or not math.isfinite(value)):
            raise ValueError(f"{stem}: invalid {name} at {corner['corner_id']}")
        v[name] = value
    if v.keys() != cards:
        raise ValueError(f"{stem}: unexpected or missing measurements at {corner['corner_id']}")
    # klt's overall verdict includes switching. A low-swing miss still
    # provides a valid stress measurement. Grade the unrounded values.
    peaks = [min(v[f"sw{drive}_max_{i:02}"], -v[f"sw{drive}_min_{i:02}"]) for i in range(20)]
    p, n, p2, n2, p3, n3 = [v[f"vc_max_mux_out{side}{window}"]
                             for window in ("", "_p2", "_p3") for side in "pn"]
    vce = max(v[f"vce_max_mux_{q}"] for q in ("a1", "a2", "b1", "b2"))
    vbe = max(v[f"vbe_rev_max_mux_{q}"] for q in ("a1", "a2", "b1", "b2"))
    return dict(mode=mode, mvpp=int(drive), process=corner["process"], vdd=corner["supply_v"]["vdd"],
                temp_c=corner["temperature_c"], seed=(corner.get("monte_carlo") or {}).get("seed", ""),
                outp_v=p, outn_v=n, margin_mv=1000 * (CEILING - max(p, n)),
                p_6_8_v=p2, n_6_8_v=n2, p_8_10_v=p3, n_8_10_v=n3,
                half_delta_mv=1000 * max(abs(p2 - p3), abs(n2 - n3)), vce_v=vce, reverse_vbe_v=vbe,
                stress_ok=int(max(p, n) <= CEILING and vce <= 1.4 and vbe <= 1.0),
                swing_mvpp=1000 * (v["out_diff_max"] - v["out_diff_min"]),
                cycles_ok=sum(x >= 0.033 for x in peaks), switch_margin_mv=1000 * (min(peaks) - 0.033))


def read(archive, replay):
    diagnostics = Counter()
    for stem in inputs(archive, replay):
        req = json.loads(archive.read(stem + ".request.json"))
        path = stem + ".report.json"
        report = json.loads((replay / path).read_bytes() if replay else archive.read(path))
        limits = {m["name"]: m.get("limits") for m in req["measurements"]}
        if {m["name"]: m.get("limits") for m in report["measurements"]} != limits:
            raise ValueError(f"{stem}: wrong measurements or limits")
        for c in checked_corners(stem, req, archive.read(stem + ".sp"), report):
            diagnostics.update(d["code"] for d in c["diagnostics"])
            yield grade(stem, limits.keys(), c)
    print("Diagnostics", dict(diagnostics))


def summaries(rows):
    base, groups, draws = {}, {}, {}
    for row in rows:
        key = (row["mvpp"], row["process"], row["temp_c"])
        mode = row["mode"]
        if mode == "base":
            base.setdefault(row["mvpp"], []).append(row)
        elif mode not in ("medium", "fine"):
            draws.setdefault((key, mode), []).append(row)
            continue
        if row["vdd"] == 1.32:
            groups.setdefault(key, {})[mode] = row

    drives, regressions, populations = [], [], []
    for mv, grid in sorted(base.items()):
        peak = min(grid, key=lambda r: r["margin_mv"])
        drives.append(dict(mvpp=mv, points=len(grid), stress_ok=sum(r["stress_ok"] for r in grid),
                           peak_process=peak["process"], vdd=peak["vdd"], temp_c=peak["temp_c"],
                           outp_v=peak["outp_v"], outn_v=peak["outn_v"], margin_mv=peak["margin_mv"],
                           swing_at_peak_mvpp=peak["swing_mvpp"], max_vce_v=max(r["vce_v"] for r in grid),
                           max_reverse_vbe_v=max(r["reverse_vbe_v"] for r in grid),
                           switching_ok=sum(r["cycles_ok"] == 20 for r in grid),
                           worst_switch_margin_mv=min(r["switch_margin_mv"] for r in grid)))
    for key, group in sorted(groups.items()):
        if set(group) == {"base"}:
            continue
        spreads = {}
        for side in ("outp", "outn"):
            vs = [r[side + "_v"] for r in group.values()]
            spreads[side + "_spread_mv"] = 1000 * (max(vs) - min(vs))
        for mode in ("base", "medium", "fine"):
            regressions.append(dict(group[mode], **spreads))
    for ((mv, proc, temp), mode), samples in sorted(draws.items()):
        entry = dict(mvpp=mv, process=proc, temp_c=temp, mode=mode, n=len(samples),
                     min_margin_mv=min(r["margin_mv"] for r in samples))
        for side in ("outp", "outn"):
            vs = [r[side + "_v"] for r in samples]
            for f in (min, statistics.mean, statistics.stdev, max):
                entry[f"{side}_{f.__name__}_v"] = f(vs)
        populations.append(entry)
    return {"drives": drives, "regression": regressions, "resistors": populations}


def write(out, name, rows):
    with (out / (name + ".csv")).open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 9) if isinstance(v, float) else v for k, v in row.items()})


def main(out, replay=None):
    with ZipFile(HERE / "reports.zip") as archive:
        rows = list(read(archive, replay))
    tables = summaries(rows)
    out.mkdir(parents=True, exist_ok=True)
    for name, data in dict(peaks=rows, **tables).items():
        write(out, name, data)
    misses = sum(1 - r["stress_ok"] for r in rows)
    worst = min(rows, key=lambda r: r["margin_mv"])
    spread = max(max(r["outp_spread_mv"], r["outn_spread_mv"]) for r in tables["regression"])
    print(f"{len(rows)} runs, {misses} stress misses, minimum collector margin {worst['margin_mv']:.2f} mV")
    print(f"Worst point {worst['mode']} {worst['mvpp']} mVpp, {worst['process']}, "
          f"{worst['vdd']} V, {worst['temp_c']} C, outp {worst['outp_v']} V, outn {worst['outn_v']} V")
    print(f"Maximum half-window change {max(r['half_delta_mv'] for r in rows):.2f} mV, "
          f"maximum solver spread {spread:.2f} mV")
    print(f"{sum(r['cycles_ok'] < 20 for r in rows)} runs missed the separate switching screen")
    return 3 if misses else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--replay", type=Path, help="directory with the same decks and requests and fresh *.report.json")
    args = parser.parse_args()
    raise SystemExit(main(args.out, args.replay))
