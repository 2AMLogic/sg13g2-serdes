"""Check the TX seam resistor cards and their translation to layout geometry."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_pad_cells as pads
from layout_common import call_nodes


class PadEsdResistors(unittest.TestCase):
    def test_pad_cards_from_both_schematics(self):
        def seam_cards(filename):
            path = Path(pads.REPO) / "design/tx/netlists" / filename
            cards = [call_nodes(t) for t in pads.netlist_devices(path, "pad_esd") if t[0] in ("XRs0", "XRs1")]
            self.assertCountEqual([card["name"] for card in cards], ["XRs0", "XRs1"])
            return {card["name"]: card for card in cards}

        self.assertEqual(seam_cards("pad_esd.spice"), seam_cards("tx_top.spice"))

    def test_each_leg_uses_its_named_card_dimensions(self):
        devs = [
            line.split()
            for line in (
                "XRs1 cn padn vss rsil w=1800n l=40u m=1 b=0",
                "XRs0 cp padp vss rsil w=7u l=4.571u m=1 b=0",
            )
        ]
        self.assertCountEqual(
            pads.pad_esd_resistors(devs),
            [
                ("p", "cp", "padp", {"num": 1, "dummy": 0, "width_um": 7.0, "length_um": 4.571}),
                ("n", "cn", "padn", {"num": 1, "dummy": 0, "width_um": 1.8, "length_um": 40.0}),
            ],
        )

    def test_seam_rejects_length_over_single_stripe_limit(self):
        cards = (
            "XRs0 cp padp vss rsil w=8u l=4.571u m=1 b=0",
            "XRs1 cn padn vss rsil w=8u l=41u m=1 b=0",
        )
        devs = [line.split() for line in cards]
        with self.assertRaisesRegex(ValueError, r"XRs1.*l=41u.*40 µm"):
            list(pads.pad_esd_resistors(devs))

    def test_unsupported_card_fails(self):
        good = "XRs0 cp padp vss rsil w=8u l=4.571u m=1 b=0"
        other = "XRs1 cn padn vss rsil w=8u l=4.571u m=1 b=0"
        for before, after in (("rsil", "rppd"), ("b=0", "b=1"), ("m=1", "m=2"), ("cp padp", "padp cp")):
            with self.subTest(change=after), self.assertRaisesRegex(ValueError, "XRs0"):
                devs = [good.replace(before, after).split(), other.split()]
                list(pads.pad_esd_resistors(devs))


if __name__ == "__main__":
    unittest.main()
