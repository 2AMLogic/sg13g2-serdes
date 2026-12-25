"""Lay a `klt sim --batch-set` envelope out the way every other TX record keeps its reports.

    python3 -I sim/tx/split_batch_set.py <record-dir> [<submit-cwd>]

Reads <record-dir>/batch-set.json (run_sizing.sh r3fix) and, for every member,
copies the report the set wrote under its request directory `.klt/sim/<stem>/` to
`<request-dir>/<stem>.report.json`, the path the make_record_* renderers read, and
rebuilds exit-codes.txt as the set's one aggregate `batch-set exit=...` line (kept from the
runner's own write) followed by one `<set>/<stem> exit=<code>` line per member. A member
that never ran (refused, errored before a report) gets no report and a
`<stem>.stderr.txt` with the set's error, which is what report_or_error recovers.
Each member's `report` pointer in the envelope is then rewritten to the copied
file's record-relative path and the envelope is written back: the set names the
member reports by absolute path under the checkout, which no record may carry.
The `.klt` directories under the request directories are removed afterwards: the
copied report is the evidence, and they embed host paths. The step is idempotent:
a second run leaves every file byte-identical (a member whose copied report already
exists is only repointed, exit-codes.txt is rebuilt, never appended to). Relative
request paths are resolved against <submit-cwd> when given, else against the directory
the set was submitted from, sim/tx (the record's grandparent), else the record itself;
every write and removal stays inside <record-dir>. Exit 1 when a
member has no report, so the runner records the incomplete set.
"""
import json
import pathlib
import shutil
import sys

out = pathlib.Path(sys.argv[1]).resolve()
# where the set's relative paths resolve: the submit directory when named, else sim/tx
# (the record's grandparent, where run_sizing.sh submits from), else the record itself
cwds = [pathlib.Path(sys.argv[2]).resolve()] if len(sys.argv) > 2 else [out.parent.parent, out]


def inside(path):
    return path == out or out in path.parents


def resolve(rel):
    """`rel` as an absolute path: the first base where it exists, else the first base."""
    p = pathlib.Path(rel)
    if p.is_absolute():
        return p.resolve()
    for base in cwds:
        if (base / p).exists():
            return (base / p).resolve()
    return (cwds[0] / p).resolve()


def aggregate_line():
    """The runner's own `batch-set exit=...` line, from the earlier exit-codes.txt, if any."""
    f = out / "exit-codes.txt"
    lines = f.read_text().splitlines() if f.exists() else []
    return next((ln for ln in lines if ln.startswith("batch-set exit=")), None)


envelope = json.loads((out / "batch-set.json").read_text())
codes = [aggregate_line()] if aggregate_line() else []
incomplete = 0
seen_dirs = set()
for entry in envelope["requests"]:
    req = resolve(entry["request"])
    if not inside(req.parent):
        sys.exit(f"split_batch_set.py: request {entry['request']} resolves outside {out}: {req}")
    stem = req.name[: -len(".request.json")]
    seen_dirs.add(req.parent / ".klt")
    tag = req.parent.relative_to(out) / stem
    dest = req.parent / f"{stem}.report.json"
    # the set names a report by absolute path (first run) or record-relative path (a repeat)
    rep_path = resolve(entry["report"]) if entry.get("report") else None
    if rep_path is not None and not rep_path.exists() and not pathlib.Path(entry["report"]).is_absolute():
        rep_path = (out / entry["report"]).resolve()
    if rep_path is not None and rep_path.exists() and rep_path != dest:
        shutil.copyfile(rep_path, dest)
    if dest.exists():
        entry["report"] = str(dest.relative_to(out))
        codes.append(f"{tag} exit={entry['exit_code']}")
    else:
        incomplete += 1
        entry["report"] = None
        err = entry.get("error") or {}
        stderr = req.parent / f"{stem}.stderr.txt"
        stderr.write_text(
            json.dumps({"error": {"message": err.get("message") or "no report written",
                                  "code": err.get("code")}}) + "\n")
        codes.append(f"{tag} exit={entry['exit_code']}")
for d in seen_dirs:
    if inside(d):
        shutil.rmtree(d, ignore_errors=True)
(out / "exit-codes.txt").write_text("\n".join(codes) + "\n")
(out / "batch-set.json").write_text(json.dumps(envelope, indent=2) + "\n")
print(f"split_batch_set.py: {len(envelope['requests'])} members, {incomplete} without a report")
sys.exit(1 if incomplete else 0)
