#!/usr/bin/env python3
"""Exercise F4 report collection without starting a fleet run."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

REPO = Path(__file__).resolve().parents[2]
MEMBERS = ("f4_ffe_pulse_typ", "f4_ffe_pulse_bcs", "f4_ffe_pulse_wcs", "f4_ctle_ac_dense")
KLT_STUB = """#!/usr/bin/env python3
import json, os, pathlib, sys

args = sys.argv[1:]
requests = args[2:args.index("--max-in-flight")]
members = pathlib.Path(args[args.index("-o") + 1])
results = []
for request, status in zip(requests, os.environ["F4_TEST_STATUSES"].split(","), strict=True):
    report = members / request.removesuffix(".request.json") / "report.json"
    if status == "missing":
        results.append({"request": request, "status": "error", "report": None,
                        "expected_report": str(report)})
    else:
        report.parent.mkdir(parents=True)
        report.write_text(json.dumps({"status": status}))
        results.append({"request": request, "status": status, "report": str(report)})
print(json.dumps({"requests": results}))
sys.exit(int(os.environ["F4_TEST_BATCH_RC"]))
"""


def executable(path, script):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(script)
    path.chmod(0o755)


def run(root, statuses, batch_rc, *, copy_fails=False, stale_deck=False):
    subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(REPO), str(root)], check=True)
    for rel in ("sim/bench/run_f4.sh", "sim/tools/record-dir.sh", "scripts/klt-lib.sh"):
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / rel, dst)
    executable(root / "design/check-netlists.sh", "#!/bin/bash\nexit 0\n")
    executable(root / "scripts/check-ci.sh", '#!/bin/bash\n[[ "$1" == sim-decks && "$F4_TEST_STALE" == 0 ]]\n')
    executable(root / "bin/klt", KLT_STUB)
    executable(root / "bin/cp", """#!/bin/bash
if [[ "$F4_TEST_COPY_FAILS" == 1 && "$1" == */members/f4_ffe_pulse_typ/report.json ]]; then
    echo "simulated report copy failure" >&2
    exit 1
fi
exec "$F4_TEST_REAL_CP" "$@"
""")
    env = dict(os.environ, PATH=f"{root / 'bin'}:{os.environ['PATH']}", PDK_ROOT=str(root),
               F4_TEST_STATUSES=",".join(statuses), F4_TEST_BATCH_RC=str(batch_rc),
               F4_TEST_COPY_FAILS=str(int(copy_fails)), F4_TEST_STALE=str(int(stale_deck)),
               F4_TEST_REAL_CP=shutil.which("cp"))
    return subprocess.run(["bash", str(root / "sim/bench/run_f4.sh")], env=env, text=True, capture_output=True)


def only_record(repo):
    record, = (repo / "sim/bench/records").iterdir()
    return record


def assert_portable(record, statuses):
    batch = json.loads((record / "batch-set.json").read_text())
    assert len(batch["requests"]) == len(statuses)
    for name, entry, status in zip(MEMBERS, batch["requests"], statuses):
        assert entry["request"] == f"{name}.request.json"
        if status == "missing":
            assert entry["report"] is None
            assert entry["expected_report"] == f"{name}.report.json"
            assert not (record / entry["expected_report"]).exists()
        else:
            assert entry["report"] == f"{name}.report.json"
            assert json.loads((record / entry["report"]).read_text())["status"] == status
    assert not (record / "members").exists()


def test_f4_freshness(repo):
    subprocess.run(["git", "clone", "-q", "--shared", str(REPO), str(repo)], check=True)
    for rel in ("scripts/check-ci.sh", "sim/bench/gen_f4.py"):
        shutil.copy2(REPO / rel, repo / rel)
    command = ["bash", "scripts/check-ci.sh", "sim-decks"]
    subprocess.run(command, cwd=repo, check=True)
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


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, statuses, rc in (
            ("success", ("pass",) * 4, 0),
            ("batch-failure", ("pass", "error", "pass", "pass"), 4),
            ("partial", ("pass", "missing", "pass", "pass"), 4),
            ("no-capacity", ("missing",) * 4, 4),
        ):
            result = run(root / name, statuses, rc)
            assert result.returncode == rc, result.stdout + result.stderr
            record = only_record(root / name)
            assert (record / "exit-codes.txt").read_text().startswith(f"batch-set exit={rc}\n")
            moved = record.rename(root / f"{name}-moved")
            assert_portable(moved, statuses)

        result = run(root / "copy-failure", ("pass",) * 4, 0, copy_fails=True)
        assert result.returncode != 0 and "simulated report copy failure" in result.stderr
        record = only_record(root / "copy-failure")
        envelope = json.loads((record / "batch-set.json").read_text())
        assert all(Path(entry["report"]).is_file() for entry in envelope["requests"])

        result = run(root / "stale", ("pass",) * 4, 0, stale_deck=True)
        assert result.returncode == 3 and "generated simulation decks or requests are stale" in result.stderr
        assert not (root / "stale/sim/bench/records").exists()
        test_f4_freshness(root / "freshness")
    print("test_run_f4: OK")


if __name__ == "__main__":
    main()
