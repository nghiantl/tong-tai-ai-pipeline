"""Offline regression checks for the Google Flow pilot plan."""
import copy
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("prepare_pilot", ROOT / "production/Google-Flow/prepare_pilot.py")
flow = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(flow)
REFS = Path(os.environ["FLOW_REFERENCE_DIR"]) if "FLOW_REFERENCE_DIR" in os.environ else None

class GoogleFlowPilotTest(unittest.TestCase):
    def setUp(self):
        self.plan = flow.read_json(flow.HERE / "pilot-v2.json")

    def test_locked_sources_and_pack(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = flow.build(self.plan, ROOT, Path(tmp) / "pilot.zip", REFS)
            with ZipFile(output) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(len(z.namelist()), 14)
                for shot in self.plan["shots"]:
                    p = z.read(f"prompts/{shot['id']}.txt").decode()
                    self.assertIn(shot["dialogue"], p)
                    self.assertIn("Do not make a slideshow", p)
                    self.assertIn("no other voices", p)
                self.assertIn("mouth stays closed", z.read("prompts/P02-S04.txt").decode())

    def test_changed_dialogue_rejected(self):
        altered = copy.deepcopy(self.plan)
        altered["shots"][0]["dialogue"] = "Changed"
        with self.assertRaisesRegex(ValueError, "Locked dialogue drift"):
            flow.validate(altered, ROOT, REFS)

    def test_changed_asset_rejected(self):
        altered = copy.deepcopy(self.plan)
        altered["reference_assets"][0]["sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "Reference metadata drift"):
            flow.validate(altered, ROOT, REFS)

    def test_changed_duration_rejected(self):
        altered = copy.deepcopy(self.plan)
        altered["shots"][0]["target_edit_seconds"] = 2
        with self.assertRaisesRegex(ValueError, "Pilot duration"):
            flow.validate(altered, ROOT, REFS)

    def test_budget(self):
        self.assertTrue(flow.budget_ok(94, 400, 600, 24))
        self.assertTrue(flow.budget_ok(110, 110, 890, 10))
        self.assertFalse(flow.budget_ok(118, 118, 882, 10))
        self.assertFalse(flow.budget_ok(40, 995, 40, 10))
        self.assertFalse(flow.budget_ok(40, 40, 3, 10))
        with self.assertRaises(ValueError):
            flow.budget_ok(40, 40, 960, -1)

if __name__ == "__main__":
    unittest.main()
