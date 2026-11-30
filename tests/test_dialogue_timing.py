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
        self.assertEqual(r["audio_start"],2.25)
        self.assertEqual(r["audio_end"],3.25)
        self.assertEqual(r["post_roll"],1.75)
        with self.assertRaises(ValueError):t.timing(l,q,{**a,"duration":4})
        with self.assertRaises(ValueError):t.timing(l,{**q,"end":4},a)
