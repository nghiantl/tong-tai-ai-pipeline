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

    def test_retry_second_and_third_attempt(self):
        from unittest.mock import patch,Mock
        for failures in (1,2):
            engine=Mock()
            bad={"clipped_samples":1,"peak":1,"rms_dbfs":-15,"longest_quiet_seconds":0}
            good={"clipped_samples":0,"peak":.5,"rms_dbfs":-20,"longest_quiet_seconds":0}
            with patch.object(t,"prepare_float",return_value=(None,{"gain":1})),patch.object(t,"write_pcm"),patch.object(t,"inspect_wav",side_effect=[bad]*failures+[good]):
                quality,adjustment,attempt=t.synthesize_checked(engine,"original","preset",1,None,"TEST")
            self.assertEqual(attempt,failures+1)
            self.assertEqual(quality,good)
            self.assertEqual(engine.infer.call_count,failures+1)
            for call in engine.infer.call_args_list:
                self.assertEqual(call.args,("original",))
                self.assertEqual(call.kwargs,{"voice":"preset","speed":1})
    def test_retry_exhausted(self):
        from unittest.mock import patch,Mock
        engine=Mock()
        bad={"clipped_samples":0,"peak":0,"rms_dbfs":-240,"longest_quiet_seconds":2}
        with patch.object(t,"prepare_float",return_value=(None,{})),patch.object(t,"write_pcm"),patch.object(t,"inspect_wav",return_value=bad):
            with self.assertRaisesRegex(ValueError,"TEST: AQ failed after 3 attempts"):
                t.synthesize_checked(engine,"original","preset",1,None,"TEST")
        self.assertEqual(engine.infer.call_count,3)
    def test_qualified_cache_rejects_bad_pcm_even_with_matching_hash(self):
        import json,struct
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.wav";m=p.with_suffix(".json")
            for sample,accepted in ((3000,True),(32767,False),(0,False),(28000,False)):
                with wave.open(str(p),"wb") as w:
                    w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000)
                    w.writeframes(struct.pack("<hh",sample,-sample)*12000)
                m.write_text(json.dumps({"key":"a","sha256":t.digest(p)}))
                self.assertTrue(t.cache_valid(p,m,"a"))
                self.assertEqual(t.qualified_cache(p,m,"a") is not None,accepted)
    def test_qualified_cache_inspection_failure(self):
        from unittest.mock import patch
        with patch.object(t,"cache_valid",return_value=True),patch.object(t,"inspect_wav",side_effect=ValueError("truncated")):
            self.assertIsNone(t.qualified_cache(None,None,"a"))
