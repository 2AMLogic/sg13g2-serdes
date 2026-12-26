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
exclusively and never rewritten. Needs numpy (`uv run --no-project --with "numpy==2.3.4" -- ...`).
"""
import json
import os
import pathlib
import sys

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


def grade(tx, ct):
    """The R10, R5 and combined grades of `make_record_f4.main`, over already verified corner data."""
    r10, r5, comb = {}, {}, {}
    for k in sorted(ct, key=mr.order):
        peak, steps, reasons = mr.r10_row(ct[k])
        if any(p is not None for p in peak):
            r10[mr.cid_of(k)] = dict(peaking=peak, steps=steps, reasons=reasons, complete=None not in peak)
    for k in sorted(tx, key=mr.order):
        rows, dsteps, dreasons = mr.r5_row(tx[k]["codes"])
        r5[mr.cid_of(k)] = dict(codes=rows, steps=dsteps, reasons=dreasons, complete=all(d["complete"] for d in rows),
                                tx_corner_id=tx[k]["corner_id"])
    for k in sorted(set(tx) & set(ct), key=mr.order):
        cid = mr.cid_of(k)
        valid_tx = {code: d for code, d in tx[k]["codes"].items()
                    if not r5[cid]["codes"][code]["reasons"] and all(mr.finite(x) for x in d["h"])}
        res = mr.combined(valid_tx, ct[k])
        best = mr.choose(res)
        if best is None:
            continue
        no_eq = res.get((0, 0), {})
        ctle_only = choose_code(res, 0)
        ffe_only = choose_code(res, 1)
        comb[cid] = dict(
            best=list(best), isi=res[best]["isi"], cursor_v=res[best]["cursor_v"], cursors=res[best]["cursors"],
            isi_no_eq=no_eq.get("isi"), isi_ctle_only=res.get(ctle_only, {}).get("isi"),
            isi_ffe_only=res.get(ffe_only, {}).get("isi"),
            isi_grid=[[res.get((a, b), {}).get("isi") for b in range(8)] for a in mr.CODES],
            cursor_no_eq_v=no_eq.get("cursor_v"), pairs=len(res),
            excluded_pairs=mr.excluded_pairs(valid_tx, ct[k], res, r5[cid]["codes"]))
    return r10, r5, comb


def choose_code(res, axis):
    """The least-ISI pair with FFE code 0 (axis 0) or CTLE code 0 (axis 1)."""
    return mr.choose({kj: v for kj, v in res.items() if kj[axis] == 0})


def main(tx_dir, ctle_dir, out):
    out = pathlib.Path(out)
    tx_reps, tx_requests, tx_inputs, tx_late, tx_executed = load(pathlib.Path(tx_dir))
    ct_reps, ct_requests, ct_inputs, ct_late, ct_executed = load(pathlib.Path(ctle_dir))
    if any(m not in tx_reps for m in mr.MEMBERS[:3]) or CTLE not in ct_reps:
        raise ValueError("the TX record must hold the three f4_ffe_pulse reports and the CTLE record the "
                         "f4_ctle_ac_dense report")
    tx, _, excluded_tx = mr.corner_data({m: tx_reps[m] for m in mr.MEMBERS[:3]}, tx_executed)
    _, ct, excluded_ct = mr.corner_data({CTLE: ct_reps[CTLE]}, ct_executed)
    r10, r5, comb = grade(tx, ct)
    if not comb:
        raise ValueError("no corner has both TX and CTLE data with a usable FFE/CTLE setting pair")
    inputs = prefixed(pathlib.Path(tx_dir), {p: d for p, d in tx_inputs.items() if CTLE not in p})
    inputs.update(prefixed(pathlib.Path(ctle_dir), ct_inputs))
    requests = [ct_requests[[r["request"] for r in ct_requests].index(CTLE + ".request.json")]
                if r["request"] == CTLE + ".request.json" else r for r in tx_requests]
    reps = {m: tx_reps[m] for m in mr.MEMBERS[:3]}
    reps[CTLE] = ct_reps[CTLE]
    late = dict(tx_late, **ct_late)
    record = dict(
        record=out.name, corner_set="27-point HBT-family grid (hbt_typ/bcs/wcs x 1.08/1.2/1.32 V x -40/27/125 C)",
        r10=r10, r5=r5, combined=comb, tx_corners=sorted("/".join(map(str, k)) for k in tx),
        ctle_corners=len(ct), excluded_corners=excluded_tx + excluded_ct,
        input_sha256=dict(sorted(inputs.items())), late_reports=late,
        sources={"tx": pathlib.Path(tx_dir).name, "ctle": pathlib.Path(ctle_dir).name})
    text = mr.render(out, record, reps, [], requests).replace(
        "\n## Corner set against the spec\n",
        "\n" + COMPOSED.format(tx=record["sources"]["tx"], ctle=record["sources"]["ctle"])
        + "\n\n## Corner set against the spec\n", 1)
    record["rendered_record_sha256"] = mr.hashlib.sha256(text.encode("utf-8")).hexdigest()
    os.mkdir(out)
    mr.publish(out, json.dumps(record, indent=1, sort_keys=True, allow_nan=False) + "\n", text)
    return record, text


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__.strip().splitlines()[2].strip())
    try:
        main(*sys.argv[1:])
    except (FileExistsError, ValueError) as exc:
        raise SystemExit(str(exc)) from None
