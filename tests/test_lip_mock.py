import sys,unittest,tempfile,json,struct,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"production/Phase-4.F"
sys.path.insert(0,str(ROOT))
import lip_plan as p
import lip_adapter as a
import render_lip as r
import verify_lip as v
def fixture_media(c):
    closed=(bytes((255,0,0))*1440+bytes(5760*3))
    opened=bytes((255,0,0))*7200
    return b"".join(opened if p.active(c,i) else closed for i in range(c["frames"])),p.pcm(c)
class LipTests(unittest.TestCase):
    def test_suite(self):
        self.assertEqual(len(p.suite()),6)
        self.assertEqual(sum(c["frames"] for c in p.suite()),400)
        self.assertEqual(sum(sum(b-a for a,b in c["active"]) for c in p.suite()),180)
    def test_invalid_fixture(self):
        with self.assertRaises(ValueError):p.validate(dict(p.suite()[0],image="film.jpg"))
    def test_real_adapter_rejected(self):
        with self.assertRaises(ValueError):a.select("wav2lip")
    def test_bad_encoder(self):
        with self.assertRaises(ValueError):a.MockAdapter().command("ffmpeg",p.suite()[0],"tone.wav","unknown","x.mp4")
    def test_command(self):
        for c in p.suite():
            cmd=a.MockAdapter().command("ffmpeg",c,"tone.wav","libx264","x.mp4")
            self.assertIn("-n",cmd);self.assertEqual(cmd[cmd.index("-frames:v")+1],str(c["frames"]))
            self.assertIn("aac",cmd);self.assertIn("drawbox",cmd[cmd.index("-vf")+1])
    def test_pcm(self):
        for c in p.suite():
            raw=p.pcm(c);self.assertEqual(len(raw),c["frames"]*1920)
            self.assertEqual(raw,p.pcm(c))
    def test_wav(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"tone.wav";c=p.suite()[0];p.write_wav(c,f);v.wav_ok(f,c)
            with self.assertRaises(FileExistsError):p.write_wav(c,f)
    def test_wav_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"tone.wav";c=p.suite()[0];p.write_wav(c,f)
            with f.open("r+b") as out:out.seek(44);out.write(b"xx")
            with self.assertRaises(ValueError):v.wav_ok(f,c)
    def test_av_all_fixtures(self):
        for c in p.suite():
            vid,pcm=fixture_media(c);x=v.compare(c,vid,pcm)
            self.assertEqual(x["frames"],c["frames"]);self.assertEqual(x["mismatches"],0)
    def test_shifted_audio(self):
        c=p.suite()[0];vid,pcm=fixture_media(c)
        with self.assertRaises(ValueError):v.compare(c,vid,bytes(1920)+pcm[:-1920])
    def test_shifted_video(self):
        c=p.suite()[0];vid,pcm=fixture_media(c)
        with self.assertRaises(ValueError):v.compare(c,vid[:21600]+vid[:-21600],pcm)
    def test_truncated_audio(self):
        c=p.suite()[0];vid,pcm=fixture_media(c)
        with self.assertRaises(ValueError):v.compare(c,vid,pcm[:-2])
    def test_truncated_video(self):
        c=p.suite()[0];vid,pcm=fixture_media(c)
        with self.assertRaises(ValueError):v.compare(c,vid[:-1],pcm)
    def test_probe(self):
        doc={"streams":[{"codec_type":"video","codec_name":"h264","width":1080,"height":1920,"pix_fmt":"yuv420p","avg_frame_rate":"25/1","nb_read_frames":"25","duration":"1","start_time":"0"},{"codec_type":"audio","codec_name":"aac","sample_rate":"24000","channels":1,"duration":"1","start_time":"0"}],"format":{"duration":"1"}}
        v.probe_ok(doc,25);doc["streams"][1]["start_time"]=".04"
        with self.assertRaises(ValueError):v.probe_ok(doc,25)
    def test_gate(self):
        x=["GNU General Public License","--enable-gpl","... color V\n... drawbox V\n... format V","V..... libx264","libx264"]
        r.gate(*x);x[1]="--enable-nonfree"
        with self.assertRaises(ValueError):r.gate(*x)
    def test_cache(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d).resolve();c=p.suite()[0];f=folder/"short.mp4";f.write_bytes(b"test")
            old=(folder,{"results":[{"config":c,"key":"key","status":"pass","filename":f.name,"bytes":4,"sha256":p.sha(f)}]})
            self.assertEqual(r.hit(old,c,"key"),f);self.assertIsNone(r.hit(old,c,"wrong"));f.write_bytes(b"fail");self.assertIsNone(r.hit(old,c,"key"))
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d).resolve();x=folder/"run-old";x.mkdir()
            (x/"checkpoint-000.json").write_text(json.dumps({"mode":r.MODE,"status":"incomplete","render_authorized":False}))
            (x/"checkpoint-001.json").write_text("{")
            self.assertEqual(r.prior(folder,x,False)["checkpoint"],"checkpoint-000.json")
            (x/"lip-report.json").write_text("{}")
            with self.assertRaises(ValueError):r.prior(folder,x,False)
    def test_output_safety(self):
        with self.assertRaises(ValueError):r.safe_root(p.ROOT/"production")
    def test_conflicting_modes(self):
        with self.assertRaises(ValueError):r.run(p.ROOT,cache_from="x",restart_from="y")
    def test_registry(self):
        d=p.load(ROOT/"model-registry.json");self.assertIsNone(d["selected"]);self.assertEqual(len(d["candidates"]),3)
        self.assertTrue(all(not c["runtime_qualified"] and not c["render_authorized"] for c in d["candidates"]))
        self.assertFalse(d["policy"]["download_authorized"]);self.assertFalse(d["policy"]["paid_services_authorized"])
    def test_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);f=root/"asset";f.write_bytes(b"fixture")
            reg=[{"id":str(i),"path":"asset","owner":"CHAR-01","role":"identity","sha256":p.sha(f)} for i in range(204)]
            voices={f"VOICE-{i:02d}":{"approved":True,"rights_confirmed":True} for i in range(1,9)}
            rows=[];k=0
            for tech,count in p.COUNTS.items():
                for i in range(count):
                    sid=f"{tech}-{i}";lip=tech=="lip_sync";audio=[]
                    if lip or (tech=="motion_2_5d" and i<99):
                        k+=1;lid=f"line-{k}";path=f"voices/output/EP01/{lid}.wav"
                        l={"line_id":lid,"shot_id":sid,"voice_id":"VOICE-01","audio_path":path,"audio_sha256":None,"audio_start":1,"audio_end":2,"activity_start_timeline":1.1,"activity_end_timeline":1.9,"alignment_method":"energy_10ms_estimate","review_required":True}
                        audio=[{"line_id":lid,"voice_id":"VOICE-01","path":path,"sha256":None,"start":1,"end":2,"lip_timing":l if lip else None,"cinematic_beats":[{"kind":"anticipation","start":0,"end":1},{"kind":"dialogue","start":1,"end":2},{"kind":"reaction","start":2,"end":3}]}]
                    row={"shot_id":sid,"episode":"EP01","technique":tech,"mode":"synthetic_fixture","status":"planned_blocked","blockers":["blocked"],"start":0,"end":3,"duration":3,"resolution":[1080,1920],"aspect_ratio":"9:16","shot":{"lip_sync":lip,"visible_cast":["CHAR-01"]},"prompt":{"shot_id":sid,"lip_sync":lip,"characters":[{"character":"CHAR-01"}]},"audio":audio,"references":[reg[0]]}
                    row["input_key"]=p.digest(row);rows.append(row)
            doc={"mode":"synthetic_fixture","shots":rows}
            result=p.plan(doc,reg,voices,root);self.assertEqual(len(result["plans"]),70);self.assertEqual(result["audio_lines"],169);self.assertEqual(result["actual_wav_hashes_checked"],0)
            f.write_bytes(b"tampered")
            with self.assertRaises(ValueError):p.plan(doc,reg,voices,root)
if __name__=="__main__":unittest.main()
