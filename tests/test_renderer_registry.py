import importlib.util,json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"production/Phase-4.B"
s=importlib.util.spec_from_file_location("renderer_registry",ROOT/"validate-registry.py")
v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
class RendererRegistryTests(unittest.TestCase):
    def setUp(self):self.d=json.loads((ROOT/"renderer-registry.json").read_text(encoding="utf-8"))
    def row(self,id):return next(r for r in self.d["candidates"] if r["id"]==id)
    def invalid(self):
        with self.assertRaises(ValueError):v.validate(self.d)
    def test_registry(self):self.assertEqual(v.validate(self.d)["blocked"],460)
    def test_qa(self):v.validate_qa(json.loads((ROOT/"qa-checklist.json").read_text(encoding="utf-8")))
    def test_duplicate(self):self.d["candidates"][0]["id"]=self.d["candidates"][1]["id"];self.invalid()
    def test_authorize(self):self.row("ffmpeg-motion")["render_authorized"]=True;self.invalid()
    def test_policy(self):self.d["policy"]["system_min_gib"]=0;self.invalid()
    def test_noncommercial(self):self.row("wav2lip")["commercial_status"]="conditional";self.invalid()
    def test_unresolved(self):self.row("musetalk")["commercial_status"]="conditional";self.invalid()
    def test_hardware(self):self.row("wan-i2v")["decision"]="candidate_primary";self.invalid()
    def test_downgrade(self):self.d["routes"][2]["fallback"]="ffmpeg-motion";self.invalid()
    def test_missing_evidence(self):self.row("ffmpeg-motion")["sources"]=[];self.invalid()
    def test_bad_count(self):self.d["routes"][0]["shots"]=296;self.invalid()
    def test_paid(self):self.d["policy"]["paid_services_authorized"]=True;self.invalid()
