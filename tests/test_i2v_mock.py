import json,sys,tempfile,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]/"production/Phase-4.E"
sys.path.insert(0,str(ROOT))
import i2v_plan as p
import adapter
import render_mock as r
import verify_mock as v
class I2VTests(unittest.TestCase):
    def test_suite(self):
        self.assertEqual(len(p.suite()),6)
        self.assertEqual(sum(c["frames"] for c in p.suite()),500)
        for c in p.suite():p.validate(c)
    def test_duration(self):
        for x in (0,-1,1.01,float("nan"),True,181):
            with self.assertRaises(ValueError):p.frames(x)
        self.assertEqual(p.frames(1.04),26)
    def test_real_adapter_rejected(self):
        with self.assertRaises(ValueError):adapter.select("wan21")
    def test_film_config_rejected(self):
        with self.assertRaises(ValueError):adapter.MockAdapter().command("ffmpeg",dict(p.suite()[0],image="film.jpg"),"libx264","x.mp4")
    def test_command(self):
        for c in p.suite():
            a=adapter.MockAdapter().command("ffmpeg",c,"libx264","x.mp4")
            self.assertEqual(a[a.index("-frames:v")+1],str(c["frames"]))
            self.assertIn("-n",a);self.assertIn("-an",a);self.assertEqual(a.count("lavfi"),2)
            self.assertIn("overlay=",a[a.index("-filter_complex")+1])
    def test_bad_encoder(self):
        with self.assertRaises(ValueError):adapter.MockAdapter().command("ffmpeg",p.suite()[0],"unknown","x.mp4")
    def test_runtime_gate(self):
        a=["GNU General Public License","--enable-gpl","... color V\n... overlay V\n... format V","V..... libx264","libx264"]
        r.gate(*a);a[1]="--enable-nonfree"
        with self.assertRaises(ValueError):r.gate(*a)
    def test_missing_filter(self):
        with self.assertRaises(ValueError):r.gate("GNU General Public License","","... color V","V..... libx264","libx264")
    def test_probe(self):
        d={"streams":[{"codec_type":"video","codec_name":"h264","width":1080,"height":1920,"pix_fmt":"yuv420p","avg_frame_rate":"25/1","nb_read_frames":"25"}],"format":{"duration":"1"}}
        v.probe_ok(d,25);d["streams"][0]["nb_read_frames"]="24"
        with self.assertRaises(ValueError):v.probe_ok(d,25)
    def test_samples(self):
        a=v.sample_args("ffmpeg","x",75);self.assertIn("-fps_mode",a);self.assertIn("eq(n\\,74)",a[a.index("-vf")+1])
    def test_measure(self):
        raw=bytearray(270*480*3)
        for y in range(175,235):
            for x in range(80,140):raw[(y*270+x)*3]=255
        self.assertEqual(v.measure(raw)["bbox"],[80,175,139,234])
        with self.assertRaises(ValueError):v.measure(bytes(len(raw)))
    def test_trajectory(self):
        for c in p.suite():
            dx={"right":240,"left":-160,"down":0,"hold":0}[c["direction"]];dy=200 if c["direction"]=="down" else 0
            ms=[]
            for i in (0,c["frames"]//2,c["frames"]-1):
                t=i/(c["frames"]-1);x=(280+c["seed"]%40+120+dx*t)/4-.5;y=(820+dy*t)/4-.5
                ms.append({"center":[x,y],"bbox":[int(x)-29,int(y)-29,int(x)+30,int(y)+30],"count":3600})
            v.visual(c,ms);ms[1]["center"][0]+=10
            with self.assertRaises(ValueError):v.visual(c,ms)
    def test_cache(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d).resolve();c=p.suite()[0];x=path/"short.mp4";x.write_bytes(b"test")
            row={"config":c,"key":"key","status":"pass","filename":x.name,"bytes":4,"sha256":p.sha(x)}
            old=(path,{"results":[row]})
            self.assertEqual(r.hit(old,c,"key"),x);self.assertIsNone(r.hit(old,c,"wrong"));x.write_bytes(b"fail");self.assertIsNone(r.hit(old,c,"key"))
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();x=root/"run-old";x.mkdir()
            (x/"checkpoint-000.json").write_text(json.dumps({"mode":r.MODE,"status":"incomplete","render_authorized":False}))
            (x/"checkpoint-001.json").write_text("{")
            self.assertEqual(r.prior(root,x,False)["checkpoint"],"checkpoint-000.json")
            (x/"mock-report.json").write_text("{}")
            with self.assertRaises(ValueError):r.prior(root,x,False)
    def test_registry(self):
        d=p.load(ROOT/"model-registry.json");self.assertEqual(len(d["candidates"]),5);self.assertIsNone(d["real_i2v_selected"])
        for c in d["candidates"]:
            self.assertFalse(c["render_authorized"]);self.assertFalse(c["runtime_qualified"]);self.assertEqual(c["fp16_parameter_bytes"],c["parameters_billion"]*2e9)
        self.assertFalse(d["policy"]["download_authorized"]);self.assertFalse(d["policy"]["paid_services_authorized"])
    def test_output_safety(self):
        with self.assertRaises(ValueError):r.safe_root(p.ROOT/"production")
    def test_conflicting_modes(self):
        with self.assertRaises(ValueError):r.run(p.ROOT,cache_from="x",restart_from="y")
    def test_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"asset";a.write_bytes(b"fixture")
            reg=[{"id":str(i),"path":"asset","owner":"fixture","role":"identity","sha256":p.sha(a)} for i in range(204)]
            rows=[]
            for tech,count in p.COUNTS.items():
                for i in range(count):
                    sid=f"{tech}-{i}"
                    row={"shot_id":sid,"technique":tech,"status":"planned_blocked","blockers":["blocked"],"duration":3,"start":0,"end":3,"resolution":[1080,1920],"aspect_ratio":"9:16","prompt":{"shot_id":sid,"technique":tech,"image_prompt":"fixture","negative_prompt":"fixture","motion_instruction":"fixture"},"shot":{"camera_movement":"hold"},"references":[reg[0]],"review_flags":[],"previous_shot":None}
                    row["input_key"]=p.digest(row);rows.append(row)
            doc={"shots":rows}
            result=p.plan(doc,reg,root);self.assertEqual(len(result["plans"]),94);self.assertFalse(result["render_authorized"])
            a.write_bytes(b"tampered")
            with self.assertRaises(ValueError):p.plan(doc,reg,root)
            a.write_bytes(b"fixture");rows[0]["status"]="ready"
            with self.assertRaises(ValueError):p.plan(doc,reg,root)
if __name__=="__main__":unittest.main()
