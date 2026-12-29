#!/usr/bin/env python3
"""Tests for sim/bench/extract_ctle.py (issue #484).

    python3 -I sim/bench/test_extract_ctle.py

The foundry runner itself needs the pinned PDK (source scripts/env.sh); everything else runs on
the committed schematic and on a raw extraction synthesized from it, so the binding rules are
exercised without klayout.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import extract_ctle as xc  # noqa: E402
import gen_f4  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
RECORD = REPO / "sim/rx/records/20261227-080947-9cc6ccd-ctle-extracted"


def raw_from_schematic(sch):
    """A foundry-shaped extraction of the schematic: one unit card per HBT finger, three-terminal
    resistors (rppd from 200 ohm up, rsil below), two-terminal MIMs, port-less .SUBCKT."""
    lines, n = [".SUBCKT ctle"], 0
    for d in sch["hbts"]:
        for _ in range(d["nx"]):
            n += 1
            lines.append(f"Q${n} {d['c']} {d['b']} {d['e']} {d['sub']} npn13G2 we=70n le=900n Nx=1 m=1")
    for d in sch["resistors"]:
        n += 1
        model = "rppd" if d["ohm"] >= 200 else "rsil"
        lines.append(f"R${n} {d['b']} {d['a']} vss {model} w=1u l=1u ps=0u b=0 m=1")
    for d in sch["mims"]:
        n += 1
        lines.append(f"C${n} {d['a']} {d['b']} cap_cmim w=8u l=8u A=64p P=32u m=1")
    return "\n".join(lines + [".ENDS ctle", ""])


class SchematicTest(unittest.TestCase):
    def test_schematic_census(self):
        sch = xc.schematic(xc.SCHEMATIC.read_text())
        self.assertEqual(len(sch["ports"]), 13)
        self.assertEqual(sch["ports"][:5], ["inp", "inn", "vcm", "vdd", "vss"])
        self.assertEqual(len(sch["hbts"]), 22)
        self.assertEqual(sum(d["nx"] for d in sch["hbts"]), 60)
        self.assertEqual(len(sch["resistors"]), 14)
        self.assertEqual(len(sch["mims"]), 2)

    def test_schematic_refuses_other_content(self):
        with self.assertRaisesRegex(ValueError, "unsupported card"):
            xc.schematic(".subckt ctle a b\nC1 a b 1p\n.ends ctle")
        with self.assertRaisesRegex(ValueError, "no .subckt"):
            xc.schematic("* nothing here\n")


class BindTest(unittest.TestCase):
    def setUp(self):
        self.sch = xc.schematic(xc.SCHEMATIC.read_text())
        self.raw = raw_from_schematic(self.sch)

    def bind(self, raw):
        return xc.bind(*xc.parse_raw(raw), self.sch)

    def test_every_card_accounted_for(self):
        text, census = self.bind(self.raw)
        self.assertEqual(len(census["ports"]), 13)
        self.assertEqual((census["hbts"]["groups"], census["hbts"]["fingers"]), (22, 60))
        self.assertEqual((census["resistors"]["count"], census["mims"]["count"]), (14, 2))
        self.assertEqual(census["nets"], dict(extracted=31, ports=13, internal=18))
        lines = text.splitlines()
        self.assertEqual(lines[0], ".subckt ctle " + " ".join(self.sch["ports"]))
        self.assertEqual(lines[-1], ".ends ctle")
        self.assertEqual(len(lines), 2 + 76)
        self.assertTrue(all(line.startswith("X") and "$" not in line for line in lines[1:-1]))

    def test_hbt_fingers_follow_their_terminals_not_card_order(self):
        _, census = self.bind(self.raw)
        qfa = next(r for r in census["hbts"]["instances"] if r["schematic"] == "XQfa")
        self.assertEqual((qfa["nx"], qfa["fingers"]), (7, 7))
        self.assertEqual(qfa["cards"], [f"XQ{n}" for n in range(5, 12)])

    def test_resistor_ends_may_be_swapped_and_are_paired_by_nets(self):
        _, census = self.bind(self.raw)
        rt1a = next(r for r in census["resistors"]["instances"] if r["schematic"] == "Rt1a")
        self.assertEqual(rt1a["nets"], ["e1", "vss"])
        self.assertEqual(rt1a["model"], "rppd")
        rla = next(r for r in census["resistors"]["instances"] if r["schematic"] == "RLa")
        self.assertEqual(rla["model"], "rsil")

    def test_missing_finger_is_refused(self):
        lines = self.raw.splitlines()
        victim = next(l for l in lines if l.startswith("Q$5 "))
        lines.remove(victim)
        with self.assertRaisesRegex(ValueError, r"XQfa: 6 extracted fingers .* Nx=7"):
            self.bind("\n".join(lines))

    def test_extra_card_is_refused(self):
        with self.assertRaisesRegex(ValueError, "match no schematic instance"):
            self.bind(self.raw.replace(".ENDS ctle", "Q$999 vdd vdd vss vss npn13G2 we=70n le=900n Nx=1 m=1\n.ENDS ctle"))
        with self.assertRaisesRegex(ValueError, "R cards .* match no schematic device"):
            self.bind(self.raw.replace(".ENDS ctle", "R$998 vdd vcm vss rsil w=1u l=1u ps=0u b=0 m=1\n.ENDS ctle"))

    def test_missing_resistor_and_short_are_refused(self):
        lines = self.raw.splitlines()
        lines.remove(next(l for l in lines if l.startswith("R$") and " efa vss " in l))
        with self.assertRaisesRegex(ValueError, "Rfa: no extracted device between efa and vss"):
            self.bind("\n".join(lines))
        with self.assertRaisesRegex(ValueError, "shorted or duplicated"):
            self.bind(self.raw.replace(" vss efa vss ", " efa efa vss "))

    def test_unknown_nets_and_cards_are_refused(self):
        with self.assertRaisesRegex(ValueError, r"extracted nets \['gnd'\] are not schematic nets"):
            self.bind(self.raw.replace(" e1 vss npn13G2", " gnd vss npn13G2"))
        with self.assertRaisesRegex(ValueError, "ports .* are not extracted nets"):
            self.bind(self.raw.replace("c0b", "c0x"))
        with self.assertRaisesRegex(ValueError, "unexpected extracted card"):
            self.bind(self.raw.replace("Q$1 ", "D$1 "))
        with self.assertRaisesRegex(ValueError, "unexpected R card"):
            self.bind(self.raw.replace(" e1 vss rppd ", " e1 vdd rppd "))
        with self.assertRaisesRegex(ValueError, "expected a four-terminal"):
            self.bind(self.raw.replace("Q$1 outn inp e1 vss ", "Q$1 outn inp e1 "))

    def test_port_list_in_raw_extraction_is_refused(self):
        with self.assertRaisesRegex(ValueError, "expected a port-less ctle"):
            self.bind(self.raw.replace(".SUBCKT ctle", ".SUBCKT ctle inp"))


class FixtureTest(unittest.TestCase):
    @unittest.skipUnless((REPO / ".git").exists(), "Git ignore rules require a checkout")
    def test_record_logs_are_visible_to_git(self):
        # Check the ignore rules even for files already tracked in the index.
        for path, ignored in ((RECORD / xc.LOG, False),
                              ("sim/bench/records/new/runner/output.log", False),
                              ("sim/rx/run_lvs.log", True)):
            with self.subTest(path=path):
                result = subprocess.run(["git", "check-ignore", "--no-index", "--quiet", path], cwd=REPO)
                self.assertEqual(result.returncode, 0 if ignored else 1)

    def test_deck_is_the_dense_bench_with_one_line_changed(self):
        dense, deck = xc.DENSE_DECK.read_text(), xc.extract_deck()
        self.assertEqual(deck.replace(f".include {xc.SUBCKT}", xc.SCHEMATIC_INCLUDE), dense)
        self.assertEqual(sum(a != b for a, b in zip(dense.splitlines(), deck.splitlines())), 1)

    def test_request_is_the_dense_request_plus_the_resistor_sections(self):
        dense = json.loads(json.dumps(gen_f4.ctle_request()))
        request = xc.extract_request()
        self.assertEqual(request["netlist"], xc.DECK)
        for process, base in zip(request["corners"]["process"], dense["corners"]["process"]):
            self.assertEqual(process["sections"][:-1], base["sections"])
            self.assertEqual(process["sections"][-1], dict(lib=xc.RES_LIB, section="res_" + process["name"][4:]))
        self.assertEqual(request["options"].pop("osdi_preload"), [f"$PDK_ROOT/{xc.pdk_variant()}/libs.tech/{xc.OSDI}"])
        request["netlist"], request["corners"] = dense["netlist"], dense["corners"]
        self.assertEqual(request, dense)

    def test_card_names(self):
        self.assertEqual(xc.call(dict(kind="Q", num=7)), "XQ7")
        self.assertEqual(xc.call(dict(kind="R", num=61)), "XR61")
        self.assertEqual(xc.call(dict(kind="C", num=75)), "XC75")

    def test_committed_record_binds(self):
        info = json.loads((RECORD / xc.INFO).read_text())
        text, census = xc.bind(*xc.parse_raw((RECORD / xc.RAW).read_text()), xc.schematic(xc.SCHEMATIC.read_text()))
        self.assertEqual(text, (RECORD / xc.SUBCKT).read_text())
        self.assertEqual(census, info["census"])


@unittest.skipUnless(os.environ.get("PDK_ROOT"), "source scripts/env.sh for the foundry extractor")
class FoundryRunnerTest(unittest.TestCase):
    def test_committed_raw_extraction_replays(self):
        """The runner stamps its header with the time, so compare the parsed cards, not the bytes."""
        info = json.loads((RECORD / xc.INFO).read_text())
        tech = pathlib.Path(os.environ["PDK_ROOT"]).resolve() / xc.pdk_variant() / "libs.tech"
        with tempfile.TemporaryDirectory() as tmp:
            raw, log = xc.foundry_extract(REPO / info["source_gds"]["path"], pathlib.Path(tmp) / xc.CELL, tech)
            self.assertEqual(xc.parse_raw(raw.read_text()), xc.parse_raw((RECORD / xc.RAW).read_text()))
        self.assertEqual(xc.sha(REPO / info["source_gds"]["path"]), info["source_gds"]["sha256"])
        self.assertIn("Your Klayout version is: " + info["extractor"]["klayout_version"], log)


if __name__ == "__main__":
    unittest.main()
