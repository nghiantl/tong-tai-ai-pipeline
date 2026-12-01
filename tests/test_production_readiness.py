import importlib.util,tempfile,unittest,hashlib
from pathlib import Path
def module(name,file):
    p=Path(__file__).resolve().parents[1]/"production/Phase-3.I"/file
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
b=module("manifest","build-production-manifest.py")
q=module("policy","queue-policy.py")
class ReadinessTests(unittest.TestCase):
    def test_canonical_key(self):
        self.assertEqual(b.digest({"a":1,"b":2}),b.digest({"b":2,"a":1}))
        self.assertNotEqual(b.digest({"a":1}),b.digest({"a":2}))
    def test_reference_identity(self):
        r={"id":"I","owner":"CHAR-01","path":"x","sha256":"h","role":"MASTER"}
        p={"characters":[{"character":"CHAR-01","identity":r,"wardrobe":r,"expression":None,"angle":None}],"location_reference":None,"location_detail_reference":None}
        self.assertEqual(b.references(p,{"I":r}),[r,r])
        with self.assertRaisesRegex(ValueError,"reference identity"):b.references(p,{"I":{**r,"sha256":"changed"}})
        with self.assertRaisesRegex(ValueError,"unknown reference"):b.references(p,{})
        p["characters"][0]["identity"]=None
        with self.assertRaisesRegex(ValueError,"mandatory"):b.references(p,{"I":r})
    def test_output_guard(self):
        for name in ("production","voices","phase3h-local","characters",".git"):
            with self.assertRaises(ValueError):b.safe_output(b.ROOT/name/"reports")
    def test_cache_and_resume(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"shot.mp4";p.write_bytes(b"synthetic bytes")
            t={"state":"pending","blockers":[],"input_key":"a","output":"shot.mp4","attempts":0,"max_attempts":3}
            r={"key":q.key("a","engine-v1"),"visual_qa":"pass","sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
            self.assertTrue(q.cache_hit(t,r,root,"engine-v1"))
            self.assertEqual(q.resume_state(t,r,root,"engine-v1"),"cached")
            self.assertFalse(q.cache_hit(t,r,root,"engine-v2"))
            self.assertFalse(q.cache_hit({**t,"state":"blocked"},r,root,"engine-v1"))
            self.assertFalse(q.cache_hit(t,{**r,"visual_qa":"pending"},root,"engine-v1"))
            p.write_bytes(b"changed")
            self.assertFalse(q.cache_hit(t,r,root,"engine-v1"))
    def test_retry_budget(self):
        t={"state":"failed","blockers":[],"attempts":2,"max_attempts":3}
        self.assertTrue(q.retry_allowed(t))
        self.assertFalse(q.retry_allowed({**t,"attempts":3}))
        self.assertFalse(q.retry_allowed({**t,"blockers":["renderer"]}))
        self.assertEqual(q.resume_state({**t,"state":"blocked"}, {},Path("."),None),"blocked")

class PreflightTests(unittest.TestCase):
    def test_disk_and_encoder_gates(self):
        h=module("hardware","hardware-preflight.py")
        good={"available":True,"free_bytes":100*h.GIB}
        low={"available":True,"free_bytes":2*h.GIB}
        f={"available":True,"encoders":["libx264"]}
        self.assertEqual(h.gates(good,good,f,f),[])
        self.assertEqual(h.gates(low,good,f,f)[0]["code"],"system_disk_low_or_unknown")
        self.assertEqual(h.gates(good,low,f,f)[0]["code"],"production_disk_low_or_unknown")
        self.assertEqual(h.gates(good,good,{"available":False,"encoders":[]},f)[0]["code"],"ffmpeg_or_ffprobe_unavailable")
        self.assertEqual(h.gates(good,good,{"available":True,"encoders":[]},f)[0]["code"],"cpu_h264_encoder_unconfirmed")
    def test_risk_classification(self):
        p=module("preflight","build-preflight.py")
        r={"prompt":{"prop_ids":["P"],"characters":[{"expression":None}],"review_flags":["WARN-08"],"continuity":{"constraints":[]},"overlay":None},"shot":{"lip_sync":True},"duration":1,"audio":[{"pacing":{"priority_review":True}}],"review_flags":["Verify action remains legible"]}
        self.assertEqual({x["code"] for x in p.classify(r)},{"prop_reference_unverified","expression_text_only","short_shot","long_post_roll","movement_mouth_hidden","locked_warning","lip_sync_qualification"})
        r["duration"]=2
        self.assertNotIn("short_shot",{x["code"] for x in p.classify(r)})
    def test_report_rejects_duplicate_shot(self):
        p=module("preflight","build-preflight.py")
        with self.assertRaisesRegex(ValueError,"shot coverage"):p.reports({"shots":[{"shot_id":"S"}]*460},[])
    def test_report_rejects_missing_asset_registry(self):
        p=module("preflight","build-preflight.py")
        with self.assertRaisesRegex(ValueError,"asset coverage"):p.reports({"shots":[{"shot_id":str(i)} for i in range(460)]},[])
    def test_cache_path_escape(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"outside.mp4";p.write_bytes(b"fixture")
            folder=root/"inside";folder.mkdir()
            t={"state":"pending","blockers":[],"input_key":"a","output":"../outside.mp4"}
            r={"key":q.key("a","engine"),"visual_qa":"pass","sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
            self.assertFalse(q.cache_hit(t,r,folder,"engine"))
