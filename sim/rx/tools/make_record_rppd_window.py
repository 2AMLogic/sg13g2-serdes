"""Render record.md for a sim/rx/records/<id>-rppd-window/ directory (issue #345).

    python3 -I sim/rx/tools/make_record_rppd_window.py <record directory>

The six p.11 window cases only, from a batch run: the archived request, klt's
job receipt and the report must agree with each other and with the current deck
and CTLE, and every requested coordinate must be present with no error. All
values are simulated sizing evidence.
"""
import json
from pathlib import Path
import re
import sys

out = Path(sys.argv[1]).resolve()
record = out / "record.md"
if record.exists():
    sys.exit(f"make_record_rppd_window.py: refusing to overwrite {record}. Records are append-only.")
rx = out.parent.parent
repo = rx.parent.parent
sys.path.insert(0, str(repo / "sim" / "tools"))
import record_common as rc  # noqa: E402
sys.path.insert(0, str(rx / "tools"))
from rppd_checks import (GRID_UM, complete_population, loaded_r3_digest, matches_circuit,  # noqa: E402
                         matches_submission, on_drawing_grid, window_edges)

NAME = "pad_ac_rppd_p11win"
# The local replay of the same six cases on the same CTLE, with mixed scaling.
BASE = "20261229-080832-1e332fba-rppd-local"
BASE_L_UM = 0.5015   # strip length that replay drew; its record states it


def fail(why):
    sys.exit(f"make_record_rppd_window.py: unverified run: {why}")


paths = {"Source note": "spec/sources/rppd-tolerance-window.md",
         "Deck": f"sim/rx/{NAME}.sp",
         "CTLE": "design/rx/netlists/ctle.spice"}
hashes = {label: rc.sha(repo / path) for label, path in paths.items()}
report = json.loads((out / f"{NAME}.report.json").read_text())
submitted = json.loads((out / f"{NAME}.request.json").read_text())
receipt = json.loads((out / NAME / "batch-receipt.json").read_text())
expected = json.loads((rx / f"{NAME}.request.json").read_text())
expected["netlist"] = "../../" + expected["netlist"]
env = report["environment"]
if not matches_submission(report, submitted, expected, receipt):
    fail("request, receipt and report do not bind")
if not (env["netlist_sha256"] == hashes["Deck"] and
        matches_circuit(env, {paths["Deck"]: hashes["Deck"], paths["CTLE"]: hashes["CTLE"]})):
    fail("deck or CTLE differs from the checkout")
if report["status"] not in ("pass", "fail") or not complete_population(report, submitted):
    fail("the six coordinates are not each present once with zero errors")
r3 = loaded_r3_digest(env)
if not r3:
    fail("no executor-loaded r3_cmc.osdi digest")

base_dir = out.parent / BASE
base = json.loads((base_dir / f"{NAME}.report.json").read_text())
base_env = base["environment"]
base_files = {item["path"]: item["sha256"] for item in base_env["netlist_closure"]}
if base_files[paths["CTLE"]] != hashes["CTLE"]:
    fail("the December 29 replay used another CTLE")


def key(corner):
    return int(float(corner["params"]["p11x"])), corner["temperature_c"]


def z(corner, name):
    return 1.0 / rc.val(corner, name)


before = {key(c): c for c in base["corners"]}
cases = sorted(report["corners"], key=key)
deck = (repo / paths["Deck"]).read_text()
edges = window_edges(deck)   # also checks both legs' geometry
length = float(re.search(r"^XRtp \S+ vcm 0 rppd w=2u l=(\S+)u m=2 ", deck, re.M).group(1))
on_grid = on_drawing_grid(length)
same_length = abs(length - BASE_L_UM) < 1e-9
rows, inside = [], 0
for c in cases:
    x, temp = key(c)
    z0, z5 = z(c, "pad_idiff_0p1g_a"), z(c, "pad_idiff_5g_a")
    b0, b5 = z(before[x, temp], "pad_idiff_0p1g_a"), z(before[x, temp], "pad_idiff_5g_a")
    width, rsh, rz = edges[x]
    dt = temp - 27
    # Contact term of the differential pair is 2*rz (m = 2); the replay used rz = 35/width.
    first_order = 2 * (rz - 35.0 / width) * (1 - dt * 950e-6)
    if not same_length:
        # Body of the pair: two legs of m = 2 strips, effective width 2.012 um.
        first_order += 2 * rsh * (length - BASE_L_UM) / (2 * 2.012) * (1 + dt * (170e-6 + dt * 0.4e-6))
    ok = 90.0 <= z0 <= 110.0
    inside += ok
    rows.append(f"| {x} | {temp:g} | {z0:.3f} | {z5:.3f} | {'in' if ok else 'OUT'} | {b0:.3f} | {b5:.3f} | "
                f"{z0 - b0:+.3f} | {first_order:+.3f} |")
hot = next(z(c, "pad_idiff_0p1g_a") for c in cases if key(c) == (0, 125))

remote = env["remote"]
libs = [f"- `{item['name']}` SHA-256 `{item['sha256']}`"
        for item in env.get("corner_section_libs") or []]
libs += [f"- worker `{item['name']}` SHA-256 `{item['sha256']}`"
         for item in (remote.get("worker_environment") or {}).get("model_inputs") or []
         if item["name"] == "resistors_mod.lib"]
L = [f"# RX termination rppd p.11 window record {out.name}", "",
     "**Simulated sizing evidence, batch fleet.** The six deterministic p.11 window cases",
     "(both edges x -40/27/125 °C, 1.2 V, typical ganged sections), rerun with one width",
     "convention for the body and contact terms (issue #345). The RES library grid, the",
     "negative control and the Monte Carlo requests were not run here.", "",
     "## Convention", "",
     "Both series terms are relative to the p.11 width target, 2.006 um: `rsh_rppd = S x 2.006/W`",
     "and `rz = 17.5 x 2.006/W` ohm per contact. See the",
     "[source note](../../../../spec/sources/rppd-tolerance-window.md).", "",
     "| p11x | S (ohm/sq) | W (um) | rsh_rppd (ohm/sq) | rz at 27 °C (ohm) |", "|---|---|---|---|---|"]
for x, sheet in ((0, 235), (1, 285)):
    width, rsh, rz = edges[x]
    L.append(f"| {x} | {sheet} | {width:g} | {rsh:.4f} | {rz:.4f} |")
L += ["", "## Inputs and provenance", ""]
L += [f"- {label} `{paths[label]}` SHA-256 `{hashes[label]}`" for label in paths]
for label, path, link in (("Submitted request", f"{NAME}.request.json", None),
                          ("Job receipt", f"{NAME}/batch-receipt.json", None),
                          ("Run report", f"{NAME}.report.json", None)):
    L.append(f"- [{label}]({path}) SHA-256 `{rc.sha(out / path)}`")
L += [f"- Executor-loaded `r3_cmc.osdi` SHA-256 `{r3}`", *libs,
      f"- Job `{remote['job_id']}`, ngspice {env.get('engine_version')}, klt "
      f"{(report.get('provenance') or {}).get('klt_version', 'unreported')}, runner klt "
      f"{remote.get('runner_klt_version', 'unreported')}.",
      f"- Run status **{report['status']}**: {report['corner_count']} units, {report['errored']} errors; "
      "all six coordinates verified unique.", "",
      "## Results", "",
      "Loaded differential |Zdiff| = 1/|I_diff| for a 1 V differential AC drive. The sizing screen is",
      "90-110 ohm at 100 MHz. p11x = 0 is low-sheet/wide, 1 is high-sheet/narrow.", "",
      "| p11x | T (°C) | \\|Zdiff\\| 100 MHz | \\|Zdiff\\| 5 GHz | screen | Dec 29 100 MHz | Dec 29 5 GHz | "
      f"change 100 MHz | first-order contact{'' if same_length else ' and length'} change |",
      "|---|---|---|---|---|---|---|---|---|", *rows, "",
      f"- {inside} of {len(cases)} cases are inside 90-110 ohm at 100 MHz.",
      f"- Hot, low-sheet margin from 90 ohm: **{hot - 90:+.3f} ohm** ({hot:.3f} ohm at 125 °C).", "",
      "## Comparison basis", "",
      f"The [December 29 local replay](../{BASE}/record.md) used the same CTLE (SHA-256 above), "
      f"{'geometry,' if same_length else 'strip width and count,'}",
      "request axes and limits. Its window deck differs in the contact scale (`rz = 35/W`, an absolute",
      "width, beside a body relative to 2.006 um) and in comment lines. It ran locally under "
      f"ngspice {base_env.get('engine_version')} and klt "
      f"{(base.get('provenance') or {}).get('klt_version', 'unreported')}.",
      *([] if same_length else [
          f"It drew l = {BASE_L_UM:g} um and this deck draws l = {length:g} um, so the first-order column",
          "adds the body change from the length to the contact change."]), "",
      "## Limits of this screen", "",
      *([f"- l = {length:g} um is on the {GRID_UM:g} um drawing grid ({round(length / GRID_UM)} steps). Page 11 gives no",
         "  length-delta limits and the model uses `xl = 0`, so the length is held fixed."] if on_grid else
        [f"- l = {length:g} um is a simulation-only length, off the {GRID_UM:g} um drawing grid. Drawing 0.500 um",
         "  would move the hot, low-sheet pair by about -0.18 ohm and 0.505 um by about +0.41 ohm (first order)."]),
      "- Page 11 gives only targets for RCRPPD and TC3NRPPD: the contact spread is unknown. +/-10 %",
      "  contact resistance alone would move the hot pair by about +/-3.1 ohm.",
      "- The implemented pad draws its resistors in `rsil`. This `rppd` termination is a candidate and",
      "  R9 remains proposed.",
      "- Schematic 50 fF pad shunts, ideal 4 ohm series elements and CTLE resistors. No SDD11 grade,",
      "  no MOS axis, no supply sweep, no mismatch. Nothing here is measured."]
with record.open("x", encoding="utf-8") as stream:
    stream.write("\n".join(L) + "\n")
print(f"make_record_rppd_window.py: wrote {record}")
