#!/usr/bin/env python3
"""Exercise F4 report collection without starting a fleet run."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[2]
MEMBERS = ("f4_ffe_pulse_typ", "f4_ffe_pulse_bcs", "f4_ffe_pulse_wcs", "f4_ctle_ac_dense")
KLT_STUB = """#!/usr/bin/env python3
import json, os, pathlib, sys

args = sys.argv[1:]
requests = args[2:args.index("--max-in-flight")]
members = pathlib.Path(args[args.index("-o") + 1])
members.mkdir(parents=True, exist_ok=True)
(members / "argv.txt").write_text("\\n".join(args))
results = []
for request, status in zip(requests, os.environ["F4_TEST_STATUSES"].split(","), strict=True):
    name = request.removesuffix(".request.json")
    report = members / name / "report.json"
    job = "job-" + name
    if status in ("missing", "late"):
        results.append({"request": request, "status": "error", "report": None, "exit_code": 4,
                        "error": {"code": "not_launched", "message": "pending budget exceeded"},
                        "job_id": None, "job_ids": [job], "expected_report": str(report)})
        if status == "late":
            report.parent.mkdir(parents=True)
            report.write_text(json.dumps({"status": "pass", "environment": {"remote": {"job_id": job}}}))
    else:
        if status != "lost":
            report.parent.mkdir(parents=True)
            report.write_text(json.dumps({"status": status, "environment": {"remote": {"job_id": job}}}))
        results.append({"request": request, "status": "pass" if status == "lost" else status,
                        "report": str(report), "job_id": job, "job_ids": [job]})
print(json.dumps({"requests": results}))
sys.exit(int(os.environ["F4_TEST_BATCH_RC"]))
"""


def executable(path, script):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(script)
    path.chmod(0o755)


def run(root, statuses=(), batch_rc=0, *, stale_deck=False, klt=KLT_STUB, capacity_retries=None):
    subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(REPO), str(root)], check=True)
    sources = [REPO / rel for rel in ("sim/bench/run_f4.sh", "sim/tools/record-dir.sh", "scripts/klt-lib.sh",
                                      "design/rx/netlists/ctle.spice")]
    for pattern in ("f4_*.sp", "f4_*.request.json"):
        sources.extend((REPO / "sim/bench").glob(pattern))
    for source in sources:
        dst = root / source.relative_to(REPO)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dst)
    executable(root / "design/check-netlists.sh", "#!/bin/bash\nexit 0\n")
    executable(root / "scripts/check-ci.sh", '#!/bin/bash\n[[ "$1" == sim-decks && "$F4_TEST_STALE" == 0 ]]\n')
    executable(root / "bin/klt", klt)
    env = dict(os.environ, PATH=f"{root / 'bin'}:{os.environ['PATH']}", PDK_ROOT=str(root / "pdk"),
               F4_TEST_REPO=str(root),
               F4_TEST_STATUSES=",".join(statuses), F4_TEST_BATCH_RC=str(batch_rc),
               F4_TEST_STALE=str(int(stale_deck)))
    env.pop("F4_CAPACITY_RETRIES", None)
    if capacity_retries is not None:
        env["F4_CAPACITY_RETRIES"] = str(capacity_retries)
    return subprocess.run(["bash", str(root / "sim/bench/run_f4.sh")], env=env, text=True, capture_output=True)


def flag(record, name):
    """The value the stubbed klt received for `name` in the one record's batch invocation."""
    argv = (record / "members/argv.txt").read_text().split("\n")
    return argv[argv.index(name) + 1]


def only_record(repo):
    record, = (repo / "sim/bench/records").iterdir()
    return record


def assert_portable(record, statuses):
    batch = json.loads((record / "batch-set.json").read_text())
    assert len(batch["requests"]) == len(statuses)
    for name, entry, status in zip(MEMBERS, batch["requests"], statuses):
        assert entry["request"] == f"{name}.request.json"
        path = f"members/{name}/report.json"
        if status in ("missing", "late"):
            assert entry["report"] is None and entry["status"] == "error"
            assert entry["exit_code"] == 4 and entry["error"]["code"] == "not_launched"
            assert entry["job_ids"] == ["job-" + name]
            assert entry["expected_report"] == path
            assert (record / path).exists() == (status == "late")
            if status == "late":
                assert json.loads((record / path).read_text())["status"] == "pass"
        else:
            assert entry["report"] == path
            assert json.loads((record / path).read_text())["status"] == status
        assert not (record / f"{name}.report.json").exists()
        request = f"{name}.request.json"
        assert (record / "inputs/sim/bench" / request).read_bytes() == (REPO / "sim/bench" / request).read_bytes()


def retry_klt(argv):
    """Run the pinned klt batch scheduler with a synthetic worker and no fleet transport."""
    from functools import partial
    from unittest.mock import patch
    from klayout_tools.cli import main as klt_main
    from klayout_tools.sim_set import BATCH_NO_CAPACITY_CODE, SimError, run_sim_set
    from klayout_tools.sim_staging import netlist_closure

    sys.path.insert(0, str(REPO / "sim/bench"))
    from test_make_record_f4 import CTLE, passing_corner, report

    def worker(request, **kwargs):
        path = Path(request)
        req = json.loads(path.read_bytes())
        member = path.name.removesuffix(".request.json")
        corners = []
        if member == CTLE:
            # Mutate the checkout after archival, as the first submission hits
            # capacity. On retry, the synthetic measurement follows the model
            # sections read from the path klt actually resubmitted.
            working_path = Path(os.environ["F4_TEST_REPO"]) / "sim/bench" / path.name
            working = json.loads(working_path.read_bytes())
            models = {p["name"]: p for p in working["corners"]["process"]}
            if models["hbt_wcs"]["sections"] != models["hbt_bcs"]["sections"]:
                models["hbt_wcs"]["sections"] = models["hbt_bcs"]["sections"]
                working_path.write_text(json.dumps(working))
                raise SimError("synthetic capacity refusal", code=BATCH_NO_CAPACITY_CODE)
            wcs = next(p for p in req["corners"]["process"] if p["name"] == "hbt_wcs")
            peak = {"hbt_wcs": 9.0, "hbt_bcs": 11.0}[wcs["sections"][0]["section"]]
            gains = {f"ctle_c{k}_g5g_db": peak * k / 7 for k in range(8)}
            gains.update({f"ctle_c{k}_g0p1g_db": 0.0 for k in range(8)})
            corners.append(passing_corner("hbt_wcs/1.080V/-40C", gains))
        rep = report(corners, member)
        closure = netlist_closure(req, str((path.parent / req["netlist"]).resolve()))
        rep["environment"] = {"netlist_sha256": closure[0]["sha256"], "netlist_closure": closure,
                              "remote": {"job_id": "job-" + member}}
        return rep

    scheduler = partial(run_sim_set, run=worker, sleep=lambda seconds: None)
    with patch("klayout_tools.cli.sim_cmd.run_sim_set", scheduler):
        return klt_main(argv)


def test_retry_grades_archived_request(repo):
    wrapper = f'#!/bin/sh\nexec {shlex.quote(sys.executable)} -I {shlex.quote(__file__)} "$@"\n'
    result = run(repo, klt=wrapper)
    record = only_record(repo)
    assert result.returncode == 0, result.stderr + (record / "batch-set.stderr.txt").read_text()
    name = MEMBERS[-1] + ".request.json"
    manifest = json.loads((record / "members/set-manifest.json").read_text())
    assert next(r for r in manifest["requests"] if r["request"] == name)["attempts"] == 2
    original = (REPO / "sim/bench" / name).read_bytes()
    assert (repo / "sim/bench" / name).read_bytes() != original
    assert (record / "inputs/sim/bench" / name).read_bytes() == original
    subprocess.run([sys.executable, "-I", str(REPO / "sim/bench/make_record_f4.py"), str(record)], check=True)
    grade = json.loads((record / "grade.json").read_text())
    row = grade["r10"]["hbt_wcs/1.080V/-40C"]
    assert row["complete"] and row["peaking"][-1] == 9.0 and row["reasons"] == ["c7 9.00 dB < 10"]


def test_f4_freshness(repo):
    subprocess.run(["git", "clone", "-q", "--shared", str(REPO), str(repo)], check=True)
    for rel in ("scripts/check-ci.sh", "sim/bench/gen_f4.py"):
        shutil.copy2(REPO / rel, repo / rel)
    command = ["bash", "scripts/check-ci.sh", "sim-decks"]
    subprocess.run(command, cwd=repo, check=True)
    subprocess.run(command, cwd=repo, env=dict(os.environ, GIT_NOGLOB_PATHSPECS="1"), check=True)
    files = sorted((repo / "sim/bench").glob("f4_*.sp"))
    files += sorted((repo / "sim/bench").glob("f4_*.request.json"))
    assert len(files) == 8
    for path in files:
        original = path.read_bytes()
        edited = original.replace(b"Rload padp padn 100", b"Rload padp padn 50") if path.suffix == ".sp" else original
        path.write_bytes(edited if edited != original else original + b"\n")
        result = subprocess.run(command, cwd=repo, text=True, capture_output=True)
        diagnostic = f"{path.relative_to(repo)} differs from its generator output"
        assert result.returncode != 0 and diagnostic in result.stdout, result.stdout + result.stderr
        path.write_bytes(original)

    # Even when the generators emit nothing, an unreadable index must fail the gate.
    for generator in ("sim/rx/tools/gen_requests.py", "sim/bench/gen_r6_r20.py", "sim/bench/gen_f4.py"):
        (repo / generator).write_text("")
    bad_index = repo / "bad-index"
    bad_index.write_bytes(b"invalid git index")
    result = subprocess.run(command, cwd=repo, env=dict(os.environ, GIT_INDEX_FILE=str(bad_index)),
                            text=True, capture_output=True)
    assert result.returncode == 1 and "cannot list indexed paths" in result.stderr, result.stdout + result.stderr


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, statuses, rc in (
            ("success", ("pass",) * 4, 0),
            ("batch-failure", ("pass", "error", "pass", "pass"), 4),
            ("partial", ("pass", "missing", "pass", "pass"), 4),
            ("late", ("pass", "pass", "pass", "late"), 4),
            ("no-capacity", ("missing",) * 4, 4),
        ):
            result = run(root / name, statuses, rc)
            assert result.returncode == rc, result.stdout + result.stderr
            record = only_record(root / name)
            assert (record / "exit-codes.txt").read_text().startswith(f"batch-set exit={rc}\n")
            moved = record.rename(root / f"{name}-moved")
            assert_portable(moved, statuses)

        assert flag(root / "success-moved", "--wait-for-capacity") == "600"
        assert flag(root / "success-moved", "--capacity-retries") == "1"
        result = run(root / "retries", ("pass",) * 4, 0, capacity_retries=4)
        assert result.returncode == 0, result.stderr
        assert flag(only_record(root / "retries"), "--wait-for-capacity") == "600"
        assert flag(only_record(root / "retries"), "--capacity-retries") == "4"
        result = run(root / "retries-bad", ("pass",) * 4, 0, capacity_retries="two")
        assert result.returncode == 3 and "F4_CAPACITY_RETRIES" in result.stderr
        assert not (root / "retries-bad/sim/bench/records").exists()

        result = run(root / "lost-report", ("pass", "lost", "pass", "pass"), 0)
        assert result.returncode != 0 and "NO REPORT" in result.stdout
        record = only_record(root / "lost-report")
        envelope = json.loads((record / "batch-set.json").read_text())
        assert not (record / envelope["requests"][1]["report"]).exists()
        assert all((record / entry["report"]).is_file() for i, entry in enumerate(envelope["requests"]) if i != 1)

        result = run(root / "stale", ("pass",) * 4, 0, stale_deck=True)
        assert result.returncode == 3 and "generated simulation decks or requests are stale" in result.stderr
        assert not (root / "stale/sim/bench/records").exists()
        test_retry_grades_archived_request(root / "retry")
        test_f4_freshness(root / "freshness")
    print("test_run_f4: OK")


if __name__ == "__main__":
    if sys.argv[1:2] == ["sim"]:
        sys.exit(retry_klt(sys.argv[1:]))
    main()
