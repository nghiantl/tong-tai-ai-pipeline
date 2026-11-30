import importlib.util
import unittest
from pathlib import Path
P=Path(__file__).resolve().parents[1]/"production/Phase-3.E/build-prompt-packs.py"
spec=importlib.util.spec_from_file_location("prompt_builder",P)
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
class PromptRegistryTests(unittest.TestCase):
    def setUp(self):self.rows=b.registry()
    def test_master_coverage(self):
        for owner in list(b.NAMES)+[f"LOC-{i:02d}" for i in range(1,13)]:
            self.assertEqual(b.pick(self.rows,owner,"MASTER")["owner"],owner)
    def test_missing_reference_rejected(self):
        with self.assertRaises(ValueError):b.pick(self.rows,"CHAR-99","MASTER")
    def test_duplicate_reference_rejected(self):
        row=next(r for r in self.rows if r["owner"]=="CHAR-01" and r["role"]=="MASTER")
        with self.assertRaises(ValueError):b.pick(self.rows+[row],"CHAR-01","MASTER")
    def test_expression_fallback(self):
        self.assertIsNone(b.emotion_ref(self.rows,"CHAR-01","unknown"))
        self.assertIsNone(b.emotion_ref(self.rows,"CHAR-01","dịu dàng"))
    def test_wardrobe(self):
        self.assertTrue(b.pick(self.rows,"CHAR-06","wardrobe","HT-04")["path"].endswith("HT-04-Ao-dai-tim.png"))
    def test_angles(self):
        for owner in b.NAMES:
            for needle in ("45","full-body"):self.assertEqual(b.pick(self.rows,owner,"angles",needle)["owner"],owner)
