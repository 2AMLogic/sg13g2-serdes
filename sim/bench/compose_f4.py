#!/usr/bin/env python3
"""Compose the F4 grade of issue #460 from two `run_f4.sh` record directories.

    python3 -I sim/bench/compose_f4.py <tx record> <ctle record> <new record directory>

<tx record> returned the three loaded TX reports (`f4_ffe_pulse_{typ,bcs,wcs}`) and <ctle record>
the dense CTLE report (`f4_ctle_ac_dense`); no fleet attempt launched all four members
(shared-budget refusals, `batch_no_capacity`). Both directories first pass the renderer's own
checks (deck hashes, submitted request snapshots, batch envelope and job IDs). The grade is then
the one `make_record_f4.main` takes inside one record: R5 from the TX reports, R10 from the CTLE
report, the combined TX FFE -> CH-A -> CTLE response from both, per corner. The new directory
holds only `grade.json` and `record.md`; the reports stay in their records, which `grade.json`
names under `sources`, with every input path prefixed by its record's name. It is created
atomically once both outputs are ready. Needs numpy (`uv run --no-project --with "numpy==2.3.4" -- ...`).
"""
import ctypes
import errno
import json
import os
import pathlib
import re
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import make_record_f4 as mr  # noqa: E402

CTLE = mr.MEMBERS[3]


def load(source, wanted):
    """Check the whole source record, then select the members it contributes."""
    batch_digest, members = mr.collected_reports(source)
    actual = mr.input_hashes(batch_digest, members)
    grade = source / "grade.json"
    markdown = source / "record.md"
    if os.path.lexists(grade):
        try:
            published = json.loads(grade.read_bytes())
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError(f"{grade}: invalid published grade: {exc}") from exc
        pins = published.get("input_sha256") if isinstance(published, dict) else None
        if not isinstance(pins, dict):
            raise ValueError(f"{grade}: missing input_sha256 map")
        changed = actual.keys() ^ pins.keys()
        changed.update(path for path in actual.keys() & pins.keys() if actual[path] != pins[path])
        if changed:
            raise ValueError(f"{grade}: input_sha256 disagrees with the collected inputs: {', '.join(sorted(changed))}")
    elif os.path.lexists(markdown):
        _, text = mr.build_record(source, members, actual)
        mr.verify_existing(markdown, text)

    selected = {name: members[name] for name in wanted}
    if any(m.report is None for m in selected.values()):
        raise ValueError("the TX record must hold the three f4_ffe_pulse reports and the CTLE record the "
                         "f4_ctle_ac_dense report")
    inputs = mr.input_hashes(batch_digest, selected)
    return selected, {f"{source.name}/{path}": digest for path, digest in inputs.items()}


def model_hashes(entries, source):
    """Index a staged or worker manifest by filename, independent of entry order and client metadata."""
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"{source}: missing model inputs")
    hashes = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError(f"{source}: invalid model input {entry!r}")
        name, digest = entry.get("name"), entry.get("sha256")
        if not isinstance(name, str) or not name or name in hashes:
            raise ValueError(f"{source}: missing or duplicate model input name {name!r}")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError(f"{source}: invalid model input SHA-256 for {name}")
        hashes[name] = digest
    return hashes


def verify_shared_models(members):
    """The four F4 requests stage the same HBT, CAP and DIO libraries and their dependencies."""
    reference = None
    for member, collected in members.items():
        rep = collected.report
        manifests = []
        for index, worker in enumerate(mr.report_workers(rep)):
            if worker is None:  # A lost shard supplied no measurements.
                continue
            source = f"{member} worker {worker.get('job_id') or index}"
            captured = (worker.get("worker_environment") or {}).get("model_inputs")
            runner = worker.get("runner_model_inputs")
            if captured is None and runner is None:
                raise ValueError(f"{source}: missing worker model inputs")
            if captured is not None:
                manifests.append((source, captured))
            if runner is not None:
                manifests.append((source + " runner_model_inputs", runner))
        if not manifests:
            raise ValueError(f"{member}: no worker model inputs")
        staged = rep["environment"].get("staged_model_inputs")
        if staged is not None:
            manifests.append((member + " staged_model_inputs", staged))
        for source, entries in manifests:
            hashes = model_hashes(entries, source)
            if reference is None:
                reference, reference_source = hashes, source
            elif hashes != reference:
                different = sorted(name for name in hashes.keys() | reference.keys()
                                   if hashes.get(name) != reference.get(name))
                raise ValueError(f"{source}: model inputs differ from {reference_source}: {', '.join(different)}")


def rename_exclusive(stage, out):
    """Publish a complete directory without replacing even an empty reservation."""
    if os.name == "nt":  # os.rename on Windows already refuses an existing destination.
        os.rename(stage, out)
        return
    libc = ctypes.CDLL(None, use_errno=True)
    src, dst = os.fsencode(stage), os.fsencode(out)
    if b"\0" in src or b"\0" in dst:
        raise ValueError("Embedded null byte in record directory path")
    if sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        at_fdcwd, rename_noreplace = -100, 1
        libc.renameat2.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        result = libc.renameat2(at_fdcwd, src, at_fdcwd, dst, rename_noreplace)
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        rename_excl = 4
        libc.renamex_np.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
        result = libc.renamex_np(src, dst, rename_excl)
    else:
        raise OSError(errno.ENOTSUP, "Atomic no-replace directory rename unavailable", out)
    if result != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), out)


def main(tx_dir, ctle_dir, out):
    out = pathlib.Path(out)
    if os.path.lexists(out):
        raise FileExistsError(f"{out} already exists. F4 records are append-only.")
    tx_dir, ctle_dir = pathlib.Path(tx_dir).resolve(), pathlib.Path(ctle_dir).resolve()
    if tx_dir.name == ctle_dir.name and tx_dir != ctle_dir:
        raise ValueError(f"Distinct source records share the input path prefix {tx_dir.name!r}")
    tx, tx_inputs = load(tx_dir, mr.MEMBERS[:3])
    ctle, ctle_inputs = load(ctle_dir, [CTLE])
    members = {**tx, **ctle}
    verify_shared_models(members)
    sources = {"tx": tx_dir.name, "ctle": ctle_dir.name}
    inputs = dict(sorted((tx_inputs | ctle_inputs).items()))
    record, text = mr.build_record(out, members, inputs, sources)
    if not record["combined"]:
        raise ValueError("no corner has both TX and CTLE analyses")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = pathlib.Path(tmp) / "record"
        stage.mkdir()
        mr.publish(stage, json.dumps(record, indent=1, sort_keys=True, allow_nan=False) + "\n", text)
        rename_exclusive(stage, out)
    return record, text


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__.strip().splitlines()[2].strip())
    try:
        main(*sys.argv[1:])
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from None
