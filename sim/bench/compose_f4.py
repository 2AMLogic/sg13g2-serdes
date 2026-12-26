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
import json
import os
import pathlib
import re
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import make_record_f4 as mr  # noqa: E402

CTLE = mr.MEMBERS[3]
COMPOSED = ("**Composed from two fleet records.** The TX members come from `{tx}` and the CTLE member from `{ctle}`; "
            "no member was re-run and no report was altered. Each source record passes the renderer's checks on its "
            "own; the reports stay where their batch envelopes put them, and every CTLE input path below is "
            "prefixed with `{ctle}`. Only the combined response needed both in one place.")


def prefixed(record, inputs):
    """{record-relative path: sha256} keyed as <record name>/<path>."""
    return {"%s/%s" % (record.name, path): digest for path, digest in inputs.items()}


def load(out):
    """Verified reports and inputs of one record directory; a member without a report is simply absent."""
    reps, _, requests, inputs, late, executed = mr.collected_reports(out.resolve())
    return reps, requests, inputs, late, executed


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


def verify_shared_models(reps):
    """The four F4 requests stage the same HBT, CAP and DIO libraries and their dependencies."""
    reference = None
    for member, rep in reps.items():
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


def main(tx_dir, ctle_dir, out):
    out = pathlib.Path(out)
    if os.path.lexists(out):
        raise FileExistsError(f"{out} already exists. F4 records are append-only.")
    tx_reps, tx_requests, tx_inputs, tx_late, tx_executed = load(pathlib.Path(tx_dir))
    ct_reps, ct_requests, ct_inputs, ct_late, ct_executed = load(pathlib.Path(ctle_dir))
    if any(m not in tx_reps for m in mr.MEMBERS[:3]) or CTLE not in ct_reps:
        raise ValueError("the TX record must hold the three f4_ffe_pulse reports and the CTLE record the "
                         "f4_ctle_ac_dense report")
    reps = {m: tx_reps[m] for m in mr.MEMBERS[:3]}
    reps[CTLE] = ct_reps[CTLE]
    verify_shared_models(reps)
    tx, ct, excluded = mr.corner_data(reps, {**tx_executed, CTLE: ct_executed[CTLE]})
    r10, r5, comb = mr.grade_corners(tx, ct)
    if not comb:
        raise ValueError("no corner has both TX and CTLE analyses")
    inputs = prefixed(pathlib.Path(tx_dir), {p: d for p, d in tx_inputs.items() if CTLE not in p})
    inputs.update(prefixed(pathlib.Path(ctle_dir), ct_inputs))
    requests = [ct_requests[[r["request"] for r in ct_requests].index(CTLE + ".request.json")]
                if r["request"] == CTLE + ".request.json" else r for r in tx_requests]
    late = dict(tx_late, **ct_late)
    record = dict(
        record=out.name, corner_set="27-point HBT-family grid (hbt_typ/bcs/wcs x 1.08/1.2/1.32 V x -40/27/125 C)",
        r10=r10, r5=r5, combined=comb, tx_corners=sorted("/".join(map(str, k)) for k in tx),
        ctle_corners=len(ct), excluded_corners=excluded,
        input_sha256=dict(sorted(inputs.items())), late_reports=late,
        sources={"tx": pathlib.Path(tx_dir).name, "ctle": pathlib.Path(ctle_dir).name})
    text = mr.render(out, record, reps, [], requests).replace(
        "\n## Corner set against the spec\n",
        "\n" + COMPOSED.format(tx=record["sources"]["tx"], ctle=record["sources"]["ctle"])
        + "\n\n## Corner set against the spec\n", 1)
    record["rendered_record_sha256"] = mr.hashlib.sha256(text.encode("utf-8")).hexdigest()
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = pathlib.Path(tmp) / "record"
        stage.mkdir()
        mr.publish(stage, json.dumps(record, indent=1, sort_keys=True, allow_nan=False) + "\n", text)
        stage.rename(out)  # A concurrent publisher's complete directory is nonempty and cannot be replaced.
    return record, text


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__.strip().splitlines()[2].strip())
    try:
        main(*sys.argv[1:])
    except (FileExistsError, ValueError) as exc:
        raise SystemExit(str(exc)) from None
