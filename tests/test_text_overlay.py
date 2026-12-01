import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"production/Phase-4.D"
sys.path.insert(0,str(ROOT))
import text_plan as t
import font_gate as f
import render_text as r
import verify_text as v
class TextTests(unittest.TestCase):
    def test_suite(self):
        self.assertEqual(len(t.suite()),6)
        for c in t.suite():self.assertEqual(t.validate(c)["frames"],125)
    def test_production_text_rejected(self):
        c=dict(t.suite()[0],text=t.TITLE)
        with self.assertRaises(ValueError):r.graph(c)
    def test_graph(self):
        for c in t.suite():
            g=r.graph(c);self.assertIn("expansion=none",g);self.assertIn("text_shaping=1",g)
        self.assertIn("alpha=",r.graph(t.suite()[1]));self.assertIn("borderw=3",r.graph(t.suite()[-1]))
    def test_alignment(self):
        self.assertIn("x=128",r.graph(t.suite()[3]));self.assertIn("x=w-128-tw",r.graph(t.suite()[4]))
    def test_encoder(self):
        a=r.args("ffmpeg",t.suite()[0],"libx264");self.assertIn("-n",a);self.assertIn("-an",a);self.assertEqual(a[a.index("-frames:v")+1],"125")
        with self.assertRaises(ValueError):r.args("ffmpeg",t.suite()[0],"unknown")
    def test_gate(self):
        a=["GNU General Public License","--enable-gpl","drawtext","V..... libx264","libx264","text_shaping textfile"]
        r.gate(*a)
        a[1]="--enable-nonfree"
        with self.assertRaises(ValueError):r.gate(*a)
    def test_font_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"font.ttf";p.write_bytes(b"bad")
            with self.assertRaises(ValueError):f.cmap_glyphs(p,{65})
    def test_probe(self):
        p={"streams":[{"codec_type":"video","codec_name":"h264","width":1080,"height":1920,"pix_fmt":"yuv420p","avg_frame_rate":"25/1","nb_read_frames":"125"}],"format":{"duration":"5"}}
        v.probe_ok(p);p["streams"][0]["nb_read_frames"]="124"
        with self.assertRaises(ValueError):v.probe_ok(p)
    def test_sample_args(self):
        a=v.sample_args("ffmpeg","clip.mp4");self.assertIn("-fps_mode",a);self.assertNotIn("-vsync",a);self.assertEqual(a[-1],"pipe:1")
    def test_visual(self):
        x={"count":200,"bbox":[75,210,195,270]};empty={"count":0,"bbox":None}
        v.visual(t.suite()[0],[x,x,x]);v.visual(t.suite()[1],[empty,x,empty])
        with self.assertRaises(ValueError):v.visual(t.suite()[1],[x,x,x])
    def test_safe_zone(self):
        x={"count":200,"bbox":[5,210,195,270]}
        with self.assertRaises(ValueError):v.visual(t.suite()[0],[x,x,x])
    def test_cache(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d).resolve();c=t.suite()[0];x=p/"static.mp4";x.write_bytes(b"test")
            row={"config":c,"key":"k","status":"pass","filename":x.name,"bytes":4,"sha256":t.sha(x)}
            self.assertEqual(r.cache_hit((p,{"results":[row]}),c,"k"),x);x.write_bytes(b"fail")
            self.assertIsNone(r.cache_hit((p,{"results":[row]}),c,"k"))
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d).resolve();x=p/"run-test";x.mkdir()
            (x/"checkpoint-000.json").write_text(json.dumps({"mode":"synthetic_only","status":"incomplete","render_authorized":False}))
            (x/"checkpoint-001.json").write_text("{")
            self.assertTrue(r.previous(p,x,False).endswith("checkpoint-000.json"))
            (x/"text-report.json").write_text("{}")
            with self.assertRaises(ValueError):r.previous(p,x,False)
    def test_registry(self):
        d=json.loads((ROOT/"font-registry.json").read_text(encoding="utf-8"));self.assertFalse(d["render_authorized"]);self.assertFalse(d["fallback"]["automatic_install"])
if __name__=="__main__":unittest.main()
