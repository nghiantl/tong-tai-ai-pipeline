import importlib.util, unittest
from pathlib import Path
s=importlib.util.spec_from_file_location("qualification",Path(__file__).resolve().parents[1]/"production/Phase-4.A/qualify.py")
q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
class QualificationTests(unittest.TestCase):
    def test_synthetic_only(self):
        for e in q.ENCODERS:
            for w,h in q.SIZES:
                a=q.args_for("ffmpeg",e,w,h,"test.mp4")
                self.assertEqual([a[i+1] for i,x in enumerate(a) if x=="-i"],[f"testsrc2=size={w}x{h}:rate=25","sine=frequency=440:sample_rate=48000"])
                self.assertIn("-n",a)
    def test_invalid_encoder(self):
        with self.assertRaises(ValueError):q.args_for("ffmpeg","other",720,1280,"x")
    def test_invalid_size(self):
        with self.assertRaises(ValueError):q.args_for("ffmpeg","libx264",1,1,"x")
    def test_protected_root(self):
        for p in (q.ROOT,q.ROOT/"production",q.ROOT/"voices"):
            with self.assertRaises(ValueError):q.safe_root(p)
    def test_probe(self):
        d={"streams":[{"codec_type":"video","codec_name":"h264","width":720,"height":1280,"avg_frame_rate":"25/1","nb_read_frames":"75"},{"codec_type":"audio","codec_name":"aac","sample_rate":"48000","channels":2}],"format":{"duration":"3.0"}}
        q.validate_probe(d,720,1280)
        d["streams"][0]["nb_read_frames"]="74"
        with self.assertRaises(ValueError):q.validate_probe(d,720,1280)
        d["streams"][0]["nb_read_frames"]="75";d["format"]["duration"]="4"
        with self.assertRaises(ValueError):q.validate_probe(d,720,1280)
