"""Render record.md for a sim/tx/records/<id>-r4sweep-<proc>*/ directory (issue #286).

Reads the per-candidate klt sim reports written by run_r4sweep.sh (<out>/batch/<stem>/
report.json or report.json.gz), the requested inputs and the matching issue #242
control reports.
Use --input-rev for older runs to select the Git revision that holds their inputs.
Failing, erroring and missing corners are kept and listed. Sizing evidence only: the
tables report what was simulated and make no claim beyond the tested range. Exit 2
after writing the record when a report, corner or measurement is incomplete.
"""
import argparse
import gzip
import hashlib
import json
import pathlib
import re
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("record", type=pathlib.Path)
parser.add_argument("process", choices=("wcs", "typ", "bcs"))
parser.add_argument("--input-rev", help="Git revision containing the submitted requests and decks")
args = parser.parse_args()
out = args.record
proc = args.process
tx = pathlib.Path(__file__).resolve().parent
repo = tx.parent.parent
sys.path.insert(0, str(repo / "sim" / "tools"))
import record_common as rc  # noqa: E402
BASELINES = (
    ("20261123-211956-ee22e3c-vce", "PR #270 series load return"),
    ("20261123-022802-fedf656-vce", "pre-#270 load return"),
)
CELL_PATHS = tuple(f"design/tx/netlists/{cell}.spice" for cell in ("bias", "predriver", "driver_ffe"))
LIM = "wcs/1.080V/-40C"   # control cross-check row (wcs process)
PLIM = f"{proc}/1.080V/-40C"  # limiting-corner row for this record's process
input_rev = None
if args.input_rev:
    input_rev = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", f"{args.input_rev}^{{commit}}"],
        cwd=repo, text=True,
    ).strip()


def input_bytes(path):
    if input_rev:
        return subprocess.check_output(["git", "show", f"{input_rev}:{path}"], cwd=repo)
    return (repo / path).read_bytes()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def report_deck_hashes(report):
    hashes = [(report.get("environment") or {}).get("netlist_sha256")]
    origin = (report.get("provenance") or {}).get("input") or {}
    if origin.get("role") == "netlist":
        hashes.append(origin.get("content_hash"))
    return {str(h).removeprefix("sha256:") for h in hashes if h is not None}


pdk = json.loads(input_bytes("sim/pdk.json"))
tool = json.loads(input_bytes("layout/toolchain.json"))
cell_hashes = {path: digest(input_bytes(path)) for path in CELL_PATHS}
for baseline_record, topology in BASELINES:
    baseline_md = (tx / "records" / baseline_record / "record.md").read_text()
    baseline_hashes = dict(re.findall(r"- netlist `([^`]+)` sha256 `([0-9a-f]{64})`", baseline_md))
    if all(baseline_hashes.get(path) == sha for path, sha in cell_hashes.items()):
        break
else:
    baseline_record = None
    topology = "no matching issue #242 control record"

candidates_input = input_bytes("sim/tx/r4sweep_candidates.json")
candidates = {c["id"]: c for c in json.loads(candidates_input)}
manifest_path = out / "batch" / "set-manifest.json"
directories = {}
if manifest_path.is_file():
    for item in json.loads(manifest_path.read_text())["requests"]:
        # Reports travel with the batch. Older manifests recorded an absolute path.
        directories[pathlib.Path(item["request"]).name] = pathlib.Path(item["dir"]).name
filenames = list(directories)
input_list = out / "requests.txt"
if input_list.is_file():
    # Preserve inputs even if klt stops before finishing its manifest.
    filenames.extend(name for name in input_list.read_text().splitlines() if name not in directories)
if not filenames:
    sys.exit("No requested candidates in the batch manifest or requests.txt")

CANDS = []
reports = {}
requests = {}
input_hashes = {}
rejected = {}
for filename in filenames:
    name = pathlib.Path(filename).name
    cand = name.removeprefix("r4sweep_").removesuffix(f"_{proc}.request.json")
    CANDS.append(candidates[cand])
    request_bytes = input_bytes(f"sim/tx/{name}")
    request = requests[cand] = json.loads(request_bytes)
    deck_hash = digest(input_bytes(f"sim/tx/{request['netlist']}"))
    input_hashes[cand] = (request["netlist"], deck_hash, name, digest(request_bytes))
    path = out / "batch" / directories.get(name, name.removesuffix(".request.json")) / "report.json"
    compressed = path.with_suffix(".json.gz")
    plain = path.is_file()
    if plain or compressed.is_file():
        try:
            report = json.loads(path.read_bytes() if plain else gzip.decompress(compressed.read_bytes()))
            if not isinstance(report, dict) or not isinstance(report.get("corners"), list):
                raise ValueError("expected a report object with a corner list")
        except (ValueError, EOFError, OSError) as error:
            rejected[cand] = f"unreadable report ({error})"
            continue
        report_hashes = report_deck_hashes(report)
        if report_hashes != {deck_hash}:
            found = ", ".join(sorted(report_hashes)) or "none"
            rejected[cand] = f"report deck hash mismatch (selected {deck_hash}; reported {found})"
            continue
        reports[cand] = report


def corner(rep, cid):
    for c in rep.get("corners", []):
        if c["corner_id"] == cid:
            return c
    return None


def number(value, scale=1, digits=3):
    return "n/a" if value is None else f"{scale * value:.{digits}f}"


def mv(value):
    return number(value, 1000, 1)


def difference(cc, high, low):
    hi, lo = rc.val(cc, high), rc.val(cc, low)
    return None if hi is None or lo is None else hi - lo


def static(cc):
    return difference(cc, "r4_steady_hi", "r4_steady_lo")


def stress_text(worst):
    return "n/a" if worst is None else f"{worst[0]:.3f} ({worst[1]}, {worst[2]})"



def r3_worst(c, driver):
    """Smallest R3 margin (limit - value) over the driver_ffe cards (driver=True) or the
    predriver / bias cards (driver=False) in the corner, with its name."""
    best = None
    for m in c.get("measurements", []):
        if m["name"].startswith(("vc_max_", "vce_max_", "vbe_rev_max_")) and m.get("value") is not None and m.get("margin") is not None:
            if ("_drv_" in m["name"]) != driver:
                continue
            if best is None or m["margin"] < best[0]:
                best = (m["margin"], m["name"])
    return best


L = [f"# TX R4 swing-shortfall sweep record {out.name}", "",
     rc.SIZING_BANNER + " Issue #286. Nothing here is measured, no `spec/` row is graded "
     "and R3/R4 are not edited. The tested range bounds the tested designs only.", "",
     "## Pins and inputs",
     f"- PDK: {pdk['source']} {pdk['release_tag']} (sim/pdk.json), tarball sha256 `{pdk['tarball_sha256']}`",
     f"- Repository klt pin: `{tool['klt_last_verified_commit']}`. Executed versions are in report provenance.",
     f"- Input source: {f'Git `{input_rev}`' if input_rev else 'working tree'}. "
     f"Circuit: {topology}. RT1/RT2 = 50 ohm typical at RT scale 1.",
     f"- generator `sim/tx/make_sweep_r4.py` sha256 `{digest(input_bytes('sim/tx/make_sweep_r4.py'))}`, "
     f"candidates `sim/tx/r4sweep_candidates.json` sha256 `{digest(candidates_input)}`"]
for deck, deck_hash, request, request_hash in input_hashes.values():
    L.append(f"- `{deck}` sha256 `{deck_hash}`, `{request}` sha256 `{request_hash}`")
for path, sha in cell_hashes.items():
    L.append(f"- netlist `{path}` sha256 `{sha}`")
L += ["", "## Swing quantity", "",
      "`swing = v(padp) - v(padn)` across the fixed external 100 ohm differential load "
      "(`Rload`), behind the R18 pad stand-in per leg (4 ohm series + 70.66 fF extracted pad "
      "C + PDK ESD clamp diodes; not the pad_esd cell). Stimulus: the issue #21 stream, a "
      "static 12-one preamble, a 12-zero run, a 12-one run, then a 48-bit PRBS-7 slice at "
      "100 ps/bit. FFE off (post-cursor slice bias 0 V).", "",
      "- `static` = `r4_steady_hi - r4_steady_lo`: v(vd) sampled at 1.35 ns (end of the first "
      "12-one run, ~1.13 ns settled) and 2.55 ns (end of the 12-zero run).",
      "- `PRBS run` = `r4_prbs_run_hi - r4_prbs_run_lo`: v(vd) 10 ps before the end of the "
      "longest one run (4 bits, 6.59 ns) and longest zero run (6 bits, 4.39 ns) of the PRBS-7 slice.",
      "- `PRBS p-p` = `r4_prbs_max_v - r4_prbs_min_v` over 3.9..8.8 ns (peak excursion incl. "
      "overshoot; an upper bound on a settled level).",
      "- With FFE off the static and PRBS-run levels are the VOD-style quantity comparable "
      "with R4. The de-emphasised level (all three slices on) is reported separately in the "
      "control table; it is a de-emphasis measurement, not a VOD figure.", ""]

# ---- sweep table at the limiting corner
L += [f"## Sweep at the low-supply cold corner `{PLIM}` (process {proc}), FFE off", "",
      "| candidate | dvb mV | RT scale | static mVppd | PRBS run mVppd | PRBS p-p mVppd | "
      "XQTM Ic / Ie mA | tail Vce min mV | pair Vce min V | R7 rise/fall ps | vs 500 mV | vs 300 mV |",
      "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
for c in CANDS:
    cc = corner(reports.get(c["id"], {}), PLIM) or {}
    st = static(cc)
    pr = difference(cc, "r4_prbs_run_hi", "r4_prbs_run_lo")
    pp = difference(cc, "r4_prbs_max_v", "r4_prbs_min_v")
    ic = rc.val(cc, "tail_ic_main_a")
    ie = rc.val(cc, "tail_ie_main_a")
    if ie is None:
        ie = rc.val(cc, "tail_i_main_a")  # Historical REM sense card measured emitter current.
    pair = [rc.val(cc, f"vce_min_drv_pair_{leg}") for leg in ("p", "n")]
    pv = min(pair) if None not in pair else None
    rise = number(rc.val(cc, "r7_rise_20_80_s"), 1e12, 1)
    fall = number(rc.val(cc, "r7_fall_80_20_s"), 1e12, 1)
    L.append(f"| {c['id']} | {1000*c['dvb_v']:+.0f} | {c['rt_length_scale']:.2f} | {mv(st)} | {mv(pr)} | "
             f"{mv(pp)} | {number(ic, 1000, 2)} / {number(ie, 1000, 2)} | "
             f"{mv(rc.val(cc, 'vce_min_drv_tail_main'))} | {number(pv)} | {rise}/{fall} | "
             f"{mv(None if st is None else st - 0.5)} | {mv(None if st is None else st - 0.3)} |")
L.append("")

# ---- R3 over all corners
L += [f"## R3 stress over the {proc} corners (3 supplies x 3 temperatures, includes 1.32 V)", "",
      "Extrema use available measurements. Gaps are listed below.", "",
      "| candidate | corners pass/fail/error/missing | smallest driver_ffe R3 margin V (card, corner) | "
      "smallest predriver/bias R3 margin V (card, corner) | min static mVppd (corner) | "
      f"{proc} 1.20 V / 27 C static mVppd |", "|---|---|---|---|---|---|"]
failed = []
incomplete = False
for c in CANDS:
    cand = c["id"]
    req = requests[cand]
    grid = req["corners"]
    expected = [f"{proc}/{v:.3f}V/{temp}C" for v in grid["supply_v"]["vdd"] for temp in grid["temperature_c"]]
    rep = reports.get(cand)
    if rep is None:
        incomplete = True
        problem = rejected.get(cand, "missing report")
        failed.append(f"- {cand}: {problem} for all {len(expected)} requested corners.")
        status = "rejected report" if cand in rejected else "missing report"
        L.append(f"| {cand} | 0/0/0/{len(expected)} ({status}) | n/a | n/a | n/a | n/a |")
        continue

    cards = {m["name"] for m in req["measurements"]}
    worst, worstp, mn = None, None, None
    counts = {"pass": 0, "fail": 0, "error": 0, "missing": 0}
    for cid in expected:
        cc = corner(rep, cid)
        if cc is None:
            counts["missing"] += 1
            failed.append(f"- {cand} {cid}: missing corner.")
            incomplete = True
            continue
        status = cc["status"]
        counts[status] = counts.get(status, 0) + 1
        ms = cc.get("measurements", [])
        if status == "error":
            codes = sorted({d["code"] for d in cc.get("diagnostics", []) if d["code"] != "measurement"})
            failed.append(f"- {cand} {cid}: error ({', '.join(codes) or 'see report'}).")
            incomplete = True
        else:
            if status != "pass":
                bad = [m["name"] for m in ms if m.get("status") not in ("pass", None)]
                failed.append(f"- {cand} {cid}: {status} ({', '.join(bad) or 'see report'}).")
            missing = cards - {m["name"] for m in ms if m.get("value") is not None}
            if missing:
                failed.append(f"- {cand} {cid}: missing measurements: {', '.join(sorted(missing))}.")
                incomplete = True
        w = r3_worst(cc, True)
        if w and (worst is None or w[0] < worst[0]):
            worst = (*w, cid)
        w = r3_worst(cc, False)
        if w and (worstp is None or w[0] < worstp[0]):
            worstp = (*w, cid)
        st = static(cc)
        if st is not None and (mn is None or st < mn[0]):
            mn = (st, cid)
    count_text = "/".join(str(counts[k]) for k in ("pass", "fail", "error", "missing"))
    for status in sorted(counts.keys() - {"pass", "fail", "error", "missing"}):
        count_text += f" + {counts[status]} {status}"
        incomplete = True
    ref = static(corner(rep, f"{proc}/1.200V/27C") or {})
    min_text = f"{mv(mn[0])} ({mn[1]})" if mn else "n/a"
    L.append(f"| {cand} | {count_text} | {stress_text(worst)} | {stress_text(worstp)} | {min_text} | {mv(ref)} |")
L += ["", "## Failing, errored or missing data", ""] + (failed or ["- none"]) + [""]

L += ["## Control cross-check", ""]
if baseline_record is None:
    L.append("No baseline matches the selected bias, predriver and driver hashes.")
else:
    L += [f"Baseline: [`{baseline_record}`](../{baseline_record}/record.md) ({topology}).",
          "The three TX cell hashes match the baseline record.", "",
          "| set | corner | recorded static mVppd (hi - lo) | this record, `ctl` | delta mVppd |",
          "|---|---|---:|---:|---:|"]
    for tag, cid in (("tx_sizing_ffe0_wcs", LIM), ("tx_sizing_ffe1_wcs", LIM),
                     ("tx_sizing_ffe0_typ", "typ/1.200V/27C"), ("tx_sizing_ffe1_typ", "typ/1.200V/27C")):
        path = tx / "records" / baseline_record / f"{tag}.report.json"
        baseline = static(corner(json.loads(path.read_text()), cid) or {})
        ctl = None
        if tag.startswith("tx_sizing_ffe0") and tag.endswith(proc):
            ctl = static(corner(reports.get("ctl", {}), cid) or {})
        delta = ctl - baseline if ctl is not None and baseline is not None else None
        L.append(f"| {tag} | {cid} | {number(baseline, 1000)} | {number(ctl, 1000)} | {number(delta, 1000)} |")
L += ["", "## Run"]
L.extend(f"- {line}" for line in rc.exit_codes(out))
(out / "record.md").write_text("\n".join(L) + "\n")
print(f"wrote {out / 'record.md'}")
if incomplete:
    sys.exit(2)  # record.md was written, but some requested data is unavailable.
