"""Regression for planning only; no models, network, or media generation."""
import copy,sys,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"production/Phase-4.I"))
import blocker_plan as b
import validate_blocker_plan as v
from collections import Counter
class BlockerTests(unittest.TestCase):
    def setUp(self):
        self.research=b.p.load(b.HERE/"research-registry.json")
    def test_research_valid(self):v.check_research(self.research)
    def test_candidate_count(self):self.assertEqual(len(self.research["candidates"]),13)
    def test_candidate_authorization(self):
        for key in ("commercial_clearance","runtime_qualified","download_authorized","render_authorized"):
            d=copy.deepcopy(self.research);d["candidates"][0][key]=True
            with self.assertRaises(ValueError):v.check_research(d)
    def test_unmeasured_evidence(self):
        for key in ("pinned_revision","download_bytes","peak_ram_bytes","peak_vram_bytes","benchmark_seconds"):
            d=copy.deepcopy(self.research);d["candidates"][0][key]=1
            with self.assertRaises(ValueError):v.check_research(d)
    def test_restricted_models(self):
        for key in ("ltx09","wav2lip"):
            d=copy.deepcopy(self.research);next(x for x in d["candidates"] if x["id"]==key)["decision"]="priority_research"
            with self.assertRaises(ValueError):v.check_research(d)
    def test_duplicate_candidate(self):
        d=copy.deepcopy(self.research);d["candidates"][1]["id"]=d["candidates"][0]["id"]
        with self.assertRaises(ValueError):v.check_research(d)
    def test_policy(self):
        self.assertEqual(self.research["authorization"],b.POLICY)
        for key in b.POLICY:
            if key.endswith("authorized"):
                d=copy.deepcopy(self.research);d["authorization"][key]=True
                with self.assertRaises(ValueError):v.check_research(d)
    def test_hardware(self):
        for k,val in (("cuda",True),("vram_gib",[24]),("backend","CUDA"),("batch_size",2),("parallel_tasks",2)):
            d=copy.deepcopy(self.research);d["hardware"][k]=val
            with self.assertRaises(ValueError):v.check_research(d)
    def test_disk_budget(self):
        d=copy.deepcopy(self.research);d["hardware"]["disk_budget_gib"]["image"]+=1
        with self.assertRaises(ValueError):v.check_research(d)
    def test_cost_gate(self):
        d=copy.deepcopy(self.research);d["hardware"]["new_service_cost_vnd"]=1
        with self.assertRaises(ValueError):v.check_research(d)
    def test_emoji_gate(self):
        for key,val in (("required","?"),("codepoints",["U+2764"]),("asset_sha256","fake"),("visual_qualified",True),("render_authorized",True)):
            d=copy.deepcopy(self.research);d["typography"][key]=val
            with self.assertRaises(ValueError):v.check_research(d)
    def test_title_timing(self):
        d=copy.deepcopy(self.research);d["typography"]["end"]=181
        with self.assertRaises(ValueError):v.check_research(d)
    def test_pilot_count(self):self.assertEqual(len(b.PILOT),8)
    def test_pilot_coverage(self):
        self.assertEqual(b.PILOT[0][1],0);self.assertEqual(b.PILOT[-1][2],30)
        self.assertEqual(sum((z-y)*25 for _,y,z,_ in b.PILOT),750)
        for a,c in zip(b.PILOT,b.PILOT[1:]):self.assertEqual(a[2],c[1])
    def test_pilot_technique(self):self.assertEqual(Counter(x[3] for x in b.PILOT),{"motion_2_5d":3,"image_to_video":3,"lip_sync":2})
    def test_output_path(self):
        self.assertEqual(b.safe_out(b.ROOT/"phase4i-local"),b.ROOT/"phase4i-local")
        self.assertEqual(b.safe_out(b.ROOT/"phase4i-ci"),b.ROOT/"phase4i-ci")
        for x in (b.ROOT,b.ROOT/"production",b.ROOT/"phase3i-local"):
            with self.assertRaises(ValueError):b.safe_out(x)
    def fixture_lines(self):return [{"audio":[{"line_id":str(i),"sha256":None} for i in range(169)]}]
    def test_fixture_audio(self):self.assertEqual(b.audio_check(self.fixture_lines(),"synthetic_fixture",None),0)
    def test_fixture_audio_reject_real(self):
        with self.assertRaises(ValueError):b.audio_check(self.fixture_lines(),"synthetic_fixture",Path("final-audio"))
    def test_fixture_audio_reject_hash(self):
        rows=self.fixture_lines();rows[0]["audio"][0]["sha256"]="0"*64
        with self.assertRaises(ValueError):b.audio_check(rows,"synthetic_fixture",None)
    def test_duplicate_audio(self):
        rows=self.fixture_lines();rows[0]["audio"][0]["line_id"]="1"
        with self.assertRaises(ValueError):b.audio_check(rows,"synthetic_fixture",None)
    def test_measured_requires_root(self):
        with self.assertRaises(ValueError):b.audio_check(self.fixture_lines(),"measured_local",None)
    def test_measured_reject_wrong_root(self):
        with self.assertRaises(ValueError):b.audio_check(self.fixture_lines(),"measured_local",Path("wrong"))
    def test_measured_audio_verifier_failure(self):
        import subprocess
        with patch.object(b.subprocess,"run",side_effect=subprocess.CalledProcessError(1,["verify"])):
            with self.assertRaises(subprocess.CalledProcessError):b.audio_check(self.fixture_lines(),"measured_local",Path("final-audio"))
    def test_report_names(self):self.assertEqual(len(v.NAMES),10)
    def test_protocols(self):
        d=b.p.load(b.HERE/"qualification-protocols.json")
        self.assertIs(d["execution_authorized"],False);self.assertEqual(d["image"]["qualification_shots"],12)
        self.assertEqual(d["lip"]["samples"],12);self.assertEqual(d["pilot"]["frames"],750);self.assertIs(d["pilot"]["authorized"],False)
    def test_blocker_coverage(self):
        self.assertEqual(set(b.EXTRA),set(b.p.COUNTS))
        for k in ("motion_2_5d","image_to_video","lip_sync"):self.assertIn("approved_shot_image_missing",b.EXTRA[k])
    def test_research_source(self):
        d=copy.deepcopy(self.research);d["candidates"][0]["source"]=""
        with self.assertRaises(ValueError):v.check_research(d)
    def test_ram_ceiling(self):
        d=copy.deepcopy(self.research);d["hardware"]["proposed_ram_ceiling_gib"]=32
        with self.assertRaises(ValueError):v.check_research(d)
    def test_fixture_integration_if_available(self):
        # CI generates real source-derived fixtures after discovery; separate workflow
        # runs the full planner and independent validator unconditionally.
        root=b.ROOT/"phase3i-ci"
        if not (root/"shot-production-manifest.json").exists():return
        m=b.p.load(root/"shot-production-manifest.json");q=b.p.load(root/"production-task-queue.json")
        reg=b.asset_registry();docs=b.build(m,q,reg)
        self.assertEqual(v.verify(m,q,docs,self.research,reg)["errors"],0)
        for name,field,value in (("readiness-report.json","render_ready",1),("pilot-manifest.json","frames",749),("shot-image-inventory.json","approved",1),("blocker-registry.json","blocked",459)):
            d=copy.deepcopy(docs);d[name][field]=value
            with self.assertRaises(ValueError):v.verify(m,q,d,self.research,reg)
if __name__=="__main__":unittest.main()
