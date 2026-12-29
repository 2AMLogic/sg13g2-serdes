#!/usr/bin/env python3
"""Re-run one Monte Carlo draw of latch_regen_mc at one solver setting (local ngspice).

    PDK_ROOT=... python3 -I sim/rx/tools/probe_mc_sample.py <out-dir> <setting>

The draw is hbt_bcs/1.320V/125C sample 48, the largest collector reading of the record
20261215-165326-365d48c-mc, with that report's seeds. The deck follows klt sim's corner deck.
A single operating point, not a grid. Simulated, never measured.
"""
import json
import os
import subprocess
import sys
import tarfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_requests import bound_to_data_period

RX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SEEDS = {"rndseed": 2050961585, "process_seed": 1027045914, "mismatch_seed": 808956800}
TIGHT = ".options reltol=1e-4 vntol=1e-7 abstol=1e-13 chgtol=1e-16"
# name: (maximum timestep, extra .options card or None for ngspice defaults)
SETTINGS = {"base": ("0.1p", None), "tol": ("0.1p", TIGHT), "step": ("0.025p", None), "both": ("0.025p", TIGHT),
            "reltol4": ("0.1p", ".options reltol=1e-4"), "reltol3": ("0.1p", ".options reltol=3e-4"),
            "step05": ("0.05p", None), "step02": ("0.2p", None), "step08": ("0.08p", None), "step09": ("0.09p", None)}


def main(argv):
    out, setting = argv[1], argv[2]
    step, options = SETTINGS[setting]
    models = os.path.join(os.environ["PDK_ROOT"], "ihp-sg13g2", "libs.tech", "ngspice")
    os.makedirs(out, exist_ok=True)
    archive_path = os.path.join(RX, "records", "20261215-165326-365d48c-mc", "inputs.tar.gz")
    body = os.path.abspath(os.path.join(out, "latch_regen_mc.sp"))
    with tarfile.open(archive_path) as archive:
        req = json.load(archive.extractfile("sim/rx/latch_regen_mc.request.json"))
        with open(body, "wb") as fh:
            fh.write(archive.extractfile("sim/rx/latch_regen_mc.sp").read())
    sections = next(p["sections"] for p in req["corners"]["process"] if p["name"] == "hbt_bcs")
    lines = ["* one draw of latch_regen_mc: %s" % setting,
             ".options seed=%d" % SEEDS["rndseed"], ".param mc_sample_index=48",
             ".param mc_process_seed=%d" % SEEDS["process_seed"],
             ".param mc_mismatch_seed=%d" % SEEDS["mismatch_seed"]]
    lines += ['.lib "%s/models/%s" %s' % (models, os.path.basename(s["lib"]), s["section"]) for s in sections]
    lines += ['.include "%s"' % body, ".temp 125"]
    if options:
        lines.append(options)
    lines += [m["spice"] for m in bound_to_data_period(req["measurements"])
              if m["name"].startswith("latch_") and "_vbe" not in m["name"] and "_vce" not in m["name"]]
    lines += [".control", "pre_osdi %s/osdi/r3_cmc.osdi" % models, "alter Vdd = 1.32",
              "tran 2p 3n 0 %s" % step, ".endc", ".end"]
    deck = os.path.join(out, "mc48_%s.sp" % setting)
    with open(deck, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    run = subprocess.run(["ngspice", "-b", deck], capture_output=True, text=True, timeout=600)
    with open(os.path.join(out, "mc48_%s.log" % setting), "w") as fh:
        fh.write(run.stdout + run.stderr)
    print(setting, "exit", run.returncode)
    print("\n".join(l for l in (run.stdout + run.stderr).splitlines()
                    if l.startswith("latch_") or "rror" in l))
    if "simulation(s) aborted" in (run.stdout + run.stderr).lower():
        return 1
    return run.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv))
