"""Integration tests for the serialized analog interconnect (no rule deck)."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import klayout.db as kdb
from gen_analog_top import (
    M4,
    M5,
    REPO,
    SG13G2_METALS,
    SG13G2_VIAS,
    SUPPLY_X,
    TOP,
    channel_tracks,
    generate,
    partition_spec,
    pin_labels,
    verify,
)


class RoutedTopTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.out = Path(directory.name)
        cls.good = cls.out / f"{TOP}.gds"
        cls.sources = generate(cls.out)["sources"]

    def layout(self):
        ly = kdb.Layout()
        ly.read(str(self.good))
        return ly

    def save(self, ly, name):
        path = self.out / f"{name}.gds"
        ly.write(str(path))
        return path

    def test_only_assembly_ports_name_nets_in_flat_lvs(self):
        ly = self.layout()
        terminals = [
            (cell.name, shape.text.string)
            for cell in ly.each_cell()
            for layer, _ in SG13G2_METALS
            for shape in cell.shapes(ly.layer(layer, 25)).each()
            if shape.is_text()
        ]
        ports = {
            port if port in SUPPLY_X else f"{side}_{port}"
            for side in ("tx", "rx")
            for port in partition_spec(side)[0]
        }
        self.assertCountEqual(terminals, [(TOP, port) for port in ports])

    def test_leaf_pin_names_and_positions_survive_assembly(self):
        ly = self.layout()
        for source in self.sources:
            leaf_stream = kdb.Layout()
            leaf_stream.read(str(REPO / source["stream"]))
            for name in source["top_cells"]:
                with self.subTest(cell=name):
                    self.assertEqual(
                        pin_labels(ly, ly.cell(name)),
                        pin_labels(leaf_stream, leaf_stream.cell(name)),
                    )

    def test_hierarchy_and_all_nets(self):
        counts = verify(self.good)
        expected = {"tx_top": (9, 34, 20), "rx_top": (11, 35, 19)}
        for name, (instances, nets, ports) in expected.items():
            with self.subTest(name=name):
                self.assertEqual(counts[name]["instances"], instances)
                self.assertEqual(counts[name]["nets"], nets)
                self.assertEqual(counts[name]["components"], nets)
                self.assertEqual(counts[name]["port_count"], ports)
        self.assertEqual(counts[TOP]["components"], 37)
        self.assertEqual(
            set(counts["tx_top"]["core_to_pad_nets"]), {"vdd", "vss", "cp", "cn"}
        )
        self.assertEqual(
            set(counts["rx_top"]["core_to_pad_nets"]),
            {"vdd", "vss", "vcm", "inp", "inn"},
        )

    def test_missing_rx_seam_track_is_an_open(self):
        ly = self.layout()
        metal = ly.layer(*SG13G2_METALS[M5])
        y = channel_tracks(partition_spec("rx")[2])["inp"]
        (track,) = [
            s
            for s in ly.cell("rx_top").shapes(metal).each()
            if s.bbox().center().y == y
        ]
        track.delete()
        with self.assertRaisesRegex(
            AssertionError, r"rx_top: .*inp: .*2 metal components"
        ):
            verify(self.save(ly, "open-rx-seam"))

    def test_tx_seam_bridge_is_a_short(self):
        ly = self.layout()
        metal = ly.layer(*SG13G2_METALS[M5])
        shapes = ly.cell("tx_top").shapes(metal)
        tracks = channel_tracks(partition_spec("tx")[2])
        yp, yn = tracks["cp"], tracks["cn"]
        boxes = {s.bbox().center().y: s.bbox() for s in shapes.each()}
        x = max(boxes[yp].left, boxes[yn].left) + 500
        self.assertLess(x, min(boxes[yp].right, boxes[yn].right))
        shapes.insert(kdb.Box(x - 100, min(yp, yn), x + 100, max(yp, yn)))
        with self.assertRaisesRegex(AssertionError, r"tx_top: .*cn is shorted to cp"):
            verify(self.save(ly, "short-tx-seam"))

    def test_missing_top_via_opens_shared_supply(self):
        ly = self.layout()
        vias = ly.top_cell().shapes(ly.layer(*SG13G2_VIAS[M4]))
        next(s for s in vias.each() if s.bbox().center().x == SUPPLY_X["vdd"]).delete()
        with self.assertRaisesRegex(
            AssertionError, rf"{TOP}: .*vdd: .*2 metal components"
        ):
            verify(self.save(ly, "open-shared-supply"))


if __name__ == "__main__":
    unittest.main()
