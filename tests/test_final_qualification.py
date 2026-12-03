"""Phase 4.H regression without external media, fonts or FFmpeg downloads."""
import copy,json,math,struct,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"production/Phase-4.H"))
import qualification as h
import media_assembly as m
import run_qualification as r
import verify_final as v
class QualificationTests(unittest.TestCase):
    def test_shots(self):
        self.assertEqual(len(h.timeline()),8)
        self.assertEqual([x["frames"] for x in h.timeline()],[225,25,75,75,75,100,50,125])
    def test_frame_continuity(self):
        rows=h.timeline();self.assertEqual(rows[0]["start_frame"],0);self.assertEqual(rows[-1]["end_frame"],750)
        for a,b in zip(rows,rows[1:]):self.assertEqual(a["end_frame"],b["start_frame"])
    def test_samples(self):
        for x in h.timeline():self.assertEqual(x["end_sample"]-x["start_sample"],x["frames"]*960)
        self.assertEqual(h.timeline()[-1]["end_sample"],720000)
    def test_scenes(self):
        self.assertEqual([x["frames"] for x in h.scenes()],[250,150,225,125])
        self.assertEqual([x["end_frame"] for x in h.scenes()],[250,400,625,750])
    def test_scene_shot_groups(self):
        self.assertEqual([(x["first_shot"],x["end_shot"]) for x in h.scenes()],[(0,2),(2,4),(4,7),(7,8)])
    def test_active_windows(self):
        self.assertEqual(v.active_frames(),set(range(420,455))|set(range(480,510))|set(range(575,625)))
    def test_routes(self):
        for route in h.ROUTES:
            a=h.route_args(route,Path("root"),Path("font"),Path("license"),"source")
            self.assertEqual(a[0],sys.executable);self.assertEqual(Path(a[1]).name,route[2])
            self.assertIn("libx264",a);self.assertTrue(Path(a[1]).is_file())
            self.assertEqual("--font" in a,route[0]=="text")
    def test_invalid_route(self):
        with self.assertRaises(ValueError):h.route_args(("bad","4.C","bad.py","bad.py","bad.json","pass"),Path("x"),None,None,None)
    def test_cache_route(self):
        a=h.route_args(h.ROUTES[0],Path("root"),None,None,None,Path("old"))
        self.assertEqual(a[-2:],["--cache-from","old"])
    def test_mixer(self):
        self.assertEqual(m.mix_tracks(struct.pack("<hh",6000,-6000),struct.pack("<hh",600,-600)),struct.pack("<hh",6600,-6600))
    def test_mix_overflow(self):
        for a,b in ((23000,1000),(-23000,-1000)):
            with self.assertRaises(ValueError):m.mix_tracks(struct.pack("<h",a),struct.pack("<h",b))
    def test_mix_length(self):
        for a,b in ((b"a",b"a"),(b"aa",b"")):
            with self.assertRaises(ValueError):m.mix_tracks(a,b)
    def test_bed_activity(self):
        pcm=m.bed_pcm();self.assertEqual(len(pcm),1440000)
        for i in range(750):self.assertEqual(any(pcm[i*1920:(i+1)*1920]),i in v.active_frames())
    def test_bed_amplitude(self):
        self.assertLessEqual(max(abs(a) for a, in struct.iter_unpack("<h",m.bed_pcm())),600)
    def test_audio_qa(self):
        one=b"".join(struct.pack("<h",round(6000*math.sin(2*math.pi*400*i/24000))) for i in range(960))
        pcm=b"".join(one if i in v.active_frames() else bytes(1920) for i in range(750))
        d=v.audio_check(m.mix_tracks(pcm,m.bed_pcm()))
        self.assertEqual((d["active_frames"],d["silent_frames"]),(115,635))
    def test_audio_missing_tone(self):
        with self.assertRaises(ValueError):v.audio_check(bytes(1440000))
    def test_audio_wrong_length(self):
        with self.assertRaises(ValueError):v.audio_check(bytes(1440002))
    def test_audio_clipping(self):
        with self.assertRaises(ValueError):v.audio_check(struct.pack("<h",32767)*720000)
    def test_wav_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"a.wav";pcm=bytes(1920);m.write_pcm(path,pcm);self.assertEqual(v.read_wav(path,960),pcm)
            with self.assertRaises(FileExistsError):m.write_pcm(path,pcm)
            with self.assertRaises(ValueError):v.read_wav(path,959)
    def test_emoji(self):
        d=m.emoji_status({"missing_production":["U+2764","U+FE0F"]})
        self.assertEqual(d["required"],"❤️");self.assertFalse(d["base_heart_covered"]);self.assertFalse(d["render_authorized"])
    def test_emoji_cmap_not_authorization(self):
        d=m.emoji_status({"missing_production":[]});self.assertTrue(d["base_heart_covered"]);self.assertFalse(d["variation_sequence_verified"]);self.assertFalse(d["render_authorized"])
    def test_scene_args(self):
        shots=[(x,Path(x["fixture"]+".mp4"),None) for x in h.timeline()]
        a=m.scene_args("ffmpeg",h.scenes()[0],shots,Path("scene.mp4"));self.assertIn("concat=n=2:v=1:a=0[v]",a[a.index("-filter_complex")+1]);self.assertIn("-an",a);self.assertEqual(a[a.index("-qp")+1],"0")
    def test_bad_scene(self):
        with self.assertRaises(ValueError):m.scene_args("ffmpeg",{},[],Path("out"))
    def test_final_args(self):
        a=m.final_args("ffmpeg",[Path(str(i)) for i in range(4)],Path("out"))
        self.assertEqual(a[a.index("-t")+1],"30");self.assertIn("aac",a);self.assertIn("4:a:0",a)
        with self.assertRaises(ValueError):m.final_args("ffmpeg",[],Path("out"))
    def probe(self):
        return {"streams":[{"codec_type":"video","codec_name":"h264","width":1080,"height":1920,"pix_fmt":"yuv420p","avg_frame_rate":"25/1","nb_read_frames":"750","sample_aspect_ratio":"1:1","start_time":"0","duration":"30"},{"codec_type":"audio","codec_name":"aac","sample_rate":"24000","channels":1,"start_time":"0","duration":"30"}],"format":{"duration":"30"}}
    def test_probe_valid(self):v.check_probe(self.probe())
    def test_probe_mutations(self):
        for k,val in (("width",720),("nb_read_frames","749"),("avg_frame_rate","30/1"),("sample_aspect_ratio","2:1"),("duration","29.9")):
            d=self.probe();d["streams"][0][k]=val
            with self.assertRaises(ValueError):v.check_probe(d)
    def test_audio_probe_mutations(self):
        for k,val in (("channels",2),("sample_rate","48000"),("duration","29.9"),("start_time",".04")):
            d=self.probe();d["streams"][1][k]=val
            with self.assertRaises(ValueError):v.check_probe(d)
    def test_containment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();self.assertEqual(r.within(root,"a"),root/"a")
            with self.assertRaises(ValueError):r.within(root,"../outside")
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();old=root/"run-old";old.mkdir()
            (old/"checkpoint-0001.json").write_text(json.dumps({"mode":r.MODE,"status":"incomplete","render_authorized":False}))
            (old/"checkpoint-0002.json").write_text("{")
            self.assertTrue(r.previous(root,old,False).endswith("checkpoint-0001.json"))
            (old/"qualification-report.json").write_text("{}")
            with self.assertRaises(ValueError):r.previous(root,old,False)
    def test_cache_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();old=root/"run-old";old.mkdir()
            d={"mode":r.MODE,"status":r.PASS,"render_authorized":False};f=old/"qualification-report.json";f.write_text(json.dumps(d))
            self.assertEqual(r.previous(root,old,True),(old,d))
            d["render_authorized"]=True;f.write_text(json.dumps(d))
            with self.assertRaises(ValueError):r.previous(root,old,True)
    def test_conflicting_modes(self):
        with self.assertRaises(ValueError):r.run(Path("x"),None,None,None,"cache","restart")
    def test_disk_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):r.execute(["not-a-command"],{},lambda:False,Path(tmp))
    def test_route_report_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();folder=root/"run-test";folder.mkdir();route=h.ROUTES[0];f=folder/route[4]
            d={"status":route[5],"encoder":"libx264","render_authorized":False,"results":[{"status":"pass"}]*6};f.write_text(json.dumps(d))
            self.assertEqual(r.route_report(json.dumps({"report":str(f)}),root,route),(f,d))
            d["render_authorized"]=True;f.write_text(json.dumps(d))
            with self.assertRaises(ValueError):r.route_report(json.dumps({"report":str(f)}),root,route)
    def test_readiness_preserves_block(self):
        base={"tasks":[{"technique":k,"blockers":["source"],"state":"blocked","render_authorized":False} for k in h.COUNTS],"blocked":460,"render_ready":0,"render_authorized":False}
        with patch.object(h.p,"load",return_value={}),patch.object(h.p,"inventory",return_value=copy.deepcopy(base)):
            d=h.readiness(Path("m"),Path("q"))
        self.assertEqual(d["blocked"],460);self.assertFalse(d["render_authorized"]);self.assertIsNone(d["production_eta_seconds"])
        self.assertTrue(all(x["state"]=="blocked" and x["blockers"][0]=="source" and len(x["blockers"])>1 for x in d["tasks"]))
if __name__=="__main__":unittest.main()
