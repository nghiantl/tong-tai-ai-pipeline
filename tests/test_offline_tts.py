import importlib.util
import unittest
import tempfile
import wave
from pathlib import Path
p=Path(__file__).resolve().parents[1]/"production/Phase-3.G/tts.py"
spec=importlib.util.spec_from_file_location("tts",p)
t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
class OfflineTests(unittest.TestCase):
    def test_binding(self):
        with self.assertRaises(ValueError):t.binding({"voices":{"V":{"preset":"x","approved":False}}},"V")
        b={"preset":"x","approved":True,"rights_confirmed":True}
        self.assertEqual(t.binding({"voices":{"V":b}},"V"),b)
    def test_wav(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.wav"
            with wave.open(str(p),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000);w.writeframes(b"\x00\x00"*24000)
            self.assertEqual(t.wav_info(p)["seconds"],1)
            self.assertEqual(len(t.digest(p)),64)
    def test_invalid_rate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.wav"
            with wave.open(str(p),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(48000);w.writeframes(b"\x00\x00"*10)
            with self.assertRaises(ValueError):t.wav_info(p)

    def test_cache_resume(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.wav";m=p.with_suffix(".json")
            with wave.open(str(p),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000);w.writeframes(b"\x00\x00"*10)
            m.write_text(json.dumps({"key":"a","sha256":t.digest(p)}))
            self.assertTrue(t.cache_valid(p,m,"a"))
            self.assertFalse(t.cache_valid(p,m,"b"))
            p.write_bytes(b"corrupt")
            self.assertFalse(t.cache_valid(p,m,"a"))
            m.write_text("invalid json")
            self.assertFalse(t.cache_valid(p,m,"a"))
    def test_model_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"model.onnx"
            with self.assertRaises(ValueError):t.model_manifest(d)
            p.write_bytes(b"one")
            first=t.model_manifest(d)
            p.write_bytes(b"two")
            self.assertNotEqual(first,t.model_manifest(d))

    def test_aq_metrics(self):
        from audio_quality import metrics,flags
        self.assertIn("clipping",flags(metrics([1.,-1.,.1])))
        self.assertIn("rms",flags(metrics([0.]*240)))
        self.assertIn("silence",flags(metrics([0.]*48000)))
        self.assertEqual(flags(metrics([.1,-.1]*240)),[])
    def test_aq_headroom(self):
        from audio_quality import metrics,flags
        self.assertIn("headroom",flags(metrics([.8,-.8]*240)))
    def test_delivery(self):
        from audio_quality import delivery
        self.assertEqual(delivery(1,"neutral"),1)
        self.assertEqual(delivery(.9,"sad"),.855)
        self.assertEqual(delivery(1.15,"angry"),1.15)
        with self.assertRaises(ValueError):delivery(1,"unknown")
    def test_approved_manifest(self):
        config=t.load(t.HERE/"voices.approved.json")
        self.assertEqual(len(config["model_manifest"]),6)
        self.assertTrue(all(len(v)==64 for v in config["model_manifest"].values()))
        self.assertEqual(len({v["preset"] for v in config["voices"].values()}),8)
