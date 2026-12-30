#!/usr/bin/env python3
"""Self-test for verification/gen_evidence_map.py, the T1 item 8 evidence map.

    python3 -I verification/test_gen_evidence_map.py

Every test runs against a scratch copy of the declaration, the proposed spec and plan, the pinned
reports, the `klt sim` requests beside their decks and the committed table, so nothing under
verification/ is ever rewritten.
"""
import contextlib
import hashlib
import io
import json
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import gen_evidence_map as gm  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
TX = "sim/tx/records/20261123-211956-ee22e3c-vce/"
RX = "sim/rx/records/"
FFE0_TYP = TX + "tx_sizing_ffe0_typ.report.json"
FFE0_WCS = TX + "tx_sizing_ffe0_wcs.report.json"
FFE1_TYP = TX + "tx_sizing_ffe1_typ.report.json"
MUX = TX + "tx_mos_mux2to1_cml.report.json"
TX_LVL = "sim/tx/records/20261123-035024-5214c04-mos/tx_mos_tx_lvl_cml2cmos.report.json"
PAD_AC = RX + "20261227-021607-0f02c15-ctle/pad_ac.report.json"
FFE0_TYP_PIN = "97ad089b4d23f0e08e1baea49857785569fa5e6bbbaf89812c3b827df36d0961"
ON_FFE0_TYP = {"tx-r4-steady-ffe0-typ", "tx-r7-rise-ffe0-typ", "tx-r16-idd-ffe0-typ"}


def declaration():
    return json.loads((REPO / gm.MAP).read_text(encoding="utf-8"))


def scratch_inputs():
    inputs = [gm.MAP, gm.SPEC, gm.PLAN] + [s["report"] for s in declaration()["sources"]]
    for rel in list(inputs[3:]):
        deck = json.loads((REPO / rel).read_text(encoding="utf-8"))["netlist"]["path"]
        inputs.append(gm.request_path(deck))
        if deck in gm.CTLE_DECKS:
            inputs.append(deck)
    inputs.append(gm.CTLE)
    return inputs


INPUTS = scratch_inputs() + [FFE1_TYP]  # not a source: the same-corner substitute two tests copy over it


def stage(root):
    for rel in INPUTS + [gm.OUT]:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / rel, root / rel)


def build_with(change=lambda root: None):
    """build() against a scratch copy of the inputs, after `change(root)` has mutated it."""
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        stage(root)
        change(root)
        return gm.build(root)


def run_with(change, argv):
    """main() against a mutated scratch copy: its exit status and the table it leaves behind."""
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        stage(root)
        change(root)
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            rc = gm.main(argv, root)
        return rc, (root / gm.OUT).read_text(encoding="utf-8")


def edit(change_dec):
    """A scratch change that rewrites the declaration through `change_dec(dec)`."""
    def apply(root):
        dec = json.loads((root / gm.MAP).read_text(encoding="utf-8"))
        change_dec(dec)
        (root / gm.MAP).write_text(json.dumps(dec, indent=2) + "\n", encoding="utf-8")
    return apply


def source(dec, sid):
    return next(s for s in dec["sources"] if s["id"] == sid)


def trace_dec(dec, tid):
    return next(t for t in dec["traces"] if t["id"] == tid)


def substitute(root, rel, over, sid):
    """Overwrite `rel` with the bytes of `over` and pin source `sid` to the substitute."""
    shutil.copy(root / over, root / rel)
    digest = hashlib.sha256((root / rel).read_bytes()).hexdigest()
    edit(lambda dec: source(dec, sid).__setitem__("sha256", digest))(root)


def expect_exit(change, *needles):
    try:
        build_with(change)
    except SystemExit as e:
        for needle in needles:
            assert needle in str(e.code), f"{needle!r} not in exit message: {e.code!r}"
        return str(e.code)
    raise AssertionError(f"build() did not exit; expected {needles!r} in the message")


def trace(res, tid):
    return res["traces"][tid]


def problem_traces(res):
    return {p.split("trace ")[1].split(" (")[0] for p in res["problems"]}


def test_committed_declaration_builds_and_matches_the_table():
    res = build_with()
    assert res["problems"] == []
    assert gm.render(res) == (REPO / gm.OUT).read_text(encoding="utf-8")


def test_build_keeps_the_validated_trace_index_in_declaration_order():
    res = build_with()
    declared = declaration()["traces"]
    assert list(res["trace_index"]) == [t["id"] for t in declared]
    assert res["trace_index"] == {t["id"]: t for t in declared}


def test_tx_positive_control_is_partial_r4_sizing_evidence():
    e = trace(build_with(), "tx-r4-steady-ffe0-typ")
    assert (e["input"], e["coverage"], e["row"], e["gate"]) == ("ok", "partial", "R4", None)
    assert e["metric"] == "r4_steady_hi = 0.200807 V; r4_steady_lo = -0.201348 V"
    assert abs(e["value"] - 402.155) < 1e-9 and e["result"] == "402.155 mVppd"
    assert (e["corner"], e["process"], e["temperature"], e["supply"]) == \
        ("typ/1.200V/27C", "typ", "27 °C", "vdd 1.2 V")
    assert (e["revision"], e["lane_rate"], e["termination"], e["scope"]) == \
        ("ee22e3c", "10 Gb/s", "100 Ω differential", "component")
    assert e["source_status"].endswith("no limit declared")


def test_rx_positive_control_is_partial_r9_component_evidence():
    e = trace(build_with(), "rx-r9-zdiff-5g-typ")
    assert (e["input"], e["coverage"], e["row"], e["gate"]) == ("ok", "partial", "R9", None)
    assert e["metric"] == "pad_idiff_5g_a = 0.0106157 A"
    assert abs(e["value"] - 94.200) < 1e-3 and e["result"] == "94.2001 Ω"
    assert (e["corner"], e["revision"], e["lane_rate"]) == ("hbt_typ/1.200V/27C", "0f02c15", "unknown")
    assert e["termination"] == "100 Ω differential (2 x 50 Ω ideal to vcm)"


def test_pad_report_must_describe_the_current_ctle():
    expect_exit(lambda root: (root / gm.CTLE).write_text("resized CTLE"),
                "rx-padac-0f02c15", "does not match the current " + gm.CTLE)

    def remove_closure(root):
        path = root / PAD_AC
        report = json.loads(path.read_bytes())
        del report["environment"]["netlist_closure"]
        path.write_text(json.dumps(report))
        edit(lambda dec: source(dec, "rx-padac-0f02c15").update(
            sha256=hashlib.sha256(path.read_bytes()).hexdigest()))(root)
    expect_exit(remove_closure, "rx-padac-0f02c15", "missing netlist closure")


def test_failed_and_missing_measurements_are_kept():
    res = build_with()
    e = trace(res, "tx-r4-steady-ffe0-wcs")
    assert (e["coverage"], e["result"], e["corner"]) == ("failed", "194.138 mVppd", "wcs/1.080V/-40C")
    e = trace(res, "tx-mux-rise-ss-wcs")
    assert (e["coverage"], e["value"]) == ("missing", None)
    assert "corner error; measurement error" in e["source_status"]
    e = trace(res, "rx-latch-regen-up-wcs")
    assert (e["coverage"], e["value"]) == ("missing", None)
    assert "measurement not_reached" in e["source_status"]


def test_r3_reports_the_worst_latch_collector_voltage():
    res = build_with()
    tid = "rx-r3-latch-qs1-vc-bcs"
    e = trace(res, tid)
    assert (e["source"], e["corner"]) == ("rx-latch-0f02c15", "hbt_bcs/1.320V/125C")
    assert (e["metric"], e["value"]) == ("latch_xl_qs1_vc_max = 1.31369 V", 1.31369)
    assert (e["row"], e["coverage"]) == ("R3", "partial")
    assert e["source_status"] == ("report pass_partial (27/27 corners); corner pass; measurement pass; "
                                  "limit max 1.32 V; margin 0.00631 V")
    summary = next(line for line in gm.render(res).splitlines() if line.startswith("| R3 |"))
    assert "| partial |" in summary and f", {tid}, " in summary and "(failed, 1.31369 V)" not in summary


def test_a_declared_limit_and_margin_are_reported_in_the_trace_unit():
    res = build_with()
    assert trace(res, "tx-r3-vc-pre-main-ffe1-wcs")["source_status"].endswith(
        "limit max 1.32 V; margin 0.00872 V")
    assert trace(res, "rx-latch-regen-up-typ")["source_status"].endswith(
        "limit max 100 ps; margin 67.1607 ps")
    assert trace(res, "rx-lvl-tck-cd608e7")["source_status"].endswith(
        "limit max 100 ps; margin -58.417 ps")


def test_removing_an_expected_report_reports_it_missing():
    res = build_with(lambda root: (root / PAD_AC).unlink())
    assert res["problems"] == [
        f"missing: trace rx-r9-zdiff-5g-typ ({PAD_AC} is not in the checkout)",
        f"missing: trace rx-r9-zdiff-0p1g-typ ({PAD_AC} is not in the checkout)"]
    assert trace(res, "rx-r9-zdiff-5g-typ")["input"] == "missing"
    assert trace(res, "tx-r4-steady-ffe0-typ")["input"] == "ok"


def test_substituted_bytes_are_incompatible_even_with_the_same_corners_and_measurements():
    def swap(root):
        shutil.copy(root / FFE1_TYP, root / FFE0_TYP)
    res = build_with(swap)
    assert problem_traces(res) == ON_FFE0_TYP
    assert all(p.startswith("incompatible: trace ") and f"({FFE0_TYP} hashes to " in p
               and p.endswith(FFE0_TYP_PIN + ")") for p in res["problems"])


def test_a_substituted_report_without_the_declared_corner_is_incompatible():
    res = build_with(lambda root: substitute(root, FFE0_TYP, FFE0_WCS, "tx-sizing-ee22e3c-ffe0-typ"))
    assert problem_traces(res) == ON_FFE0_TYP
    assert all(f"corner typ/1.200V/27C is not in {FFE0_TYP}" in p for p in res["problems"])


def test_a_substituted_report_without_the_declared_measurement_is_incompatible():
    res = build_with(lambda root: substitute(root, TX_LVL, MUX, "tx-lvl-5214c04"))
    assert res["problems"] == [
        f"incompatible: trace tx-lvl-tpd-5214c04 (measurement tpd_lh_s at tt_typ/1.200V/27C "
        f"is not in {TX_LVL})"]


def test_a_file_that_is_not_a_corner_report_is_incompatible():
    def clobber(root):
        (root / PAD_AC).write_text("{}\n", encoding="utf-8")
        digest = hashlib.sha256(b"{}\n").hexdigest()
        edit(lambda dec: source(dec, "rx-padac-0f02c15").__setitem__("sha256", digest))(root)
    res = build_with(clobber)
    assert len(res["problems"]) == 2
    assert all("is not a klt sim corner report" in p for p in res["problems"])


def test_mixed_lane_rates_are_rejected_as_a_comparable_group():
    expect_exit(edit(lambda dec: source(dec, "tx-sizing-ee22e3c-ffe0-wcs").__setitem__(
        "lane_rate", "5 Gb/s")),
        "incomparable group tx-r4-steady", "lane_rate values ['10 Gb/s', '5 Gb/s']")


def test_mixed_terminations_are_rejected_as_a_comparable_group():
    expect_exit(edit(lambda dec: source(dec, "tx-sizing-ee22e3c-ffe0-wcs").__setitem__(
        "termination", "50 Ω single-ended")),
        "incomparable group tx-r4-steady", "termination values")


def test_an_unknown_lane_rate_is_not_comparable_with_a_known_one():
    expect_exit(edit(lambda dec: source(dec, "tx-sizing-ee22e3c-ffe0-wcs").__setitem__(
        "lane_rate", "unknown")),
        "incomparable group tx-r4-steady", "lane_rate values ['10 Gb/s', 'unknown']")


def test_an_ac_probe_cannot_declare_a_lane_rate():
    expect_exit(edit(lambda dec: source(dec, "rx-padac-0f02c15").__setitem__("lane_rate", "5 Gb/s")),
                "source rx-padac-0f02c15: an AC probe (sim/rx/pad_ac.request.json) does not "
                "establish a lane rate", "'unknown', not '5 Gb/s'")


def test_a_dc_analysis_has_no_lane_rate():
    expect_exit(edit(lambda dec: source(dec, "rx-ctleop-0f02c15").__setitem__("lane_rate", "unknown")),
                "source rx-ctleop-0f02c15: a DC analysis (sim/rx/ctle_op.request.json) has no "
                "lane rate", "'n/a', not 'unknown'")


def test_lane_rate_check_requires_a_readable_request_with_a_supported_analysis():
    request = "sim/rx/pad_ac.request.json"
    for payload in (None, "{", "{}", '{"analysis":{"kind":"other"}}'):
        def change(root):
            path = root / request
            if payload is None:
                path.unlink()
            else:
                path.write_text(payload, encoding="utf-8")
        expect_exit(change, "source rx-padac-0f02c15", request)


def test_lane_rate_check_requires_a_repo_netlist():
    def change(root):
        path = root / PAD_AC
        report = json.loads(path.read_bytes())
        report["netlist"]["scope"] = "external"
        path.write_text(json.dumps(report), encoding="utf-8")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        edit(lambda dec: source(dec, "rx-padac-0f02c15").__setitem__("sha256", digest))(root)
    expect_exit(change, "source rx-padac-0f02c15", "netlist")


def test_a_valued_trace_cannot_be_classed_missing():
    expect_exit(edit(lambda dec: trace_dec(dec, "tx-r7-rise-ffe0-typ").__setitem__("coverage", "missing")),
                "trace tx-r7-rise-ffe0-typ: records a value at typ/1.200V/27C, "
                "so its coverage must not be 'missing'")


def test_an_unknown_row_gate_or_ungrouped_trace_is_rejected():
    expect_exit(edit(lambda dec: trace_dec(dec, "tx-r7-rise-ffe0-typ").__setitem__("row", "R99")),
                "trace tx-r7-rise-ffe0-typ: row R99 is not in spec/target-spec.md")
    expect_exit(edit(lambda dec: trace_dec(dec, "tx-lvl-tpd-5214c04").__setitem__("gate", "G9")),
                "trace tx-lvl-tpd-5214c04: gate G9 is not in spec/validation-plan.md")
    expect_exit(edit(lambda dec: next(g for g in dec["groups"] if g["id"] == "tx-r7-rise").__setitem__(
        "traces", ["tx-r16-idd-ffe0-typ"])),
        "trace tx-r7-rise-ffe0-typ: in no comparable group")


def test_every_proposed_row_and_gate_is_listed_and_an_untraced_one_is_missing():
    res = build_with()
    assert list(res["rows"]) == [f"R{i}" for i in range(1, 23)]
    assert list(res["gates"]) == [f"G{i}" for i in range(1, 8)]
    assert [(r, c) for r, c in res["row_coverage"].items() if c != "missing"] == [
        ("R3", "partial"), ("R4", "failed"), ("R7", "partial"), ("R9", "partial"),
        ("R10", "partial"), ("R16", "partial"), ("R18", "partial"), ("R19", "partial")]
    assert [(g, c) for g, c in res["gate_coverage"].items() if c != "missing"] == [
        ("G2", "partial"), ("G4", "partial"), ("G5", "partial")]


def test_only_comparable_traces_get_a_result_range():
    text = gm.render(build_with())
    assert "| 194.138 to 402.155 mVppd |" in text
    assert "| 94.2001 to 99.973 Ω |" in text
    assert ("(`tx-mux-edge`) | tx-mux-rise-ss-wcs | 10 Gb/s | n/a (predriver input and 20 fF) "
            "| none recorded |") in text


def test_a_group_with_a_missing_input_keeps_its_declared_conditions():
    text = gm.render(build_with(lambda root: (root / PAD_AC).unlink()))
    assert ("| RX R9 differential impedance magnitude at 0.1 and 5 GHz (`rx-r9-zdiff`) "
            "| rx-r9-zdiff-5g-typ, rx-r9-zdiff-0p1g-typ | unknown "
            "| 100 Ω differential (2 x 50 Ω ideal to vcm) "
            "| not comparable: an input is missing or incompatible |") in text


def test_a_group_whose_members_use_different_units_has_no_result_range():
    res = build_with(edit(lambda dec: trace_dec(dec, "tx-r4-steady-ffe0-wcs").__setitem__("unit", "V")))
    row = next(line for line in gm.render(res).splitlines()
               if line.startswith("| TX R4 settled-preamble swing"))
    assert row.endswith("| 10 Gb/s | 100 Ω differential | none recorded |")


def test_row_thresholds_and_pad_target_miss_are_visible():
    res = build_with()
    text = gm.render(res)
    legend = {line.split("|")[1].strip(): line for line in text.splitlines() if line.startswith("| `")}
    assert "meets the proposed fallback but misses the target" in legend["`partial`"]
    assert "falls outside" in legend["`failed`"] and "fallback" in legend["`failed`"]
    assert "limit for the simulated device" in legend["`failed`"]
    assert "| 500 mVppd | 300 mVppd | failed |" in text
    assert "| ≤ 100 fF | ≤ 150 fF | partial |" in text
    pad = trace(res, "tx-r18-padcap-typ")
    assert (pad["result"], pad["coverage"], pad["gate"]) == ("122.509 fF", "partial", "G5")
    assert all(s in pad["why"] for s in ("122.509 fF", "100 fF target", "150 fF fallback", "DR-012"))


def test_missing_input_trace_renders_with_the_result_table_columns():
    text = gm.render(build_with(lambda root: (root / PAD_AC).unlink()))
    header = next(line for line in text.splitlines() if line.startswith("| Trace |"))
    row = next(line for line in text.splitlines() if line.startswith("| rx-r9-zdiff-5g-typ |"))
    assert len(row.split("|")) == len(header.split("|"))
    assert f"| **missing** | {PAD_AC} is not in the checkout | {PAD_AC} |" in row


def test_main_refuses_to_rewrite_the_table_on_a_bad_input():
    committed = (REPO / gm.OUT).read_text(encoding="utf-8")
    for change in (lambda root: (root / PAD_AC).unlink(),
                   lambda root: shutil.copy(root / FFE1_TYP, root / FFE0_TYP)):
        assert run_with(change, []) == (1, committed)
        assert run_with(change, ["--check"]) == (1, committed)
    assert run_with(lambda root: None, []) == (0, committed)
    assert run_with(lambda root: None, ["--check"]) == (0, committed)
    assert run_with(lambda root: (root / gm.OUT).write_text("stale\n", encoding="utf-8"),
                    ["--check"]) == (1, "stale\n")


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
