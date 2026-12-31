"""Regression test for repeated TX generation. Run with python3 -I."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

TX = Path(__file__).resolve().parent
sys.path.insert(0, str(TX))
import gen_schematics as gen


class TxGenerationTest(unittest.TestCase):
    def test_each_call_writes_each_sheet_and_symbol_once(self):
        sources = [*TX.glob("*.sch"), *TX.glob("*.sym")]
        leaves = {path.stem for path in sources} - {"tx_top"}
        with tempfile.TemporaryDirectory() as tmp, patch.object(gen, "HERE", tmp):
            for run in (1, 2):
                with patch.object(gen, "open", wraps=open, create=True) as outputs:
                    gen.main()
                with self.subTest(run=run):
                    self.assertCountEqual([Path(call.args[0]) for call in outputs.call_args_list],
                                          [Path(tmp) / path.name for path in sources])
                    self.assertEqual(set(gen.CELLS), leaves)
                    for path in sources:
                        self.assertEqual((Path(tmp) / path.name).read_bytes(), path.read_bytes(),
                                         path.name)


if __name__ == "__main__":
    unittest.main()
