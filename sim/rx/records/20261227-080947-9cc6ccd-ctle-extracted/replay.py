"""Replay this record's comparison from the archived inputs; write comparison.json to stdout and verify record.md.

    source scripts/env.sh && python3 -I sim/rx/records/20261227-080947-9cc6ccd-ctle-extracted/replay.py

Verifies the archived extraction, simulator input and report against sim/bench's F4 fixtures and
the pinned PDK hashes, replays the schematic record's f4-grade.json, and recomposes both CTLE
responses with the archived TX pulses. Needs numpy (the repository .venv after setup-env.sh).
"""
import pathlib
import sys

record = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(record.parents[3] / "sim" / "bench"))
import compare_f4_extracted as ce  # noqa: E402
import make_record_f4 as f4  # noqa: E402

grade = ce.build(record)
ce.verify_existing(record / ce.COMPARISON, f4.grade_json(grade))
if ce.render(grade) != (record / ce.RECORD).read_text():
    raise SystemExit("record.md disagrees with the archived inputs")
sys.stdout.write((record / ce.COMPARISON).read_text())
