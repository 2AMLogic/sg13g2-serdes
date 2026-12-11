"""Check the design-side translation independently of extracted layout."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_rx_cells import CELLS, NETLIST, device, parse_subckts, plan_spec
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

    def test_unsupported(self):
        for rest in ("1", "0", "-50", "nan", "1e9", "200.4", "85 m=2"):
            with self.subTest(rest=rest), self.assertRaisesRegex(ValueError, "Rbad"):
                device(f"Rbad a b {rest}".split())


if __name__ == "__main__":
    unittest.main()
