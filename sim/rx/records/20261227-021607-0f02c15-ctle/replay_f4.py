"""Replay the three archived TX jobs and the local dense RX sweep; write the grade to stdout."""
import json
from pathlib import Path
import sys

record = Path(__file__).resolve().parent
repo = record.parents[3]
sys.path.insert(0, str(repo / "sim/bench"))
import make_record_f4 as f4

source = f4.bench / "records/20261226-221150-5f06a9b-f4-ffe-ctle"
baseline = f4.bench / "records/20261226-122000-43fbdc0-f4-ffe-ctle-composed"
reports, points, pins = {}, {}, {}
for member in f4.MEMBERS:
    request_points, snapshot, digest = f4.verify_request(member, source)
    if member == "f4_ctle_ac_dense":
        request = f4.bench / (member + ".request.json")
        if f4.rc.sha(request) != digest:
            raise ValueError("Local dense AC request differs from the verified request")
        raw = record / (member + ".report.json")
    else:
        request = source / snapshot
        raw = source / "members" / member / "report.json"
    pins[str(request.relative_to(repo))] = digest
    pins[str(raw.relative_to(repo))] = f4.rc.sha(raw)
    reports[member] = json.loads(raw.read_bytes())
    points[member] = request_points
    f4.verify_deck(member, reports[member])

tx, ctle, excluded = f4.corner_data(reports, points)
r10, r5, combined = f4.grade_corners(tx, ctle)
if excluded or len(combined) != 27 or any(row["pairs"] != 32 for row in combined.values()):
    raise ValueError("Expected 32 evaluated pairs at each of 27 shared corners")
grade = dict(record=record.name, input_sha256=pins, r10=r10, r5=r5, combined=combined,
             comparison=f4.comparison(ctle, combined, f4.load_baseline(baseline)))
sys.stdout.write(f4.grade_json(grade))
