#!/usr/bin/env python3
"""Test for sim/bench/compose_f4.py (issue #460): the F4 grade composed from a TX-only and a CTLE-only record.

    uv run --no-project --with "numpy==2.3.4" -- python -I sim/bench/test_compose_f4.py

Synthetic reports (no simulation), as in test_make_record_f4.py: the composition of two partial records
must give the grade one record holding all four members gives, and a composed record is written once.
"""
import errno
import json
import os
import pathlib
import sys
import tempfile
from unittest.mock import patch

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


def models(hbt_digest):
    return [{"name": "cornerHBT.lib", "sha256": "1" * 64},
            {"name": "sg13g2_hbt_mod.lib", "sha256": hbt_digest}]


def worker(hbt_digest):
    return {"worker_environment": {"model_inputs": models(hbt_digest)},
            "runner_model_inputs": list(reversed(models(hbt_digest)))}


def fleet_reports():
    reps = t.full(10.5)
    for rep in reps.values():
        rep["environment"].update(remote=worker("a" * 64), staged_model_inputs=models("a" * 64))
    return reps


def test_composition_equals_the_single_record_grade():
    reps = fleet_reports()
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


def test_model_provenance_before_composition():
    reps = fleet_reports()
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        tx_dir = root / "tx"
        record(tx_dir, {m: reps[m] for m in t.TX})
        env = reps[t.CTLE]["environment"]
        for case, remote, staged, reason in (
            ("different-run", worker("b" * 64), models("b" * 64), "sg13g2_hbt_mod.lib"),
            ("different-shard", {"fleet": [worker("a" * 64), worker("b" * 64)]},
             models("a" * 64), "sg13g2_hbt_mod.lib"),
            ("missing-library", {"runner_model_inputs": models("a" * 64)[:1]},
             models("a" * 64)[:1], "sg13g2_hbt_mod.lib"),
            ("missing-worker-inputs", {}, models("a" * 64), "model inputs"),
        ):
            env.update(remote=remote, staged_model_inputs=staged)
            ctle_dir, out = root / case, root / (case + "-composed")
            record(ctle_dir, {t.CTLE: reps[t.CTLE]})
            try:
                cf.main(tx_dir, ctle_dir, out)
            except ValueError as exc:
                assert t.CTLE in str(exc) and reason in str(exc), str(exc)
            else:
                raise AssertionError(f"Published {case}")
            assert not out.exists()


def test_zero_pair_corner_in_both_grading_paths():
    reps = fleet_reports()
    corner = reps[t.CTLE]["corners"][0]
    for code in range(8):
        t.fail_measurement(corner, f"ctle_c{code}_im15g_v")
    cid = corner["corner_id"]
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        whole = record(root / "whole", reps)
        record(root / "tx", {m: reps[m] for m in t.TX})
        record(root / "ctle", {t.CTLE: reps[t.CTLE]})
        composed, text = cf.main(root / "tx", root / "ctle", root / "composed")
        assert composed["combined"] == whole["combined"]
        row = composed["combined"][cid]
        assert row["pairs"] == 0 and row["best"] is None
        assert row["isi_grid"] == [[None] * 8 for _ in mr.CODES]
        assert sorted(row["excluded_pairs"]) == [
            [ffe, ctle, f"CTLE code {ctle}: missing or non-finite complex samples"]
            for ffe in mr.CODES for ctle in range(8)]
        assert composed["r5"][cid]["complete"] and composed["r10"][cid]["complete"]
        for rendered in (text, (root / "whole/record.md").read_text()):
            assert "all 32 (4 FFE x 8 CTLE) are composed at 26 of 27 corners" in rendered
            line = next(line for line in rendered.splitlines() if line.startswith(f"- `{cid}`: 0 of 32"))
            for code in range(8):
                assert f"CTLE code {code}: missing or non-finite complex samples (FFE 0..3 with CTLE {code})" in line


def test_interrupted_composition_can_be_retried():
    real_link = os.link

    def disk_full_on_markdown(src, dst):
        if dst.name == "record.md":
            assert (dst.parent / "grade.json").exists()
            raise OSError(errno.ENOSPC, "injected disk full")
        real_link(src, dst)

    reps = fleet_reports()
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        tx_dir, ctle_dir, out = root / "tx", root / "ctle", root / "composed"
        record(tx_dir, {m: reps[m] for m in t.TX})
        record(ctle_dir, {t.CTLE: reps[t.CTLE]})
        with patch.object(os, "link", disk_full_on_markdown):
            try:
                cf.main(tx_dir, ctle_dir, out)
            except OSError as exc:
                assert exc.errno == errno.ENOSPC
            else:
                raise AssertionError("Expected a publication error")
        assert not out.exists()
        grade, text = cf.main(tx_dir, ctle_dir, out)
        assert json.loads((out / "grade.json").read_bytes()) == grade
        assert (out / "record.md").read_text() == text


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
    print("test_compose_f4: OK")
