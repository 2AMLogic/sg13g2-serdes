"""Check the design-side translation independently of extracted layout."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_rx_cells import CELLS, NETLIST, device, parse_subckts, physical_resistor, plan_spec
from layout_common import gen_params


class RxResistorSizing(unittest.TestCase):
    def test_netlist(self):
        netlist = parse_subckts(NETLIST)
        seen = set()
        for cell in CELLS:
            for tokens in netlist[cell]["devs"]:
                if not tokens[0].startswith("R"):
                    continue
                with self.subTest(cell=cell, resistor=tokens[0]):
                    target = float(tokens[3])
                    (d,) = plan_spec({"ports": [], "devs": [tokens]})["devs"]
                    self.assertEqual(d["nodes"], [*tokens[1:3], "vss"])
                    gen, params = gen_params(d)
                    self.assertEqual(device(tokens)[1:3], (gen, params))
                    self.assertEqual((gen, params["num"]), ("res_array", 1))
                    length, width = params["length_um"], params["width_um"]
                    self.assertAlmostEqual(200 * length, round(200 * length))
                    self.assertGreaterEqual(min(length, width), 0.5)
                    sheet, dw, ends = {"rsil": (7, 0.02, 9), "rppd": (260, 0.012, 70)}[d["model"]]
                    self.assertAlmostEqual(
                        sheet * length / (width + dw) + ends / width, target, delta=target * 0.0025
                    )
                    seen.add((cell, tokens[0]))
        self.assertTrue(
            {("clk_buf_quad", "Rti1"), ("clk_buf_quad", "RLi1a"), ("clk_buf_quad", "RLi2a"), ("ctle", "Rfa")}
            <= seen
        )

    def test_pad_cards_from_both_schematics(self):
        expected = {
            "Rtp": ("padp", "vcm", 5.975, 1.0), "Rtn": ("padn", "vcm", 5.975, 1.0),
            "Rsp": ("padp", "inp", 3.295, 8.0), "Rsn": ("padn", "inn", 3.295, 8.0),
        }
        for path in (Path(NETLIST), Path(NETLIST).with_name("rx_term_pad.spice")):
            with self.subTest(netlist=path):
                cards = {}
                for t in parse_subckts(path)["rx_term_pad"]["devs"]:
                    if t[0].startswith("R"):
                        ref = physical_resistor(t, pad=True)
                        self.assertEqual((ref["model"], ref["nodes"][2]), ("rsil", "vss"))
                        _, params = gen_params(ref)
                        cards[t[0]] = (*ref["nodes"][:2], params["length_um"], params["width_um"])
                self.assertEqual(cards, expected)

    def test_pad_size_follows_value(self):
        ref = physical_resistor("Rsp padp inp 5 m=1".split(), pad=True)
        self.assertEqual(gen_params(ref)[1]["length_um"], 4.44)
        with self.assertRaisesRegex(ValueError, "Rsp"):
            physical_resistor("Rsp padp inp 1 m=1".split(), pad=True)

    def test_bridged_rx_inputs_are_rejected(self):
        from check_resistors import pad_net, require_distinct_core_nets

        def ends(rsp_core, rsn_core):
            return [(rsp_core, pad_net(rsp_core, "rx_padp")), (rsn_core, pad_net(rsn_core, "rx_padn"))]

        require_distinct_core_nets(ends("\\$600", "\\$595"))  # committed assembly
        with self.assertRaisesRegex(ValueError, "shorted"):
            require_distinct_core_nets(ends("\\$595", "\\$595"))  # RX bridge

    def test_unsupported(self):
        with self.assertRaisesRegex(ValueError, "Rbad"):
            physical_resistor("Rbad padp inp 4 m=1".split(), pad=True)
        for rest in ("1", "0", "-50", "nan", "1e9", "200.4", "85 m=2"):
            with self.subTest(rest=rest), self.assertRaisesRegex(ValueError, "Rbad"):
                device(f"Rbad a b {rest}".split())


if __name__ == "__main__":
    unittest.main()
