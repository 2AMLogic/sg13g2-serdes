"""Replay archived 1.320 V draws with whole-run, 0–2 ns and operating maxima.

See record.md for the campaign inputs, selected corners, draws and timesteps.
Outputs include the standalone deck, unedited log and per-card peaks for each draw.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import tarfile

INPUTS = Path(__file__).resolve().parents[1] / "20261215-165326-365d48c-mc/inputs.tar.gz"
CASES = {
    "latch-bcs": ("latch_regen_mc", "hbt_bcs", 125),
    "latch-typ": ("latch_regen_mc", "hbt_typ", 125),
    "ctle-wcs": ("ctle_tran_mc", "hbt_wcs", -40),
}
READING = re.compile(r"^(\w+)\s*=\s*([\d.eE+-]+)\s+at=\s*([\d.eE+-]+)\s*$", re.MULTILINE)


def summarize(rows, output):
    """Compute a separate distribution for each collector and time window."""
    completed = [r["peaks"] for r in rows if r["status"] == "complete"]
    with output.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["card", "n", "mean_V", "sample_sigma_V", "mean_plus_3sigma_V",
                         "peak_V", "draws_over_1p320V"])
        for card in sorted(completed[0] if completed else []):
            values = [r[card]["v"] for r in completed]
            mean = statistics.mean(values)
            sigma = statistics.stdev(values) if len(values) >= 2 else None
            writer.writerow([card, len(values), mean, sigma, mean + 3 * sigma if sigma is not None else None,
                             max(values), sum(v > 1.32 for v in values)])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reports", type=Path, help="directory containing the unpacked reports.tar.gz")
    p.add_argument("out", type=Path, help="new output directory for this case and timestep")
    p.add_argument("case", choices=CASES)
    p.add_argument("--draw", type=int, action="append", help="select a draw (default: entire corner)")
    p.add_argument("--step-ps", type=float, help="replace tmax (default: archived tran command)")
    p.add_argument("--jobs", type=int, default=1)
    args = p.parse_args()
    if args.step_ps is not None and not (math.isfinite(args.step_ps) and args.step_ps > 0):
        p.error("timestep must be positive and finite")
    bench, process, temp = CASES[args.case]
    with tarfile.open(INPUTS) as archive:
        req = json.load(archive.extractfile(f"sim/rx/{bench}.request.json"))
        body = archive.extractfile(f"sim/rx/{bench}.sp").read()
    with (args.reports / f"{bench}.report.json").open() as src:
        report = json.load(src)
    samples = [c for c in report["corners"] if c["process"] == process and c["temperature_c"] == temp
               and c["supply_v"]["vdd"] == 1.32]
    if args.draw is not None:
        samples = [c for c in samples if c["monte_carlo"]["sample_index"] in args.draw]
    if len(samples) != (len(set(args.draw)) if args.draw else report["environment"]["monte_carlo"]["n"]):
        p.error("archived draw selection is incomplete")
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "body.sp").write_bytes(body)
    models = Path(os.environ["PDK_ROOT"]).resolve() / "ihp-sg13g2/libs.tech/ngspice"
    sections = next(p["sections"] for p in req["corners"]["process"] if p["name"] == process)
    libs = [f'.lib "{models / "models" / Path(s["lib"]).name}" {s["section"]}' for s in sections]
    cards = [m for m in req["measurements"] if m["name"].endswith("_vc_max")]
    if bench == "ctle_tran_mc":
        cards = [next(m for m in cards if m["name"] == "ctle_hi_c7_xdh7_q1_vc_max")]
    tran = req["analysis"]["args"]
    tstep, stop = tran.split()[:2]
    if args.step_ps is not None:
        tran = f"{tstep} {stop} 0 {args.step_ps:g}p"

    measures, nodes = [], set()
    for card in cards:
        name, cmd = card["name"], card["spice"]
        nodes.add(cmd.split()[-1])
        measures.extend([cmd, cmd.replace(name, name + "_startup") + " from=0 to=2n",
                         cmd.replace(name, name + "_operating") + f" from=2n to={stop}"])

    def replay(sample):
        mc = sample["monte_carlo"]
        out = args.out / f"mc{mc['sample_index']}"
        out.mkdir()
        lines = [
            f"* {sample['corner_id']} {bench}", f".options seed={mc['seed']}",
            f".param mc_sample_index={mc['sample_index']}", f".param mc_process_seed={mc['process_seed']}",
            f".param mc_mismatch_seed={mc['mismatch_seed']}", *libs, ".include ../body.sp", f".temp {temp}",
            *measures, ".control", f"pre_osdi {models}/osdi/r3_cmc.osdi", "alter Vdd = 1.32",
            "save " + " ".join(sorted(nodes)), f"tran {tran}", ".endc", ".end",
        ]
        (out / "probe.sp").write_text("\n".join(lines) + "\n")
        with (out / "ngspice.log").open("w") as log:
            run = subprocess.run(["ngspice", "-b", "probe.sp"], cwd=out, stdout=log, stderr=subprocess.STDOUT)
        log_text = (out / "ngspice.log").read_text()
        result = {"corner_id": sample["corner_id"], "exit_code": run.returncode}
        if "simulation(s) aborted" in log_text.lower():
            return dict(result, status="aborted")
        peaks = {name: {"v": float(v), "time_s": float(t)} for name, v, t in READING.findall(log_text)}
        if run.returncode or set(peaks) != {line.split()[2] for line in measures}:
            raise ValueError(f"{out}: ngspice failed or a collector reading is missing")
        return dict(result, status="complete", peaks=peaks)

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows = list(pool.map(replay, samples))
    (args.out / "peaks.json").write_text(json.dumps(rows, indent=2) + "\n")
    summarize(rows, args.out / "summary.csv")
    print(f"{sum(r['status'] == 'complete' for r in rows)} of {len(rows)} draws completed")


if __name__ == "__main__":
    main()
