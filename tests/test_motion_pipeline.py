import copy,importlib, json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"production/Phase-4.C"
sys.path.insert(0,str(ROOT))
import motion as m
import render_motion as r
import verify_motion as v
class MotionTests(unittest.TestCase):
    def test_suite(self):
        self.assertEqual([m.validate(c)["frames"] for c in m.suite()],[75,75,25,75,75,225])
    def test_fractional_frame(self):
        with self.assertRaises(ValueError):m.frames(1.01)
    def test_bad_effect(self):
        with self.assertRaises(ValueError):m.config("unknown")
    def test_ease(self):
        c=m.config("zoom_in");self.assertEqual(m.pose(c,0),(1,.5,.5));self.assertAlmostEqual(m.pose(c,74)[0],1.12)
        self.assertLess(m.pose(c,1)[0]-1,(.12/74))
    def test_crop(self):
        c=m.config("zoom_in");c["subject_box"]=[0,0,1,1]
        with self.assertRaises(ValueError):m.validate(c)
    def test_layers(self):
        c=m.config("parallax");c["layers"].pop()
        with self.assertRaises(ValueError):m.validate(c)
    def test_bad_keyframes(self):
        c=m.config("hold");c["keyframes"][1]["frame"]=0
        with self.assertRaises(ValueError):m.validate(c)
    def test_graph(self):
        for c in m.suite():
            a=r.args("ffmpeg",c,"libx264",Path("test.mp4"));self.assertIn("-n",a);self.assertIn("-an",a);self.assertEqual(a[a.index("-frames:v")+1],str(c["frames"]))
        self.assertEqual(r.graph(m.config("parallax")).count("overlay="),2)
    def test_encoder(self):
        with self.assertRaises(ValueError):r.args("ffmpeg",m.config("hold"),"other",Path("x"))
    def test_runtime_gate(self):
        filters="\n".join(".. "+x+" V->V" for x in ("zoompan","overlay","format","colorkey","drawgrid","drawbox","color"))
        args=("ffmpeg version 9","GNU General Public License","--enable-gpl",filters,"V..... libx264 encoder","libx264")
        self.assertEqual(len(r.runtime_gate(*args)),7)
        for index,value in ((1,"unknown"),(2,"--enable-nonfree"),(3,""),(4,"")):
            a=list(args);a[index]=value
            with self.assertRaises(ValueError):r.runtime_gate(*a)
    def test_sample_args_ffmpeg9(self):
        a=v.sample_args("ffmpeg",Path("clip.mp4"),75)
        self.assertNotIn("-vsync",a)
        self.assertEqual(a[a.index("-fps_mode")+1],"passthrough")
        self.assertEqual(a[a.index("-c:v")+1],"rawvideo")
        self.assertEqual(a[a.index("-threads:v")+1],"1")
        self.assertEqual(a[-1],"pipe:1")
        self.assertIn("eq(n\\,0)+eq(n\\,37)+eq(n\\,74)",a[a.index("-vf")+1])
    def test_probe(self):
        p={"streams":[{"codec_type":"video","codec_name":"h264","width":1080,"height":1920,"pix_fmt":"yuv420p","avg_frame_rate":"25/1","nb_read_frames":"75"}],"format":{"duration":"3.0"}}
        v.probe_ok(p,75)
        p["streams"][0]["nb_read_frames"]="74"
        with self.assertRaises(ValueError):v.probe_ok(p,75)
    def test_visual(self):
        a=[[100,150,169,324],None];b=[[90,140,180,335],None]
        v.visual_check("zoom_in",a,b)
        with self.assertRaises(ValueError):v.visual_check("zoom_in",a,a)
        v.visual_check("parallax",[a[0],[25,100,74,349]],[[112,150,181,324],[31,100,80,349]])
    def test_cache(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d).resolve();f=p/"hold.mp4";f.write_bytes(b"synthetic")
            c=m.config("hold");row={"config":c,"status":"pass","key":"k","filename":f.name,"bytes":f.stat().st_size,"sha256":r.sha(f)}
            self.assertEqual(r.cache_hit(p,{"results":[row]},"k",c),f)
            f.write_bytes(b"corrupted")
            self.assertIsNone(r.cache_hit(p,{"results":[row]},"k",c))
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d).resolve();run=p/"run-test";run.mkdir()
            (run/"checkpoint-000.json").write_text(json.dumps({"mode":"synthetic_only","render_authorized":False,"status":"incomplete"}))
            (run/"checkpoint-001.json").write_text("{")
            self.assertEqual(r.recover(run,p)["checkpoint"],"checkpoint-000.json")
            (run/"motion-report.json").write_text("{}")
            with self.assertRaises(ValueError):r.recover(run,p)
    def test_plan(self):
        rows=[]
        for tech,count in (("motion_2_5d",295),("image_to_video",94),("lip_sync",70),("text_overlay",1)):
            for i in range(count):
                x={"shot_id":f"{tech}-{i}","technique":tech,"status":"planned_blocked","blockers":["renderer_not_qualified"],"resolution":[1080,1920],"aspect_ratio":"9:16","start":0,"end":1,"duration":1};x["input_key"]=m.digest(x);rows.append(x)
        a=m.plan({"shots":rows});self.assertEqual(len(a["plans"]),295);self.assertFalse(a["render_authorized"])
        rows[0]["duration"]=2
        with self.assertRaises(ValueError):m.plan({"shots":rows})
if __name__=="__main__":unittest.main()
