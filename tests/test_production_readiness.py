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
