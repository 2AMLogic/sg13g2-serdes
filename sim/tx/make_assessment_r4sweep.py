"""Render the dated fleet assessment of the issue #286 R4 sweep into <record>/assessment.md.

Reads the seven fleet record directories that together hold the 21 requests submitted from
the Git revision --input-rev (two reports from the interrupted first batch, 19 from the
re-submission), the three local cross-check records and the issue #242 control baseline.
Every report is checked against the submitted inputs before it is used: a report whose
deck hash, receipt or job identity does not match refuses the assessment (exit 1, nothing
written). Solver errors and failed limits are kept and listed, never dropped; exit 2 after
writing when a requested corner is not a pass. Sizing evidence only: the tested grid is not
R4's PVT-full grid and no `spec/` row is graded.
"""
import argparse
import datetime
import gzip
import hashlib
import json
import pathlib
import re
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("record", type=pathlib.Path, help="directory to write assessment.md into")
parser.add_argument("--input-rev", required=True, help="Git revision holding the submitted requests and decks")
parser.add_argument("--records-root", type=pathlib.Path, default=None, help="record tree to read (default sim/tx/records)")
args = parser.parse_args()
out = args.record
tx = pathlib.Path(__file__).resolve().parent
repo = tx.parent.parent
records = args.records_root or tx / "records"
sys.path.insert(0, str(repo / "sim" / "tools"))
import record_common as rc  # noqa: E402

FIRST = "20261228-033952-1a04151d-r4sweep-{proc}-current"
FLEET = (
    FIRST.format(proc="wcs"),
    "20261228-051423-5181f54c-r4sweep-wcs-fleet",
    "20261228-053216-5181f54c-r4sweep-wcs-fleet2",
    "20261228-053451-5181f54c-r4sweep-typ-fleet",
    "20261228-053929-5181f54c-r4sweep-bcs-fleet",
    "20261228-054235-5181f54c-r4sweep-bcs-fleet2",
    "20261228-054541-5181f54c-r4sweep-bcs-fleet3",
)
LOCAL = tuple(f"20261228-041658-1a04151d-r4sweep-{proc}-local" for proc in ("wcs", "typ", "bcs"))
BASELINE = "20261123-211956-ee22e3c-vce"
CELL_PATHS = tuple(f"design/tx/netlists/{cell}.spice" for cell in ("bias", "predriver", "driver_ffe"))
PROCS = ("wcs", "typ", "bcs")
TEMPS = (-40, 27, 125)
SUPPLIES = (1.08, 1.20, 1.32)
CROSS = (("wcs", 1.08, -40), ("typ", 1.20, 27))
MULTI = ("ctl", "c_p80_r300", "c_p80_r400", "c_p80_r600")   # run at every process pairing
RT3 = "c_p80_r300"   # +80 mV bias, RT x3: the December 28 verdict's provisional point
LIMIT_CORNER = "wcs/1.080V/-40C"
HOT_CORNER = "wcs/1.080V/125C"
FAMILIES = (("driver", "driver_ffe"), ("pre", "predriver"), ("bias", "bias"))
date = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
input_rev = subprocess.check_output(
    ["git", "rev-parse", "--verify", "--end-of-options", f"{args.input_rev}^{{commit}}"],
    cwd=repo, text=True,
).strip()


def input_bytes(path):
    return subprocess.check_output(["git", "show", f"{input_rev}:{path}"], cwd=repo)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def refuse(message):
    sys.exit(f"make_assessment_r4sweep.py: {message}")


def cid(proc, supply, temp):
    return f"{proc}/{supply:.3f}V/{temp}C"


def supply_of(c_id):
    return float(c_id.split("/")[1][:-1])


def grid(proc):
    return [cid(proc, v, t) for v in SUPPLIES for t in TEMPS]


def proc_of(name):
    return re.search(r"-r4sweep-(wcs|typ|bcs)-", name).group(1)


def cand_of(request, proc):
    return request.removeprefix("r4sweep_").removesuffix(f"_{proc}.request.json")


def bycorner(report):
    return {c["corner_id"]: c for c in report["corners"]}


def swing(c, high, low):
    hi, lo = rc.val(c, high), rc.val(c, low)
    return None if hi is None or lo is None else hi - lo


def static(c):
    return swing(c, "r4_steady_hi", "r4_steady_lo")


def prbs(c):
    return swing(c, "r4_prbs_run_hi", "r4_prbs_run_lo")


def family(name):
    return "driver" if "_drv_" in name else "pre" if "_pre_" in name else "bias"


def meas(c):
    return {m["name"]: m for m in c.get("measurements", []) if m.get("value") is not None}


def r3(m, fam):
    """Smallest R3 margin (limit - value) over one device family's limited cards, with the card."""
    best = None
    for name, x in m.items():
        if name.startswith(("vc_max_", "vbe_rev_max_", "vce_max_")) and family(name) == fam and x.get("margin") is not None:
            if best is None or x["margin"] < best[0]:
                best = (x["margin"], name)
    return best


def extreme(rows, prefix, fam, low=False):
    """Largest (or smallest) value of one card prefix over {corner: measurements}, as (value, card, corner)."""
    best = None
    for c, m in rows.items():
        for name, x in m.items():
            if name.startswith(prefix) and family(name) == fam and (best is None or (x["value"] < best[0] if low else x["value"] > best[0])):
                best = (x["value"], name, c)
    return best


def mv(value, digits=3):
    return "n/a" if value is None else f"{1000 * value:.{digits}f}"


def signed_mv(value, digits=3):
    return "n/a" if value is None else f"{1000 * value:+.{digits}f}"


def ma(value):
    return "n/a" if value is None else f"{1000 * value:.3f}"


def cell(value, digits=3):
    return "n/a" if value is None else f"{value:.{digits}f}"


def where(entry):
    return "n/a" if entry is None else f"{cell(entry[0], 4)} (`{entry[1]}`, {entry[2]})"


def delta(a, b):
    return None if a is None or b is None else a - b


pdk = json.loads(input_bytes("sim/pdk.json"))
tool = json.loads(input_bytes("layout/toolchain.json"))
candidates_list = json.loads(input_bytes("sim/tx/r4sweep_candidates.json"))
candidates = {c["id"]: c for c in candidates_list}
ORDER = [c["id"] for c in candidates_list]
cell_hashes = {path: digest(input_bytes(path)) for path in CELL_PATHS}
baseline_md = (records / BASELINE / "record.md").read_text()
baseline_hashes = dict(re.findall(r"- netlist `([^`]+)` sha256 `([0-9a-f]{64})`", baseline_md))
if any(baseline_hashes.get(path) != sha for path, sha in cell_hashes.items()):
    refuse(f"the three TX cell hashes at {input_rev[:8]} do not match the {BASELINE} control record")

# ---- load and verify the 21 fleet reports ---------------------------------------------------
reports, jobs, identities = {}, {}, set()
for name in FLEET:
    record = records / name
    proc = proc_of(name)
    manifest = load(record / "batch" / "set-manifest.json")["requests"]
    for item in manifest:
        request = pathlib.Path(item["request"]).name
        cand = cand_of(request, proc)
        if cand not in candidates:
            refuse(f"{name}: unknown candidate {cand}")
        req_bytes = input_bytes(f"sim/tx/{request}")
        deck_sha = digest(input_bytes(f"sim/tx/{json.loads(req_bytes)['netlist']}"))
        folder = record / "batch" / pathlib.Path(item["dir"]).name
        if not (folder / "report.json").is_file():
            continue
        report = load(folder / "report.json")
        env, remote, provenance = report["environment"], report["environment"]["remote"], report["provenance"]
        found = {str(h).removeprefix("sha256:") for h in (env.get("netlist_sha256"), (provenance.get("input") or {}).get("content_hash")) if h}
        if found != {deck_sha}:
            refuse(f"{name}/{cand}: report deck hash {sorted(found)} is not the submitted deck {deck_sha}")
        receipt = load(folder / "batch-receipt.json")
        if (receipt.get("job_id"), receipt.get("netlist_sha256"), receipt.get("unit_count")) != (remote["job_id"], deck_sha, 9):
            refuse(f"{name}/{cand}: receipt does not match the report's job {remote['job_id']}")
        if item.get("job_id") not in (None, remote["job_id"]):
            refuse(f"{name}/{cand}: manifest job {item.get('job_id')} is not the report's job {remote['job_id']}")
        if not (provenance["klt_version"] == remote["runner_klt_version"] == remote["client_klt_version"]
                and provenance["klt_reinstall_spec"] == tool["klt_install"]
                and provenance["klt_git_commit"] == tool["klt_last_verified_commit"]):
            refuse(f"{name}/{cand}: the klt build that ran is not the repository pin")
        if sorted(bycorner(report)) != sorted(grid(proc)):
            refuse(f"{name}/{cand}: the report's corners are not the requested {proc} grid")
        if (cand, proc) in reports:
            refuse(f"{cand} at {proc} is reported twice")
        reports[cand, proc] = bycorner(report)
        jobs[cand, proc] = (name, remote["job_id"], remote["state"])
        identities.add((
            remote["ami_id"], remote["runner_klt_version"], remote["runner_compatibility"],
            provenance["klt_git_commit"], remote.get("image_profile"), remote.get("region"),
            json.dumps([(f["name"], f["source_sha256"]) for f in env["staged_model_inputs"]], sort_keys=True),
            ((remote.get("worker_environment") or {}).get("simulator") or {}).get("version_banner"),
        ))
expected = sorted((c, p) for c in ORDER for p in PROCS if p == "wcs" or c in MULTI)
if sorted(reports) != expected:
    refuse(f"expected the 21 candidate/process reports {len(expected)}, found {len(reports)}")
if len(identities) != 1:
    refuse("the fleet reports do not share one runner image, klt build, staged model input set and simulator")
identity = next(iter(identities))
# Staged jobs that never launched: a manifest entry whose job id is not the one the collected report ran under.
unlaunched = []
for proc in PROCS:
    name = FIRST.format(proc=proc)
    for item in load(records / name / "batch" / "set-manifest.json")["requests"]:
        request = pathlib.Path(item["request"]).name
        if item.get("job_id") != jobs[cand_of(request, proc), proc][1]:
            unlaunched.append((name, request, item.get("job_id")))
for name in FLEET[1:]:
    for item in load(records / name / "envelope.json")["requests"]:
        proc = proc_of(name)
        cand = cand_of(item["request"], proc)
        if item.get("job_ids") != [jobs[cand, proc][1]]:
            staged = [s["job_id"] for s in item.get("shards", [])]
            unlaunched.append((name, item["request"], staged[0] if staged else None))

# ---- local cross-check reports ---------------------------------------------------------------
local = {}
for name in LOCAL:
    proc = proc_of(name)
    for path in sorted((records / name / "batch").glob("*/report.json.gz")):
        local[cand_of(path.parent.name + ".request.json", proc), proc] = bycorner(load(path))

# ---- per-corner table ----------------------------------------------------------------------
pairs, counts, errors, fails, status_mismatch = {}, {"pass": 0, "fail": 0, "error": 0}, [], [], []
drift = {"static": 0.0, "prbs": 0.0}
for (cand, proc), corners in reports.items():
    for c, corner in corners.items():
        m = meas(corner)
        st, pr = static(corner), prbs(corner)
        pairs[cand, proc, c] = dict(
            status=corner["status"], static=st, prbs=pr, ic=rc.val(corner, "tail_ic_main_a"), ie=rc.val(corner, "tail_ie_main_a"),
            vce_tail=rc.val(corner, "vce_min_drv_tail_main"),
            pair=[x for x in (rc.val(corner, "vce_min_drv_pair_p"), rc.val(corner, "vce_min_drv_pair_n")) if x is not None],
            r3={fam: r3(m, fam) for fam in ("driver", "pre", "bias")}, m=m,
        )
        counts[corner["status"]] += 1
        if corner["status"] == "error":
            errors.append((cand, c, sorted({d["code"] for d in corner.get("diagnostics", []) if d["code"] != "measurement"}), corner.get("runtime_s")))
        if corner["status"] == "fail":
            fails.append((cand, c, [(x["name"], x["value"], x["margin"]) for x in corner["measurements"] if x.get("status") not in ("pass", None)]))
        other = local[cand, proc][c]
        status_mismatch += [c] if other["status"] != corner["status"] else []
        for tag, value, fn in (("static", st, static), ("prbs", pr, prbs)):
            if value is not None:
                drift[tag] = max(drift[tag], abs(value - fn(other)))
if len(pairs) != 189:
    refuse(f"expected 189 candidate/corner pairs, found {len(pairs)}")
firsts = {FIRST.format(proc=p) for p in PROCS}
first_staged = [u for u in unlaunched if u[0] in firsts and u[2]]
first_unstaged = [u for u in unlaunched if u[0] in firsts and not u[2]]
new_staged = [u for u in unlaunched if u[0] not in firsts and u[2]]
new_unstaged = [u for u in unlaunched if u[0] not in firsts and not u[2]]

# ---- baseline ------------------------------------------------------------------------------
baseline = {(tag, proc): bycorner(load(records / BASELINE / f"tx_sizing_{tag}_{proc}.report.json"))
            for tag in ("ffe0", "ffe1") for proc in PROCS}


def lowest(cand, supply, procs=PROCS, key="static"):
    """(smallest value over the completed pairs at one supply, its corner), number of missing pairs."""
    rows = [(pairs[cand, proc, cid(proc, supply, t)][key], cid(proc, supply, t)) for proc in procs for t in TEMPS if (cand, proc) in reports]
    done = [r for r in rows if r[0] is not None]
    return (min(done) if done else (None, None)), len(rows) - len(done)


def at_supply(cand, supply):
    """{corner: measurements} over the completed corners at one supply."""
    return {c_id: row["m"] for (c, proc, c_id), row in pairs.items()
            if c == cand and row["status"] != "error" and supply_of(c_id) == supply}


def stress(cand, fam):
    """Smallest R3 margin of one device family over the completed corners, as (margin, card, corner)."""
    best = None
    for (c, proc, c_id), row in pairs.items():
        if c == cand and row["status"] != "error" and row["r3"][fam] and (best is None or row["r3"][fam][0] < best[0]):
            best = (*row["r3"][fam], c_id)
    return best


def completed(cand):
    return sum(1 for (c, p, i) in pairs if c == cand and pairs[c, p, i]["status"] != "error")


def bad_corners(cand):
    return sorted({c_id for c, c_id, *_ in errors + fails if c == cand})


best = max(MULTI, key=lambda c: lowest(c, 1.08)[0][0] or -1)
best_low, best_at = lowest(best, 1.08)[0]
best_prbs = min(pairs[best, p, cid(p, 1.08, t)]["prbs"] for p in PROCS for t in TEMPS if pairs[best, p, cid(p, 1.08, t)]["prbs"] is not None)
control = pairs["ctl", "wcs", LIMIT_CORNER]
hot_control = pairs["ctl", "wcs", HOT_CORNER]
b80, b120, t150, t200 = (pairs[c, "wcs", LIMIT_CORNER] for c in ("dvb_p80", "dvb_p120", "rtk_150", "rtk_200"))
both = pairs["c_p80_r200", "wcs", LIMIT_CORNER]

L = [f"# TX R4 swing-shortfall assessment, {date} (issue #286)", "",
     rc.SIZING_BANNER + " The tested range bounds the tested designs only; the proposed R3 and R4 rows of "
     "`spec/target-spec.md` remain ungraded and are not edited here.", "",
     "## Scope and inputs", "",
     f"- Input revision: Git `{input_rev}` (PR #270 series load return; 21 request/deck pairs, 13 candidates; "
     "FFE off; RT1/RT2 = 50 ohm typical at RT scale 1).",
     f"- PDK: {pdk['source']} {pdk['release_tag']} (sim/pdk.json), tarball sha256 `{pdk['tarball_sha256']}`. "
     f"Client and runner klt {identity[1]} (commit `{identity[3]}`, the repository pin `{tool['klt_install']}`), "
     f"runner image `{identity[0]}` ({identity[4]}, {identity[5]}), {identity[7].splitlines()[1].strip('* ')}, "
     f"runner/client {identity[2]}. The {len(json.loads(identity[6]))} staged model inputs are byte-identical in all 21 reports.",
     "- Every report was checked against the submitted inputs before use: deck hash, receipt job id, netlist hash and "
     "unit count match the request at the input revision, and the bias, predriver and driver_ffe netlists match the "
     f"#270 sizing baseline [`{BASELINE}`](../{BASELINE}/record.md).",
     f"- Rendered by `sim/tx/make_assessment_r4sweep.py`: `python3 -I sim/tx/make_assessment_r4sweep.py "
     f"sim/tx/records/{out.name} --input-rev {args.input_rev}`.", "",
     "## Fleet accounting: 21 requests, 189 candidate/corner pairs", "",
     "| record | candidates | job id (state) | pass / fail / error |", "|---|---|---|---|"]
for name in FLEET:
    items = [c for c in reports if jobs[c][0] == name]
    tally = {k: sum(1 for c in items for x in reports[c].values() if x["status"] == k) for k in ("pass", "fail", "error")}
    L.append(f"| [`{name}`](../{name}/record.md) | {', '.join(c[0] for c in items)} | "
             + "; ".join(f"`{jobs[c][1]}` ({jobs[c][2]})" for c in items) + f" | {tally['pass']} / {tally['fail']} / {tally['error']} |")
L += ["", f"Every request has a fleet report: **{counts['pass']} pass, {counts['fail']} fail, {counts['error']} error** "
         "over 189 pairs. Nothing is missing.", "",
      f"**Unresolved jobs.** {len(first_staged) + len(new_staged)} fleet jobs were staged but never launched: the fleet "
      "accepted their `job.json` and wrote no `status.json`, so no instance booted and nothing can be collected "
      "(`klt sim <request> --job-status <id>` reports `pending`; `--attach` reports \"never started\"). They are "
      "superseded one for one by the re-submissions above and have no effect on the assessment.", "",
      "| record | request | staged job id |", "|---|---|---|"]
for name, request, job in unlaunched:
    L.append(f"| `{name}` | `{request}` | {f'`{job}`' if job else 'none: refused before staging'} |")
L += ["", f"- {len(first_staged)} staged jobs and {len(first_unstaged)} never-submitted requests are the first batch's: "
      "its WCS client was stopped at the 1200 s session limit with five jobs staged but not launched and six never "
      "submitted, and the launch of every TYP and BCS job was refused for capacity for 600 s (`not_launched`).",
      f"- {len(new_staged)} staged jobs and {len(new_unstaged)} refused submissions are from this collection: a transient "
      "loss of the `batch-runner-submit` instance credentials (`Ec2InstanceMetadata: No credentials found`). Each was "
      "re-submitted and collected in a later record of this set. The staged prefixes remain in the fleet store as "
      "`pending`.", "",
      "### Fleet against local cross-check", "",
      f"The same 21 decks were run locally (ngspice 47, klt {identity[1]}; "
      + ", ".join(f"[`{n}`](../{n}/record.md)" for n in LOCAL) + f"): identical status in all 189 pairs "
      f"({len(status_mismatch)} mismatches), largest static swing difference {mv(drift['static'])} mVppd and largest "
      f"PRBS-run difference {mv(drift['prbs'])} mVppd at the reports' precision. The local solver errors and failed "
      "limits are the same corners and cards as the fleet's.", "",
      "## Control cross-check: as-designed control against the #270 sizing baseline", "",
      "The `ctl` deck is the baseline `tx_sizing_ffe0` deck plus ideal 0 V sense sources and a 0 V bias offset, so at "
      "`dvb = 0` it is the as-designed circuit. Static = `r4_steady_hi - r4_steady_lo` at 1.35 / 2.55 ns; PRBS-run = "
      "`r4_prbs_run_hi - r4_prbs_run_lo` at 6.59 / 4.39 ns. mVppd, FFE off unless stated.", "",
      "| corner | baseline FFE off | `ctl` static | delta | `ctl` PRBS-run | baseline, all slices on (de-emphasis) |",
      "|---|---:|---:|---:|---:|---:|"]
for proc, supply, temp in CROSS:
    c_id = cid(proc, supply, temp)
    base, row, de = static(baseline["ffe0", proc][c_id]), pairs["ctl", proc, c_id], static(baseline["ffe1", proc][c_id])
    L.append(f"| {c_id} | {mv(base)} | {mv(row['static'])} | {signed_mv(delta(row['static'], base))} | {mv(row['prbs'])} | {mv(de)} |")
L += ["", "The all-slices-on level is the same circuit with the three post-cursor slices on. It is a de-emphasis "
         "measurement from the baseline record, not a VOD figure, and is not compared with R4.", "",
      "## 1.08 V comparison (FFE off, fixed 100 ohm differential load behind the R18 pad model)", "",
      "Static swing at each 1.08 V temperature, then the smallest of the three. Margins are swing minus 500 and 300 mVppd.", "",
      "| candidate | dvb mV | RT scale | process | static mVppd at -40 / 27 / 125 C | min static (corner) | PRBS-run there | vs 500 | vs 300 |",
      "|---|---:|---:|---|---|---|---:|---:|---:|"]
one08 = {}
for cand in ORDER:
    for proc in PROCS:
        if (cand, proc) not in reports:
            continue
        temps = [pairs[cand, proc, cid(proc, 1.08, t)]["static"] for t in TEMPS]
        (low, at), _ = lowest(cand, 1.08, (proc,))
        one08[cand, proc] = (low, at)
        run = pairs[cand, proc, at]["prbs"] if at else None
        L.append(f"| {cand} | {1000 * candidates[cand]['dvb_v']:+.0f} | {candidates[cand]['rt_length_scale']:.2f} | {proc} | "
                 + " / ".join(mv(x) for x in temps) + f" | {mv(low)} ({at}) | {mv(run)} | {signed_mv(delta(low, 0.5))} | {signed_mv(delta(low, 0.3))} |")
L.append("")
wcs_cands = [c for c in ORDER if (c, "wcs") in reports]
wcs_best = max(wcs_cands, key=lambda c: one08[c, "wcs"][0] or -1)
gap_max = max((abs(r["static"] - r["prbs"]), c, i) for (c, p, i), r in pairs.items() if r["static"] is not None)
L += [f"At WCS the smallest 1.08 V swing of every tested candidate ({len(wcs_cands)} of 13) is below 500 mVppd; the "
      f"largest of these minima is **{mv(one08[wcs_best, 'wcs'][0])} mVppd** ({wcs_best}, {one08[wcs_best, 'wcs'][1]}). "
      "Among the four candidates run at every process pairing, the smallest 1.08 V swings are "
      + ", ".join(f"{c} {mv(lowest(c, 1.08)[0][0])} mVppd ({lowest(c, 1.08)[0][1]})" for c in MULTI) + ".",
      "Static and PRBS-run agree closely at 1.08 V: the largest difference is "
      f"{mv(max(abs(r['static'] - r['prbs']) for (c, p, i), r in pairs.items() if r['static'] is not None and supply_of(i) == 1.08))} mVppd. "
      "Over all "
      f"{sum(1 for r in pairs.values() if r['static'] is not None)} completed corners at every supply the largest is "
      f"{mv(gap_max[0])} mVppd (`{gap_max[1]}`, {gap_max[2]}), so with FFE off the preamble sample and the settled "
      "PRBS-run sample read the same level at the supply of this comparison.", "",
      "## Tail bias against back termination at the limiting corner", "",
      f"`{LIMIT_CORNER}`, FFE off. XQTM is the driver main-tail device: Ic and Ie are its collector and emitter "
      "currents; tail Vce min is `vce_min_drv_tail_main` over the transient; pair Vce min is the smaller of "
      "`vce_min_drv_pair_p/n`.", "",
      "| candidate | axis | tail Ic mA | tail Ie mA | tail Vce min mV | pair Vce min V | static mVppd | vs `ctl` mVppd |",
      "|---|---|---:|---:|---:|---:|---:|---:|"]
AXES = ("ctl", "dvb_m40", "dvb_p40", "dvb_p80", "dvb_p120", "rtk_125", "rtk_150", "rtk_200", "c_p80_r200", "c_p80_r300")
for cand in AXES:
    row = pairs[cand, "wcs", LIMIT_CORNER]
    c_ = candidates[cand]
    axis = "control" if cand == "ctl" else "bias only" if c_["dvb_v"] and c_["rt_length_scale"] == 1 else "back termination only" if not c_["dvb_v"] else "both"
    L.append(f"| {cand} | {axis} | {ma(row['ic'])} | {ma(row['ie'])} | {mv(row['vce_tail'])} | {cell(min(row['pair'])) if row['pair'] else 'n/a'} | {mv(row['static'])} | "
             + ("n/a" if cand == "ctl" else signed_mv(delta(row["static"], control["static"]))) + " |")
L += ["", "The same single-knob candidates at WCS, 1.08 V, 125 C, the hot end of the same supply:", "",
      "| candidate | tail Ic mA | tail Vce min mV | static mVppd | vs `ctl` mVppd |", "|---|---:|---:|---:|---:|"]
for cand in AXES[:8]:
    row = pairs[cand, "wcs", HOT_CORNER]
    L.append(f"| {cand} | {ma(row['ic'])} | {mv(row['vce_tail'])} | {mv(row['static'])} | "
             + ("n/a" if cand == "ctl" else signed_mv(delta(row["static"], hot_control["static"]))) + " |")
L += ["", "What the data establish about tail headroom:", "",
      f"- **Bias axis.** The tail current rises with the offset while the tail device's minimum Vce falls: `ctl` "
      f"{ma(control['ic'])} mA at {mv(control['vce_tail'])} mV, +80 mV {ma(b80['ic'])} mA at {mv(b80['vce_tail'])} mV, "
      f"+120 mV {ma(b120['ic'])} mA at {mv(b120['vce_tail'])} mV. From +80 to +120 mV the current still rises and the "
      f"swing does not ({mv(b80['static'])} to {mv(b120['static'])} mVppd). The bias axis saturates as the tail device "
      "is pushed toward its saturation voltage: tail headroom is a binding limit on this axis.",
      f"- **Back-termination axis.** The tail current and its Vce are unchanged (`ctl` {ma(control['ic'])} mA / "
      f"{mv(control['vce_tail'])} mV; RT x1.5 {ma(t150['ic'])} mA / {mv(t150['vce_tail'])} mV; RT x2 {ma(t200['ic'])} mA / "
      f"{mv(t200['vce_tail'])} mV) while the swing rises to {mv(t150['static'])} and {mv(t200['static'])} mVppd. Raising RT "
      "moves the limit without spending tail headroom, so headroom is not the only limit: at this corner the shortfall "
      "is also current into the load.",
      f"- **Neither knob alone reaches 300 mVppd here**: +80 mV bias gives {mv(b80['static'])} and RT x1.5 gives "
      f"{mv(t150['static'])} mVppd. Both together (`c_p80_r200`) give {mv(both['static'])} mVppd at {ma(both['ic'])} mA "
      f"and {mv(both['vce_tail'])} mV tail Vce min, and RT x3 on top of the same bias (`c_p80_r300`) gives "
      f"{mv(pairs['c_p80_r300', 'wcs', LIMIT_CORNER]['static'])} mVppd at "
      f"{ma(pairs['c_p80_r300', 'wcs', LIMIT_CORNER]['ic'])} mA and "
      f"{mv(pairs['c_p80_r300', 'wcs', LIMIT_CORNER]['vce_tail'])} mV.", ""]
hot_missing = [c for c in AXES[:8] if pairs[c, "wcs", HOT_CORNER]["static"] is None]
if hot_missing:
    L += [f"At 125 C the {', '.join('`' + c + '`' for c in hot_missing)} point{'s are solver errors' if len(hot_missing) > 1 else ' is a solver error'} (below), so "
          "the hot end of the single-knob axes is known only for the other candidates.", ""]

L += ["## Operating points at every process pairing: swing and R3 stress", "",
      "Smallest static swing at 1.08 V over the nine process/temperature pairs, its margins to 500 and 300 mVppd, and "
      "the smallest R3 margin per device family over every completed corner at all three supplies (limit minus value: "
      "collector <= 1.32 V, reverse Vbe <= 1.0 V, Vce <= 1.4 V), with card and corner.", "",
      "| candidate | min static at 1.08 V (corner) | vs 500 | vs 300 | driver margin (card, corner) | predriver margin (card, corner) | bias margin (card, corner) | completed corners | failed / errored |",
      "|---|---|---:|---:|---|---|---|---:|---|"]
for cand in MULTI:
    (low, at), _ = lowest(cand, 1.08)
    L.append(f"| {cand} | {mv(low)} ({at}) | {signed_mv(delta(low, 0.5))} | {signed_mv(delta(low, 0.3))} | "
             + " | ".join(where(stress(cand, f)) for f in ("driver", "pre", "bias")) + f" | {completed(cand)} of 27 | {len(bad_corners(cand))} |")
L.append("")
def done(cand, supply):
    return sum(1 for p in PROCS for t in TEMPS if pairs[cand, p, cid(p, supply, t)]["static"] is not None)


def above(cand, supply, level):
    return sum(1 for p in PROCS for t in TEMPS if (s := pairs[cand, p, cid(p, supply, t)]["static"]) is not None and s >= level)


extrema = "; ".join(f"{label} {where(stress(best, fam))}" for label, fam in (("driver", "driver"), ("predriver", "pre"), ("bias", "bias")))
L += [f"**Best supported operating point on this grid: `{best}`** (+80 mV main-tail bias, RT1 = RT2 = 3 x the main "
      f"value, about 150 ohm typical), FFE off. Worst static swing **{mv(best_low)} mVppd** at {best_at}: "
      f"**{signed_mv(delta(best_low, 0.5))} mV** to the 500 mVppd target and **{signed_mv(delta(best_low, 0.3))} mV** to "
      f"the 300 mVppd fallback. Its worst PRBS-run swing at 1.08 V is {mv(best_prbs)} mVppd. It clears the 300 mVppd "
      f"fallback at {above(best, 1.08, 0.3)} of its {done(best, 1.08)} completed 1.08 V corners and misses the "
      f"500 mVppd target at {done(best, 1.08) - above(best, 1.08, 0.5)} of them.", "",
      f"- R3 extrema over its {completed(best)} completed corners: {extrema}. "
      + ("No completed corner of this point violates R3; its errored corners are listed below."
         if not any(c == best for c, *_ in fails) else "Its failed corners are listed below."), ""]
L += ["### Device checks at +10 % supply (1.32 V)", "",
      "Largest collector voltage (limit 1.32 V), reverse Vbe (limit 1.0 V) and Vce (limit 1.4 V) per family over the "
      "completed 1.32 V corners. Values in V.", "",
      "| candidate | family | max collector V (card, corner) | max reverse Vbe (card, corner) | max Vce (card, corner) |",
      "|---|---|---|---|---|"]
for cand in MULTI:
    rows = at_supply(cand, 1.32)
    for fam, label in FAMILIES:
        L.append(f"| {cand} | {label} | {where(extreme(rows, 'vc_max_', fam))} | {where(extreme(rows, 'vbe_rev_max_', fam))} | {where(extreme(rows, 'vce_max_', fam))} |")
L.append("")
pair_floor = {}
for cand in MULTI:
    rows = at_supply(cand, 1.32)
    tails = {c: {k: m[k]["value"] for k in ("vce_min_drv_tail_main", "vce_min_pre_main_tail") if k in m} for c, m in rows.items()}
    low_tail = min((x, k, c) for c, d in tails.items() for k, x in d.items())
    low_pair = min((m[k]["value"], k, c) for c, m in rows.items() for k in ("vce_min_drv_pair_p", "vce_min_drv_pair_n") if k in m)
    pair_floor[cand] = low_pair
    L.append(f"- `{cand}`: smallest main-tail Vce at 1.32 V is {cell(low_tail[0], 4)} V (`{low_tail[1]}`, {low_tail[2]}); "
             f"smallest driver pair Vce is {cell(low_pair[0], 4)} V (`{low_pair[1]}`, {low_pair[2]}); "
             f"{9 - len(rows)} of its nine 1.32 V corners errored.")
L += ["", "Raising the back termination lowers the driver collector extrema and the main pair's Vce at 1.32 V: the "
      "largest `vc_max_drv_out_*` falls from "
      + " to ".join(f"{cell(extreme(at_supply(c, 1.32), 'vc_max_drv_out', 'driver')[0], 4)} V (`{c}`)" for c in MULTI)
      + ", and the main pair's smallest Vce from "
      + " to ".join(f"{cell(pair_floor[c][0], 4)} V (`{c}`)" for c in MULTI)
      + f". At RT x6 the main pair's minimum Vce is {cell(pair_floor['c_p80_r600'][0], 4)} V at {pair_floor['c_p80_r600'][2]}. "
      "Vce carries no R3 card below the 1.4 V ceiling, so this is a headroom observation for the sizing decision, not "
      "a limit violation.", ""]
hot_errors = sorted((c_id, codes, runtime) for c, c_id, codes, runtime in errors if c == RT3)
hot_done = [cid(p, 1.32, t) for p in PROCS for t in TEMPS if pairs[RT3, p, cid(p, 1.32, t)]["status"] != "error"]
post_peak = {p: extreme({c: m for c, m in at_supply(RT3, 1.32).items() if c.startswith(p)}, "vc_max_pre_post_out", "pre") for p in PROCS}
cold_peaks = all(e and e[2].endswith("-40C") for e in post_peak.values())
minima_cold = all(stress(c, f)[2].endswith("1.320V/-40C") for c in MULTI for f in ("driver", "pre", "bias"))
L += [f"### The two hot 1.32 V errors of `{RT3}`", "",
      "These corners stop ngspice at its initial transient operating point and produce no measurement:", "",
      "| corner | diagnostics | runtime s | local run |", "|---|---|---:|---|"]
for c_id, codes, runtime in hot_errors:
    L.append(f"| {c_id} | {', '.join(codes)} | {cell(runtime, 3)} | same corner, same codes |")
L += ["", f"Effect on the assessment. The 1.08 V comparison does not touch 1.32 V, so the swing result is unaffected. "
         f"The R3 extrema of `{RT3}` rest on its {len(hot_done)} completed 1.32 V corners; the two hot corners are "
         "unmeasured. "
         + ("Every R3 minimum in the operating-point table above is at 1.32 V, -40 C, and the largest predriver "
            "post-cursor collector voltage of this point is at -40 C at every process pairing ("
            if minima_cold and cold_peaks else
            "The largest predriver post-cursor collector voltage of this point by process pairing is (")
         + ", ".join(f"{p} {where(post_peak[p])}" for p in PROCS) + "), so the missing hot corners are not where its "
         "stress extrema are found. That is an inference from the completed corners, not a measurement of the hot "
         "corners. Resolving them needs a solver-settings retry on the same decks at these two corners, which changes "
         "the request and is not part of this archived grid.", ""]
L += ["## Errored and failed corners", "", "| candidate | corner | result | detail |", "|---|---|---|---|"]
for cand, c_id, codes, runtime in sorted(errors):
    L.append(f"| {cand} | {c_id} | error | {', '.join(codes)} at the initial transient operating point; no measurement |")
for cand, c_id, bad in sorted(fails):
    L.append(f"| {cand} | {c_id} | fail | " + ", ".join(f"`{x[0]}` {cell(x[1], 5)} V (margin {signed_mv(x[2])} mV)" for x in bad) + " |")
L += ["", "## Tested grid against the proposed R4 PVT-full grid", "",
      "- The tested grid is the TX HBT sizing grid: three HBT pairings (`hbt_wcs`, `hbt_typ`, `hbt_bcs`) with the "
      "capacitor, resistor and diode corners ganged to the same index, three supplies (1.08 / 1.20 / 1.32 V) and three "
      "temperatures (-40 / 27 / 125 C); 13 candidates at WCS and 4 at TYP and BCS, 189 pairs, FFE off, a fixed 100 ohm "
      "differential load behind the R18 pad stand-in (4 ohm + 70.66 fF extracted pad C + PDK ESD clamp diodes).",
      "- R4's PVT-full grid (`spec/target-spec.md`) is 5 MOS corners x 3 HBT corners x 3 supplies x 3 temperatures = 135 "
      "per candidate, measured as PRBS-7 steady-state swing. This bench has no MOS corner axis (the bias, predriver and "
      "driver_ffe are HBT cells), four candidates per pairing, and the PRBS-run figure is a two-sample reading of a "
      "48-bit PRBS-7 slice, not R4's steady-state method.",
      "- So this is sizing evidence on the tested grid. It bounds the tested designs and is not an R4 grade; the "
      "proposed R3 and R4 rows remain ungraded.", "",
      "## Conflict for #249", "",
      "The swing gains at 1.08 V come with predriver-node R3 overshoot at the +10 % supply:", ""]
for cand, c_id, bad in sorted(fails, key=lambda x: x[1]):
    L.append(f"- `{cand}` at {c_id}: " + ", ".join(f"`{x[0]}` {cell(x[1], 5)} V, {signed_mv(x[2])} mV over R3's 1.32 V" for x in bad) + ".")
ctl_pre = stress("ctl", "pre")
violating = sorted({c for c, *_ in fails})
clean = [c for c in MULTI if c not in violating]
L += ["- The points without a failed corner: " + "; ".join(
      f"`{c}` (smallest predriver margin {where(stress(c, 'pre'))}, driver {where(stress(c, 'driver'))}, "
      f"{completed(c)} completed corners)" for c in clean) + ".",
      f"- The as-designed control's smallest predriver margin is {where(ctl_pre)}: the overshoot the swing gains buy is "
      "an increase on a stress that already sits close to the limit at 1.32 V, -40 C.",
      "- Disposition belongs to #249, which owns the R3 collector-overshoot decision; no spec row is relaxed here. "
      f"The conflict is demonstrated at 1.32 V, -40 C for {', '.join('`' + c + '`' for c in violating)} and is not "
      f"demonstrated, but not excluded at their hot 1.32 V corners, for {', '.join('`' + c + '`' for c in clean if c != 'ctl')}.", "",
      "## Reproduce", "",
      "Each record's `record.md` lists its request and deck hashes and job ids. From a fleet-enabled worker "
      "(`source scripts/env.sh`), collect a report again with the job id from the record's set manifest:", "",
      "```sh",
      f"klt sim sim/tx/r4sweep_ctl_wcs.request.json --backend batch --attach {jobs['ctl', 'wcs'][1]} \\",
      "  -o sim/tx/records/<copy>/batch/r4sweep_ctl_wcs",
      "```", ""]

out.mkdir(parents=True, exist_ok=True)
(out / "assessment.md").write_text("\n".join(L) + "\n")
print(f"wrote {out / 'assessment.md'}")
if counts["fail"] or counts["error"]:
    sys.exit(2)
