import sys,unittest,tempfile,json,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]/"production/Phase-4.G"
sys.path.insert(0,str(ROOT))
import engine_plan as p
import engine as e
import mock_routes as m
import verify_engine as v
class EngineTests(unittest.TestCase):
    def test_fixtures(self):
        rows=p.fixtures();self.assertEqual(len(rows),8);self.assertEqual(len({t["task_id"] for t in rows}),8)
        self.assertEqual({t["technique"] for t in rows},set(p.COUNTS))
    def test_dependencies_order(self):
        seen=set()
        for t in p.fixtures():
            self.assertTrue(set(t["dependencies"])<=seen);seen.add(t["task_id"])
    def test_production_denied(self):
        with self.assertRaises(ValueError):p.authorize({"task_id":"EP01-SC01-SH01","mode":"measured_local"})
    def test_mutated_fixture_denied(self):
        with self.assertRaises(ValueError):p.authorize(dict(p.fixtures()[0],frames=26))
    def test_routes(self):
        for t in p.fixtures():
            args=m.command("ffmpeg",t,"out.mp4")
            self.assertEqual(args[0],"ffmpeg");self.assertIn("-n",args);self.assertIn("libx264",args)
            self.assertEqual(args[args.index("-frames:v")+1],str(t["frames"]))
    def test_normal_transition(self):
        r={"state":"planned","history":["planned"]}
        for s in ("queued","running","validating","completed"):e.transition(r,s)
        self.assertEqual(r["state"],"completed")
    def test_retry_transition(self):
        r={"state":"running","history":["running"]}
        for s in ("failed","queued","running","validating","completed"):e.transition(r,s)
        self.assertEqual(r["state"],"completed")
    def test_terminal_rejects(self):
        for s in ("blocked","completed"):
            with self.assertRaises(ValueError):e.transition({"state":s,"history":[s]},"running")
    def test_illegal_transition(self):
        with self.assertRaises(ValueError):e.transition({"state":"planned","history":["planned"]},"completed")
    def test_progress_initial(self):
        d=e.progress([{"state":"planned"}]*8,1);self.assertEqual(d["percent"],0);self.assertIsNone(d["eta_seconds"])
    def test_progress_partial(self):
        d=e.progress([{"state":"completed"}]*2+[{"state":"planned"}]*6,4);self.assertEqual(d["percent"],25);self.assertEqual(d["eta_seconds"],12)
    def test_progress_terminal(self):
        d=e.progress([{"state":"completed"}]*6+[{"state":"failed"},{"state":"blocked"}],8);self.assertEqual(d["percent"],100);self.assertEqual(d["eta_seconds"],0)
    def test_selection(self):
        rows=[{"episode":"EP01","scene_id":"EP01-SC01","task_id":"EP01-SC01-SH01","technique":"lip_sync"}]
        self.assertEqual(p.select(rows,episode="EP01",technique="lip_sync"),rows);self.assertEqual(p.select(rows,episode="EP02"),[])
    def test_invalid_filter(self):
        for kw in ({"episode":"EP12"},{"scene":"../../"},{"shot":"bad"},{"technique":"other"}):
            with self.assertRaises(ValueError):p.select([],**kw)
    def test_safe_root(self):
        with self.assertRaises(ValueError):e.safe_root(p.ROOT)
    def test_containment(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):e.contained(Path(tmp).resolve(),"../bad.mp4")
    def test_cache_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp).resolve();t=p.fixtures()[0];f=folder/(t["task_id"]+".mp4");f.write_bytes(b"test")
            r={"task":t,"state":"completed","key":"key","filename":f.name,"bytes":4,"sha256":p.sha(f)}
            old=(folder,{"tasks":[r]});self.assertEqual(e.cache_source(old,t,"key"),f)
            self.assertIsNone(e.cache_source(old,t,"bad"));f.write_bytes(b"fail");self.assertIsNone(e.cache_source(old,t,"key"))
    def test_fault_cache_disabled(self):
        self.assertIsNone(e.cache_source((None,{}),p.fixtures()[4],"key"))
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();folder=root/"run-old";folder.mkdir()
            (folder/"checkpoint-0001.json").write_text(json.dumps({"mode":e.MODE,"status":"incomplete","render_authorized":False}))
            (folder/"checkpoint-0002.json").write_text("{")
            self.assertEqual(e.prior(root,folder,True)["checkpoint"],"checkpoint-0001.json")
            (folder/"engine-report.json").write_text("{}")
            with self.assertRaises(ValueError):e.prior(root,folder,True)
    def test_cache_report_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();folder=root/"run-old";folder.mkdir()
            (folder/"engine-report.json").write_text(json.dumps({"mode":e.MODE,"status":"synthetic_pass_pending_owner_review","render_authorized":True}))
            with self.assertRaises(ValueError):e.prior(root,folder,False)
    def test_conflicting_modes(self):
        with self.assertRaises(ValueError):e.run(p.ROOT,"a","b")
    def test_probe(self):
        t=p.fixtures()[0];d={"streams":[{"codec_type":"video","codec_name":"h264","width":320,"height":568,"pix_fmt":"yuv420p","avg_frame_rate":"25/1","nb_read_frames":"25","start_time":"0","duration":"1"}],"format":{"duration":"1"}}
        v.probe_ok(d,t);d["streams"][0]["nb_read_frames"]="24"
        with self.assertRaises(ValueError):v.probe_ok(d,t)
    def test_geometry_truncated(self):
        with self.assertRaises(ValueError):v.check_geometry(p.fixtures()[0],b"")
    def test_geometry_missing(self):
        with self.assertRaises(ValueError):v.check_geometry(p.fixtures()[0],bytes(160*284*3*25))
    def test_red_bbox(self):
        self.assertEqual(v.red_bbox(bytes((255,0,0,0,0,0,255,0,0,0,0,0)),2),[0,0,0,1])
    def test_policy(self):
        self.assertEqual(e.POLICY,v.POLICY);self.assertEqual(e.POLICY["max_attempts"],3);self.assertEqual(e.POLICY["parallel_tasks"],1)
    def test_disk_guard(self):
        with patch.object(e.q.hw,"disk",return_value={"available":True,"free_bytes":2*1024**3}):
            self.assertFalse(e.q.disk_ok("C","D"))
    def test_inventory(self):
        # Exact counts and timeline with artificial IDs, no film assets or audio.
        techs=[k for k,n in p.COUNTS.items() for _ in range(n)]
        rows=[];tasks=[];previous=None;i=0
        for epnum in range(1,12):
            ep=f"EP{epnum:02d}";count=42 if epnum<=9 else 41
            cursor=0
            for j in range(count):
                scene=f"{ep}-SC{j%18+1:02d}";sid=f"{scene}-SH{j//18+1:02d}"
                end=180 if j==count-1 else cursor+4
                r={"shot_id":sid,"episode":ep,"scene_id":scene,"technique":techs[i],"mode":"synthetic_fixture","status":"planned_blocked","blockers":["locked"],"previous_shot":previous,"start":cursor,"end":end,"duration":end-cursor,"resolution":[1080,1920],"aspect_ratio":"9:16","output":f"renders/{ep}/{sid}.mp4","audio":[{"line_id":str(i)}] if i<169 else []}
                r["input_key"]=p.digest(r);rows.append(r)
                tasks.append({"task_id":sid,"shot_id":sid,"episode":ep,"technique":techs[i],"input_key":r["input_key"],"output":r["output"],"state":"blocked","blockers":["locked"],"dependencies":p.DEPS,"attempts":0,"max_attempts":3})
                cursor=end;previous=sid;i+=1
        registry=p.load(p.ROOT/"production/Phase-4.B/renderer-registry.json")
        manifest={"mode":"synthetic_fixture","shots":rows};queue={"mode":"synthetic_fixture","tasks":tasks}
        d=p.inventory(manifest,queue,registry);self.assertEqual(d["blocked"],460);self.assertEqual(d["render_ready"],0)
        self.assertTrue(all(t["state"]=="blocked" and not t["render_authorized"] for t in d["tasks"]))
        queue["tasks"][0]["state"]="queued"
        with self.assertRaises(ValueError):p.inventory(manifest,queue,registry)
    def test_qa_rename_only(self):
        original={"probe":{"streams":[{"codec_name":"h264","duration":"1.000"}],"format":{"filename":"attempt-1.mp4","duration":"1.000","size":"3063"}},"frames":25,"geometry_errors":0}
        fresh=copy.deepcopy(original);fresh["probe"]["format"]["filename"]="final.mp4"
        self.assertNotEqual(original,fresh)
        self.assertEqual(v.stable_qa(original),v.stable_qa(fresh))
        self.assertEqual(original["probe"]["format"]["filename"],"attempt-1.mp4")
    def test_qa_other_metadata_not_ignored(self):
        original={"probe":{"streams":[{"codec_name":"h264","duration":"1.000"}],"format":{"filename":"attempt.mp4","duration":"1.000","size":"3063"}},"frames":25,"geometry_errors":0}
        for keys,value in [(("probe","format","duration"),"2.000"),(("probe","format","size"),"1"),(("frames",),24),(("geometry_errors",),1)]:
            fresh=copy.deepcopy(original);x=fresh
            for k in keys[:-1]:x=x[k]
            x[keys[-1]]=value
            self.assertNotEqual(v.stable_qa(original),v.stable_qa(fresh))
        fresh=copy.deepcopy(original);fresh["probe"]["streams"][0]["codec_name"]="hevc"
        self.assertNotEqual(v.stable_qa(original),v.stable_qa(fresh))
if __name__=="__main__":unittest.main()
