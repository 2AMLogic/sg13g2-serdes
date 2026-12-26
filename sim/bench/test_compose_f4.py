#!/usr/bin/env python3
"""Test for sim/bench/compose_f4.py (issue #460): the F4 grade composed from a TX-only and a CTLE-only record.

    uv run --no-project --with "numpy==2.3.4" -- python -I sim/bench/test_compose_f4.py

Synthetic reports (no simulation), as in test_make_record_f4.py: the composition of two partial records
must give the grade one record holding all four members gives, and a composed record is written once.
"""
import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import compose_f4 as cf  # noqa: E402
import make_record_f4 as mr  # noqa: E402
import test_make_record_f4 as t  # noqa: E402


def record(out, reports):
    """A run_f4.sh-shaped record directory from synthetic reports, graded by the renderer."""
    out.mkdir()
    t.write_requests(out)
    (out / "batch-set.json").write_text(json.dumps(t.envelope(reports)))
    for name, rep in reports.items():
        (out / (name + ".report.json")).write_text(json.dumps(rep))
    return mr.main(out)[0]


def test_composition_equals_the_single_record_grade():
    reps = t.full(10.5)
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        whole = record(root / "20200101-000000-a-f4-ffe-ctle", reps)
        tx_dir, ctle_dir = root / "20200101-000001-b-f4-ffe-ctle", root / "20200101-000002-c-f4-ffe-ctle"
        tx, ctle = record(tx_dir, {m: reps[m] for m in t.TX}), record(ctle_dir, {t.CTLE: reps[t.CTLE]})
        assert len(whole["combined"]) == 27 and not tx["combined"] and not ctle["combined"]
        assert len(tx["r5"]) == 27 and not tx["r10"] and len(ctle["r10"]) == 27 and not ctle["r5"]
        out = root / "20200101-000003-d-f4-ffe-ctle-composed"
        composed, text = cf.main(tx_dir, ctle_dir, out)
        for key in ("r10", "r5", "combined", "tx_corners", "ctle_corners", "excluded_corners"):
            assert composed[key] == whole[key], key
        assert composed["sources"] == {"tx": tx_dir.name, "ctle": ctle_dir.name}
        assert sorted(composed["input_sha256"]) == sorted(
            [f"{tx_dir.name}/{p}" for p in whole["input_sha256"] if t.CTLE not in p and p != "batch-set.json"]
            + [f"{tx_dir.name}/batch-set.json"]
            + [f"{ctle_dir.name}/{p}" for p in whole["input_sha256"] if t.CTLE in p or p == "batch-set.json"])
        assert composed["input_sha256"][f"{ctle_dir.name}/batch-set.json"] == ctle["input_sha256"]["batch-set.json"]
        assert "**Composed from two fleet records.**" in text and tx_dir.name in text and ctle_dir.name in text
        assert "all 32 (4 FFE x 8 CTLE) are composed at 27 of 27 corners." in text
        assert sorted(p.name for p in out.iterdir()) == ["grade.json", "record.md"]
        assert json.loads((out / "grade.json").read_text()) == composed
        try:
            cf.main(tx_dir, ctle_dir, out)
        except FileExistsError:
            pass
        else:
            raise AssertionError("a composed record is written once")
        record(root / "20200101-000004-e-f4-ffe-ctle", {t.TX[0]: reps[t.TX[0]]})
        try:
            cf.main(root / "20200101-000004-e-f4-ffe-ctle", ctle_dir, root / "20200101-000005-f-f4-ffe-ctle-composed")
        except ValueError as exc:
            assert "three f4_ffe_pulse reports" in str(exc)
        else:
            raise AssertionError("a TX record without all three TX members must be refused")
        try:
            cf.main(tx_dir, root / "20200101-000004-e-f4-ffe-ctle", root / "20200101-000006-g-f4-ffe-ctle-composed")
        except ValueError as exc:
            assert "f4_ctle_ac_dense report" in str(exc)
        else:
            raise AssertionError("a CTLE record without the CTLE report must be refused")


if __name__ == "__main__":
    test_composition_equals_the_single_record_grade()
    print("test_compose_f4: OK")
