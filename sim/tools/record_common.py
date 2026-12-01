"""Shared helpers for the sim/*/make_record*.py renderers.

The renderers run as `python3 -I`, which drops the script directory from
sys.path, so each one inserts <repo>/sim/tools before importing this module.
Table rendering stays in the renderers; only the pin loading, the pins
header, the staged-deck hash, the report / error recovery with its run-summary
and failing-corner lines, and the evidence-labelling banner live here.
"""
import hashlib
import json
import pathlib

# Leading words of the evidence-labelling banner used by the TX records.
SIZING_BANNER = "**Sizing evidence, not a spec result and not a measurement.**"


def load_pins(repo):
    """Return (pdk, toolchain) dicts from sim/pdk.json and layout/toolchain.json."""
    repo = pathlib.Path(repo)
    return (json.loads((repo / "sim" / "pdk.json").read_text()),
            json.loads((repo / "layout" / "toolchain.json").read_text()))


def val(corner, name):
    """Value of the measurement `name` in a klt corner dict, or None."""
    for m in corner.get("measurements", []):
        if m["name"] == name:
            return m.get("value")
    return None


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def exit_codes(out):
    """Lines of <out>/exit-codes.txt, stripped of surrounding whitespace."""
    return (pathlib.Path(out) / "exit-codes.txt").read_text().strip().splitlines()


def report_or_error(out, name):
    """Return (report, None) for <out>/<name>.report.json, else (None, message).

    The message is the klt error recovered from <name>.stderr.txt, else the
    last stderr line, else "no report written". A missing stderr file is fine.
    """
    out = pathlib.Path(out)
    rp = out / f"{name}.report.json"
    if rp.exists():
        return json.loads(rp.read_text()), None
    errp = out / f"{name}.stderr.txt"
    err = errp.read_text() if errp.exists() else ""
    msg = "no report written"
    try:
        msg = json.loads(err[err.index("{"):])["error"]["message"]
    except Exception:
        msg = (err.strip().splitlines() or [msg])[-1]
    return None, msg


def pins_header(pdk, tool):
    """Lines of the `## Pins and inputs` header shared by the TX records."""
    return ["## Pins and inputs",
            f"- PDK: {pdk['source']} {pdk['release_tag']} (sim/pdk.json), tarball sha256 `{pdk['tarball_sha256']}`",
            f"- klt: `{tool['klt_last_verified_commit']}`"]


def deck_sha(rep, sp_path):
    """Deck hash for a pins bullet: the staged `environment.netlist_sha256` of the
    run's report `rep`, backticked. The deck the simulator used is the one the run
    recorded; the working-tree deck may have changed since an archived run, so
    fall back to the hash of `sp_path` only when `rep` is None or recorded no
    staged hash, and say so.
    """
    staged = rep["environment"].get("netlist_sha256") if rep else None
    return (f"`{staged}`" if staged
            else f"`{sha(sp_path)}` (working tree; the run recorded no staged hash)")


def load_reports(out, pairs):
    """(reports, missing) over (label, report stem) `pairs`: {label: report} for
    the stems that wrote <out>/<stem>.report.json, in `pairs` order, and
    [(label, error message)] for the rest (see report_or_error).
    """
    reps, missing = {}, []
    for label, stem in pairs:
        rep, msg = report_or_error(out, stem)
        if rep is not None:
            reps[label] = rep
        else:
            missing.append((label, msg))
    return reps, missing


def run_status_lines(reps, missing):
    """Run-summary bullets: `- <label>: NO REPORT: <msg>` for each (label, msg) in
    `missing`, then the `- <label>: status **...** (...)` line of each (label,
    report) in `reps`, as load_reports returns them.
    """
    lines = []
    for label, msg in missing:
        lines.append(f"- {label}: NO REPORT: {msg}")
    for label, rep in reps.items():
        rem = rep["environment"].get("remote") or {}
        lines.append(f"- {label}: status **{rep['status']}** ({rep['passed']}/{rep['corner_count']} corners pass, "
                     f"{rep.get('failed', 0)} fail, {rep['errored']} error), backend job `{rem.get('job_id')}`")
    return lines


def bad_corner_lines(corners, sort_rows=False):
    """Lines of the `## Failing or erroring corners (kept, not dropped)` section for
    the corners in `corners` ({label: [corner, ...]}) whose status is not pass/ok
    -- in report order, or sorted by (label, corner_id) when `sort_rows` -- else
    [].
    """
    bad = [(label, k) for label, cs in corners.items() for k in cs if k.get("status") not in ("pass", "ok")]
    if not bad:
        return []
    if sort_rows:
        bad = sorted(bad, key=lambda t: (t[0], t[1]["corner_id"]))
    lines = ["## Failing or erroring corners (kept, not dropped)", ""]
    for label, k in bad:
        d = (k.get("diagnostics") or [{}])[0]
        lines.append(f"- {label}/{k['corner_id']}: {k.get('status')} {d.get('code') or ''} "
                     f"{(d.get('message') or '')[:240]}".rstrip())
    lines.append("")
    return lines
