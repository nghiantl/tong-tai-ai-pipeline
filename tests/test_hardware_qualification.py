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

import json, os, sys, tempfile, hashlib
from unittest.mock import patch
v_spec=importlib.util.spec_from_file_location("qualification_validator",q.ROOT/"production/Phase-4.A/validate-qualification.py")
v=importlib.util.module_from_spec(v_spec);v_spec.loader.exec_module(v)
def inventory(c=3,d=30):
    return {"system_disk":{"available":True,"free_bytes":c*q.hw.GIB},"production_disk":{"available":True,"free_bytes":d*q.hw.GIB},"ffmpeg":{"available":True,"encoders":["libx264"]},"ffprobe":{"available":True},"findings":[],"disk_policy":{"system_min_gib":3,"production_min_gib":30,"system_recommended_gib":5}}
def report():
    inv=inventory()
    return {"mode":"inventory_only","inventory":inv,"results":[],"render_authorized":False,"recommended_profile":None,"disk_stop":False,"final_disks":{"system":inv["system_disk"],"production":inv["production_disk"]},"status":"blocked_or_not_qualified"}
class SafetyTests(unittest.TestCase):
    def test_exact_disk_boundaries(self):
        self.assertEqual(q.findings_for(inventory()),[])
        self.assertEqual(q.findings_for(inventory(2.99,29.99)),[{"code":"system_disk_low_or_unknown","severity":"blocker","planning_minimum_gib":3},{"code":"production_disk_low_or_unknown","severity":"blocker","planning_minimum_gib":30}])
    def test_legacy_gate_not_reused(self):
        d=inventory(4,35);d["findings"]=[{"code":"system_disk_low_or_unknown","severity":"blocker","planning_minimum_gib":15}]
        self.assertEqual(q.findings_for(d),[])
    def test_unknown_disk(self):
        d=inventory();d["system_disk"]={"available":False,"free_bytes":None}
        self.assertEqual(q.findings_for(d)[0]["code"],"system_disk_low_or_unknown")
    def test_guard_reads_both_disks(self):
        with patch.object(q.hw,"disk",side_effect=[{"available":True,"free_bytes":3*q.hw.GIB},{"available":True,"free_bytes":29*q.hw.GIB}]):
            self.assertFalse(q.disk_ok("C","D"))
    def test_never_start_blocked(self):
        with patch.object(q.subprocess,"Popen") as p:
            self.assertEqual(q.execute(["never"],{},lambda:False)[0],-2);p.assert_not_called()
    def test_midrun_disk_stop(self):
        with tempfile.TemporaryDirectory() as d:
            env=dict(os.environ,TEMP=d);calls=iter([True,False,False])
            rc,_,err,_=q.execute([sys.executable,"-c","import time;time.sleep(5)"],env,lambda:next(calls,False))
            self.assertEqual((rc,err),(-2,"disk_blocked"))
            self.assertEqual(len(list(Path(d).glob("*.log"))),2)
    def test_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            rc,_,err,_=q.execute([sys.executable,"-c","import time;time.sleep(5)"],dict(os.environ,TEMP=d),timeout=.01)
            self.assertEqual((rc,err),(-1,"timeout"))
    def test_nonzero_exit(self):
        with tempfile.TemporaryDirectory() as d:
            rc,_,_,_=q.execute([sys.executable,"-c","raise SystemExit(7)"],dict(os.environ,TEMP=d))
            self.assertEqual(rc,7)
    def test_recover_skips_truncated_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"run-test";p.mkdir()
            (p/"checkpoint-001.json").write_text(json.dumps({"status":"incomplete","mode":"synthetic_runtime","render_authorized":False,"results":[{}]}))
            (p/"checkpoint-002.json").write_text("{")
            before={x.name:x.read_bytes() for x in p.iterdir()}
            r=q.recover(p);self.assertEqual(r["recorded_results"],1);self.assertEqual(r["policy"],"restart_all_no_reuse")
            self.assertEqual(before,{x.name:x.read_bytes() for x in p.iterdir()})
    def test_recover_rejects_completed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"run-test";p.mkdir();(p/"qualification.json").write_text("{}")
            with self.assertRaises(ValueError):q.recover(p)
    def test_restart_requires_same_root(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"run-test";p.mkdir()
            with patch.object(q,"safe_root",return_value=Path(d)/"other"),patch.object(q,"recover",return_value={"previous_run":str(p)}):
                with self.assertRaises(ValueError):q.run(Path(d)/"other",True,p)
    def test_validator_inventory(self):
        self.assertEqual(v.validate(report(),Path("."))["errors"],0)
    def test_validator_rejects_authorization(self):
        r=report();r["render_authorized"]=True
        with self.assertRaises(ValueError):v.validate(r,Path("."))
    def test_validator_rejects_missing_results(self):
        r=report();r["mode"]="synthetic_runtime"
        with self.assertRaises(ValueError):v.validate(r,Path("."))
    def test_validator_rejects_false_profile(self):
        r=report();r["recommended_profile"]={"encoder":"libx264"}
        with self.assertRaises(ValueError):v.validate(r,Path("."))
    def test_validator_rejects_wrong_policy(self):
        r=report();r["inventory"]["disk_policy"]["system_min_gib"]=0
        with self.assertRaises(ValueError):v.validate(r,Path("."))
    def test_validator_rejects_false_success(self):
        r=report();r["mode"]="synthetic_runtime";r["results"]=[{"encoder":e,"width":w,"height":h,"status":"not_advertised"} for e,w,h in v.EXPECTED]
        with self.assertRaises(ValueError):v.validate(r,Path("."))
    def test_validator_hash_and_probe(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);r=report();r["mode"]="synthetic_runtime";r["results"]=[]
            for e,w,h in v.EXPECTED:
                row={"encoder":e,"width":w,"height":h,"status":"not_advertised"}
                if e=="libx264":
                    name=f"{e}-{w}.mp4";data=b"fixture-not-real-media";(p/name).write_bytes(data)
                    row.update(status="pass",filename=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),returncode=0,elapsed_seconds=1,encoding_fps=75,probe={"streams":[{"codec_type":"video","codec_name":"h264","width":w,"height":h,"avg_frame_rate":"25/1","nb_read_frames":"75"},{"codec_type":"audio","codec_name":"aac","sample_rate":"48000","channels":2}],"format":{"duration":"3"}})
                r["results"].append(row)
            r["status"]="qualified_pending_review";r["recommended_profile"]={"encoder":"libx264","fps":25,"audio":"aac","status":"pending_owner_approval"}
            self.assertEqual(v.validate(r,p)["cpu_passed"],2)
            (p/"libx264-720.mp4").write_bytes(b"x"*len(data))
            with self.assertRaises(ValueError):v.validate(r,p)
    def test_qa_checklist(self):
        rows=json.loads((q.ROOT/"production/Phase-4.A/qa-checklist.json").read_text(encoding="utf-8"))
        self.assertEqual([x["id"] for x in rows],[f"QA-{i:03d}" for i in range(1,101)])
        self.assertEqual(len({x["criterion"] for x in rows}),100)
        self.assertTrue(all(x["criterion"] and x["evidence_required"] for x in rows))
