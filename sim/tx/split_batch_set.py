"""Lay a `klt sim --batch-set` envelope out the way every other TX record keeps its reports.

    python3 -I sim/tx/split_batch_set.py <record-dir> [<submit-cwd>]

Reads <record-dir>/batch-set.json (run_sizing.sh r3fix) and, for every member,
copies the report the set wrote under its request directory `.klt/sim/<stem>/` to
`<request-dir>/<stem>.report.json`, the path the make_record_* renderers read, and
appends one `<set>/<stem> exit=<code>` line per member to exit-codes.txt. A member
that never ran (refused, errored before a report) gets no report and a
`<stem>.stderr.txt` with the set's error, which is what report_or_error recovers.
Each member's `report` pointer in the envelope is then rewritten to the copied
file's record-relative path and the envelope is written back: the set names the
member reports by absolute path under the checkout, which no record may carry.
The `.klt` directories under the request directories are removed afterwards: the
copied report is the evidence, and they embed host paths. The step is idempotent
(a member whose copied report already exists is only repointed). Exit 1 when a
member has no report, so the runner records the incomplete set.
"""
import json
import pathlib
import shutil
import sys

out = pathlib.Path(sys.argv[1]).resolve()
cwd = pathlib.Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else out
envelope = json.loads((out / "batch-set.json").read_text())
codes = [(out / "exit-codes.txt").read_text().rstrip("\n")] if (out / "exit-codes.txt").exists() else []
incomplete = 0
seen_dirs = set()
for entry in envelope["requests"]:
    req = pathlib.Path(entry["request"])
    req = (req if req.is_absolute() else cwd / req).resolve()
    stem = req.name[: -len(".request.json")]
    seen_dirs.add(req.parent / ".klt")
    tag = (req.parent.relative_to(out) / stem) if out in req.parents else pathlib.Path(stem)
    dest = req.parent / f"{stem}.report.json"
    rep_path = pathlib.Path(entry["report"]) if entry.get("report") else None
    if rep_path is not None and not rep_path.is_absolute():
        rep_path = cwd / rep_path
    if rep_path is not None and rep_path.exists():
        shutil.copyfile(rep_path, dest)
    if dest.exists():
        entry["report"] = str(dest.relative_to(out))
        codes.append(f"{tag} exit={entry['exit_code']}")
    else:
        incomplete += 1
        entry["report"] = None
        err = entry.get("error") or {}
        (req.parent / f"{stem}.stderr.txt").write_text(
            json.dumps({"error": {"message": err.get("message") or "no report written",
                                  "code": err.get("code")}}) + "\n")
        codes.append(f"{tag} exit={entry['exit_code']}")
for d in seen_dirs:
    shutil.rmtree(d, ignore_errors=True)
(out / "exit-codes.txt").write_text("\n".join(codes) + "\n")
(out / "batch-set.json").write_text(json.dumps(envelope, indent=2) + "\n")
print(f"split_batch_set.py: {len(envelope['requests'])} members, {incomplete} without a report")
sys.exit(1 if incomplete else 0)
