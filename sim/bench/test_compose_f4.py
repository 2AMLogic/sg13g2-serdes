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
import subprocess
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


def test_composed_record_sets_the_earlier_ctle_beside_the_revised_one():
    reps = fleet_reports()
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        earlier_dir = root / "20200101-000000-a-f4-ffe-ctle"
        earlier = record(earlier_dir, dict(reps, **{t.CTLE: t.ctle_report(8.0)}))
        tx_dir, ctle_dir = root / "20200101-000001-b-f4-ffe-ctle", root / "20200101-000002-c-f4-ffe-ctle"
        record(tx_dir, {m: reps[m] for m in t.TX})
        record(ctle_dir, {t.CTLE: reps[t.CTLE]})
        out = root / "20200101-000003-d-f4-ffe-ctle-composed"
        composed, text = cf.main(tx_dir, ctle_dir, out, earlier_dir)
        cmp = composed["comparison"]
        assert cmp["baseline"]["record"] == earlier["record"] and len(cmp["corners"]) == 27
        row = cmp["corners"]["hbt_wcs/1.320V/125C"]
        assert row["today"]["c7_g5g_db"] == 8.0 and row["revised"]["c7_g5g_db"] == 10.5
        assert row["today"]["cursor_v"] == earlier["combined"]["hbt_wcs/1.320V/125C"]["cursor_v"]
        assert "## Revised CTLE against the earlier circuit (issue #475)" in text
        # The baseline is read back from a published grade.json, so a record rendered against it
        # re-renders identically when it is a compose source.
        assert cf.published_baseline(out)["record"] == earlier["record"]
        whole_dir = root / "20200101-000004-e-f4-ffe-ctle"
        whole_dir.mkdir()
        t.write_requests(whole_dir)
        (whole_dir / "batch-set.json").write_text(json.dumps(t.envelope(reps)))
        for name, rep in reps.items():
            (whole_dir / (name + ".report.json")).write_text(json.dumps(rep))
        whole, text = mr.main(whole_dir, earlier_dir)
        assert whole["comparison"] == composed["comparison"]
        assert cf.published_baseline(whole_dir)["record"] == earlier["record"]
        selected, _ = cf.load(whole_dir, mr.MEMBERS)
        assert set(selected) == set(mr.MEMBERS)
        (whole_dir / "grade.json").write_text(json.dumps(whole | {"comparison": None}))
        (whole_dir / "record.md").write_text(text)
        try:
            cf.load(whole_dir, mr.MEMBERS)
        except ValueError as exc:
            assert "disagrees with the current inputs" in str(exc)
        else:
            raise AssertionError("a record whose comparison was dropped must not re-render cleanly")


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


def test_changed_published_inputs_are_refused_on_either_source():
    reps = fleet_reports()
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        tx, ctle, out = root / "tx", root / "ctle", root / "composed"
        record(tx, {m: reps[m] for m in t.TX})
        record(ctle, {t.CTLE: reps[t.CTLE]})
        for source, member, measurement in ((tx, t.TX[0], "ffe0_ss_hi_v"), (ctle, t.CTLE, "ctle_c7_g5g_db")):
            report = source / (member + ".report.json")
            original = report.read_bytes()
            changed = json.loads(original)
            next(m for m in changed["corners"][0]["measurements"] if m["name"] == measurement)["value"] -= 3
            report.write_text(json.dumps(changed))
            try:
                cf.main(tx, ctle, out)
            except ValueError as exc:
                assert source.name in str(exc) and report.name in str(exc), str(exc)
            else:
                raise AssertionError(f"Published a result using changed bytes from {report}")
            assert not out.exists()
            report.write_bytes(original)

        # Unpublished runs can still be composed from their verified inputs.
        for source in (tx, ctle):
            (source / "grade.json").unlink()
            (source / "record.md").unlink()
        grade, _ = cf.main(tx, ctle, out)
        assert len(grade["combined"]) == 27


def test_markdown_only_sources_must_match_before_composition():
    reps = fleet_reports()
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        tx, ctle, out = root / "tx", root / "ctle", root / "composed"
        tx_grade = record(tx, {m: reps[m] for m in t.TX})
        ctle_grade = record(ctle, {t.CTLE: reps[t.CTLE]})
        for source, member, metric in ((tx, t.TX[0], "ffe0_ss_hi_v"), (ctle, t.CTLE, "ctle_c7_g5g_db")):
            (source / "grade.json").unlink()
            md = source / "record.md"
            rendered = md.read_bytes()
            report = source / (member + ".report.json")
            original = report.read_bytes()
            changed = json.loads(original)
            next(m for m in changed["corners"][0]["measurements"] if m["name"] == metric)["value"] -= 0.2
            report.write_text(json.dumps(changed))
            try:
                cf.main(tx, ctle, out)
            except ValueError as exc:
                assert f"{md} disagrees with the current inputs" in str(exc), str(exc)
            else:
                raise AssertionError(f"Published despite the conflicting {md}")
            assert not out.exists() and md.read_bytes() == rendered
            assert not (source / "grade.json").exists()
            report.write_bytes(original)

        md = ctle / "record.md"
        annotated = md.read_bytes() + b"\n## Erratum (2026-12-26): corrected tool pin.\n"
        md.write_bytes(annotated)
        grade, _ = cf.main(tx, ctle, out)
        assert grade["r5"] == tx_grade["r5"] and grade["r10"] == ctle_grade["r10"]
        assert md.read_bytes() == annotated
        assert all(not (source / "grade.json").exists() for source in (tx, ctle))


def test_every_surviving_source_output_must_agree_with_the_inputs():
    reps = fleet_reports()
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        tx, ctle, out = root / "tx", root / "ctle", root / "composed"
        record(tx, {m: reps[m] for m in t.TX})
        record(ctle, {t.CTLE: reps[t.CTLE]})

        def refused(path, changed, keep_other=True):
            other = path.with_name("record.md" if path.name == "grade.json" else "grade.json")
            original, other_original = path.read_bytes(), other.read_bytes()
            assert changed != original
            path.write_bytes(changed)
            if not keep_other:
                other.unlink()
            try:
                cf.main(tx, ctle, out)
            except ValueError as exc:
                assert f"{path} disagrees with the current inputs" in str(exc), str(exc)
            else:
                raise AssertionError(f"Published despite the conflicting {path}")
            assert not out.exists() and path.read_bytes() == changed and other.exists() == keep_other
            path.write_bytes(original)
            other.write_bytes(other_original)

        for source, section in ((tx, "r5"), (ctle, "r10")):
            # A changed result with intact input pins, with and without the Markdown beside it.
            path = source / "grade.json"
            grade = json.loads(path.read_bytes())
            row = next(iter(grade[section].values()))
            row["complete"] = not row["complete"]
            for keep_other in (True, False):
                refused(path, mr.grade_json(grade).encode(), keep_other)
            # A changed Markdown beside an intact grade.
            path = source / "record.md"
            refused(path, path.read_bytes().replace(b"0", b"9", 1))

        for source in (tx, ctle):
            md = source / "record.md"
            md.write_bytes(md.read_bytes() + b"\n## Erratum (2026-12-26): corrected tool pin.\n")
        cf.main(tx, ctle, out)


def test_selected_members_keep_their_own_late_reports_and_pins():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        tx, ctle = root / "tx", root / "ctle"
        grades = {}
        for source in (tx, ctle):
            reps = fleet_reports()
            if source == ctle:
                for member, metric in ((t.TX[0], "ffe0_ss_hi_v"), (t.CTLE, "ctle_c7_g5g_db")):
                    measurements = reps[member]["corners"][0]["measurements"]
                    next(m for m in measurements if m["name"] == metric)["value"] *= 0.9
            for member, rep in reps.items():
                rep["environment"]["remote"]["job_id"] = f"{source.name}-{member}"
            batch = t.write_members(source, reps)
            for entry in batch["requests"]:
                member = entry["request"].removesuffix(".request.json")
                if member in (t.TX[0], t.CTLE) or (member == t.TX[1] and source == ctle):
                    entry.update(status="error", expected_report=entry["report"], report=None,
                                 job_ids=[f"{source.name}-{member}"], error={"code": "not_launched"})
            (source / "batch-set.json").write_text(json.dumps(batch))
            grades[source], _ = mr.main(source)

        composed, text = cf.main(tx, ctle, root / "out")
        assert composed["r5"] == grades[tx]["r5"] != grades[ctle]["r5"]
        assert composed["r10"] == grades[ctle]["r10"] != grades[tx]["r10"]
        assert set(composed["late_reports"]) == {t.TX[0], t.CTLE}
        expected_pins = {f"{s.name}/batch-set.json": grades[s]["input_sha256"]["batch-set.json"] for s in (tx, ctle)}
        for member in mr.MEMBERS:
            source = ctle if member == t.CTLE else tx
            for path in (f"members/{member}/report.json", f"inputs/sim/bench/{member}.request.json"):
                expected_pins[f"{source.name}/{path}"] = grades[source]["input_sha256"][path]
            if member in (t.TX[0], t.CTLE):
                job = f"{source.name}-{member}"
                status = grades[source]["late_reports"][member]
                assert composed["late_reports"][member] == status
                assert f"| {member}.request.json | error | not_launched | {job} | {status} |" in text
                assert f"backend job `{job}`" in text
        assert composed["input_sha256"] == expected_pins


def test_destination_claimed_while_staging_keeps_its_inode_and_contents():
    reps = fleet_reports()
    publish = mr.publish
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        tx, ctle = root / "tx", root / "ctle"
        record(tx, {m: reps[m] for m in t.TX})
        record(ctle, {t.CTLE: reps[t.CTLE]})
        for populated in (False, True):
            out = root / ("completed" if populated else "reserved")
            inode = None

            def reserve_after_staging(*args):
                nonlocal inode
                publish(*args)
                subprocess.run(["bash", "-c", '. "$1" && reserve_record_dir "$2" test', "_",
                                mr.repo / "scripts/klt-lib.sh", out], check=True)
                inode = out.stat().st_ino
                if populated:
                    (out / "grade.json").write_bytes(b"another grade")
                    (out / "record.md").write_bytes(b"another record")

            with patch.object(mr, "publish", reserve_after_staging):
                try:
                    cf.main(tx, ctle, out)
                except FileExistsError:
                    pass
                else:
                    raise AssertionError(f"Replaced another writer's directory: {out}")
            assert out.stat().st_ino == inode
            contents = {p.name: p.read_bytes() for p in out.iterdir()}
            assert contents == ({"grade.json": b"another grade", "record.md": b"another record"} if populated else {})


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
