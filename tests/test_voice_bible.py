import importlib.util
import unittest
from pathlib import Path
P=Path(__file__).resolve().parents[1]/"production/Phase-3.F/build-dialogue-registry.py"
spec=importlib.util.spec_from_file_location("voice_builder",P)
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
class VoiceBibleTests(unittest.TestCase):
    def test_emotion_categories(self):
        for label,expected in [("dịu dàng","warm"),("hạnh phúc","happy"),("đau lòng","sad"),("lo lắng","tense"),("kiên định","firm"),("lạnh lùng","cold"),("tức giận","angry"),("bất ngờ","surprised"),("xúc động","moved"),("unknown","neutral")]:
            self.assertEqual(b.emotion(label),expected)
    def test_voice_ids(self):
        profiles=b.load(b.HERE/"voice-bible.json")["profiles"]
        self.assertEqual(len(profiles),8)
        self.assertEqual(len({p["voice_id"] for p in profiles}),8)
        for p in profiles:
            self.assertEqual(p["voice_id"],"VOICE-"+p["character_id"][-2:])
            self.assertIsNone(p["engine_voice_id"])
            self.assertIsNone(p["reference_audio"])
    def test_phone_override(self):
        self.assertEqual(b.OVERRIDES[("EP07-SC08",0)],"warm")
    def test_final_dialogue_overrides(self):
        for scene in ("EP11-SC16","EP11-SC17"):
            self.assertTrue(all((scene,i) in b.OVERRIDES for i in range(3)))
