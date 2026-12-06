import importlib.util,sys,tempfile,unittest,wave
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("ep01_pilot",ROOT/"production/Pilot/render_pilot.py")
pilot=importlib.util.module_from_spec(spec);spec.loader.exec_module(pilot)
class PilotTests(unittest.TestCase):
    def test_locked_excerpt(self):
        plan,assets=pilot.source_plan()
        self.assertEqual([s["id"] for s in plan["scenes"]],["EP01-SC06","EP01-SC07","EP01-SC08","EP01-SC09"])
        self.assertEqual([s["dialogue"]["start"] for s in plan["scenes"]],[2,11,21,31])
        self.assertEqual(len(assets),4)
        self.assertEqual(sum(s["end"]-s["start"] for s in plan["scenes"]),40)
        self.assertEqual(plan["production_blocked"],460)
        self.assertFalse(plan["production_render_authorized"])
    def test_original_score_and_voice_timing_fixture(self):
        # Synthetic PCM values only. No approved voice or model execution in CI.
        import array
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"mix.wav"
            peak=pilot.mix([{"start":2,"samples":array.array("h",[10000]*2400)}],p)
            self.assertLess(peak,32767)
            self.assertGreater(peak,7000)
            with wave.open(str(p),"rb") as w:
                self.assertEqual((w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes()),(1,2,24000,960000))
                w.setpos(2*24000)
                s=array.array("h",w.readframes(1))
                if sys.byteorder!="little":s.byteswap()
                self.assertGreater(s[0],7000)
if __name__=="__main__":unittest.main()
