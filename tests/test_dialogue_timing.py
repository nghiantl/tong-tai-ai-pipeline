import importlib.util, unittest, tempfile, wave, struct
from pathlib import Path
p=Path(__file__).resolve().parents[1]/"production/Phase-3.H/build-dialogue-timing.py"
spec=importlib.util.spec_from_file_location("timing",p)
t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
class TimingTests(unittest.TestCase):
    def test_energy_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.wav"
            with wave.open(str(p),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000)
                w.writeframes(b"\0\0"*2400+struct.pack("<hh",3000,-3000)*9600+b"\0\0"*2400)
            a=t.analyze(p)
            self.assertEqual(a["duration"],1)
            self.assertEqual(a["activity_start"],.1)
            self.assertEqual(a["activity_end"],.9)
    def test_slot(self):
        l={"shot_id":"S","lip_sync":True,"start":2,"end":5,"slot_seconds":3}
        q={"id":"S","lip_sync":True,"start":2,"end":5}
        a={"duration":1,"activity_start":.1,"activity_end":.9}
        r=t.timing(l,q,a)
        self.assertEqual(r["audio_start"],2.5)
        self.assertEqual(r["audio_end"],3.5)
        self.assertEqual(r["post_roll"],1.5)
        with self.assertRaises(ValueError):t.timing(l,q,{**a,"duration":4})
        with self.assertRaises(ValueError):t.timing(l,{**q,"end":4},a)

    def test_cinematic_emotions_and_beats(self):
        for emotion in ("neutral","warm","happy","sad","tense","firm","cold","angry","surprised","moved"):
            l={"shot_id":"S","lip_sync":True,"start":0,"end":10,"slot_seconds":10,"delivery_emotion":emotion}
            q={"id":"S","lip_sync":True,"start":0,"end":10}
            r=t.timing(l,q,{"duration":2,"activity_start":.1,"activity_end":1.9})
            b=r["cinematic_beats"]
            self.assertEqual(b[0]["start"],0)
            self.assertEqual(b[-1]["end"],10)
            self.assertTrue(all(x["end"]>x["start"] for x in b))
            self.assertTrue(all(abs(x["end"]-y["start"])<1e-8 for x,y in zip(b,b[1:])))
            self.assertTrue(r["pacing"]["priority_review"])
    def test_no_slack(self):
        l={"shot_id":"S","lip_sync":False,"start":0,"end":2,"slot_seconds":2}
        r=t.timing(l,{"id":"S","lip_sync":False,"start":0,"end":2},{"duration":2,"activity_start":0,"activity_end":2})
        self.assertEqual(r["pre_roll"],0)
        self.assertEqual(r["post_roll"],0)
        self.assertEqual(len(r["cinematic_beats"]),1)
    def test_review_decisions(self):
        p=Path(__file__).resolve().parents[1]/"production/Phase-3.H/voice-review.py"
        spec=importlib.util.spec_from_file_location("review",p)
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        self.assertEqual(m.normalize({})["decision"],"pending")
        self.assertEqual(m.normalize(dict.fromkeys(m.FIELDS,"pass"))["decision"],"pass")
        r={"line_id":"L","audio_sha256":"abc","voice_id":"V","text":"test"}
        state={m.identity(r):m.normalize({"acting":"fail"})}
        self.assertEqual(m.queue([r],state)[0]["status"],"awaiting_owner_approval")
        self.assertEqual(m.queue([{**r,"audio_sha256":"changed"}],state),[])
        with self.assertRaises(ValueError):m.normalize({"emotion":"invalid"})

    def test_correction_selection_gate(self):
        import sys
        folder=p=Path(__file__).resolve().parents[1]/"production/Phase-3.H"
        sys.path.insert(0,str(folder))
        try:
            import correction as c
            spec=importlib.util.spec_from_file_location("finalize",folder/"finalize-correction.py")
            f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
            self.assertEqual(c.speeds(.9),[.9,.873,.85])
            self.assertEqual(c.speeds(.85),[.85,.85,.85])
            b={lid:{"sha256":"old"} for lid in c.FAIL_IDS}
            manifest=[{"line_id":lid,"candidate":"A","sha256":"new"} for lid in c.FAIL_IDS]
            s={lid:{"candidate":"A","sha256":"new","original_sha256":"old","status":"selected_pending_apply","review":dict.fromkeys(("pronunciation","acting","emotion","continuity"),"pass")} for lid in c.FAIL_IDS}
            self.assertEqual(len(f.validate_selection(b,manifest,s)),6)
            with self.assertRaises(ValueError):f.validate_selection(b,manifest,{})
            lid=next(iter(s));s[lid]["sha256"]="wrong"
            with self.assertRaises(ValueError):f.validate_selection(b,manifest,s)
        finally:sys.path.remove(str(folder))
