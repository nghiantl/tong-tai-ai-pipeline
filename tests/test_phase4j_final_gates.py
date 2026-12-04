import copy, hashlib, sys, unittest, tempfile, struct, zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"production/Phase-4.J"))
import prepare as p
import commercial_rights_gate as rights
import qualification_plan as q

class FinalRightsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs=[p.load(p.HERE/n) for n in ("raw-rights-evidence.json","model-provenance-review.json","STATIC-DEPENDENCY-ACCEPTANCE.json")]
    def test_exact_raw(self):
        self.assertEqual(len(rights.verify_raw(self.docs[0])),14)
    def test_review_denies(self):
        r=rights.audit(*self.docs)
        self.assertEqual(r["raw_verified"],14)
        self.assertFalse(r["commercial_clearance"])
        self.assertFalse(r["installation_authorized"])
        self.assertFalse(r["inference_authorized"])
        self.assertEqual(r["blocked"],460)
        self.assertGreater(r["frontend"]["count"],4)
    def test_missing_evidence(self):
        d=copy.deepcopy(self.docs[0]);d["files"].pop()
        with self.assertRaises(ValueError):rights.verify_raw(d)
    def test_duplicate_evidence(self):
        d=copy.deepcopy(self.docs[0]);d["files"].append(d["files"][0])
        with self.assertRaises(ValueError):rights.verify_raw(d)
    def test_tampered_bytes(self):
        d=copy.deepcopy(self.docs[0]);d["files"][0]["base64"]="YQ=="
        with self.assertRaises(ValueError):rights.verify_raw(d)
    def test_tampered_hash(self):
        d=copy.deepcopy(self.docs[0]);d["files"][0]["sha256"]="0"*64
        with self.assertRaises(ValueError):rights.verify_raw(d)
    def test_owner_approval_not_inferred(self):
        d=copy.deepcopy(self.docs);d[1]["owner_reference_rights"]=True
        with self.assertRaises(ValueError):rights.audit(*d)
    def test_origin_not_authenticated(self):
        d=copy.deepcopy(self.docs);d[1]["model"]["original_publisher_authenticated"]=True
        with self.assertRaises(ValueError):rights.audit(*d)
    def test_static_load_not_proven(self):
        d=copy.deepcopy(self.docs);d[2]["windows_prerequisites"]["actual_load_test"]=True
        with self.assertRaises(ValueError):rights.audit(*d)
    def test_flags(self):
        d=copy.deepcopy(self.docs);d[2]["inference_authorized"]=True
        with self.assertRaises(ValueError):rights.audit(*d)
    def test_benchmark_matrix(self):
        b=q.benchmark_plan()
        self.assertEqual(len(b["cases"]),6)
        self.assertEqual(sum(x["repetitions"] for x in b["cases"]),8)
        self.assertEqual(b["parallel"],1)
        self.assertEqual(b["ram_ceiling_bytes"],24*1024**3)
        self.assertFalse(b["inference_authorized"])
    def test_qa_score(self):
        r=q.review_score(dict(q.QA),[])
        self.assertEqual(r["score"],100)
        self.assertTrue(r["visual_threshold_met"])
        self.assertFalse(r["owner_approved"])
    def test_critical_defect(self):
        self.assertFalse(q.review_score(dict(q.QA),["identity mismatch"])["visual_threshold_met"])
    def test_identity_threshold(self):
        s=dict(q.QA);s["identity"]=22
        self.assertFalse(q.review_score(s,[])["visual_threshold_met"])
    def test_score_range(self):
        s=dict(q.QA);s["identity"]=26
        with self.assertRaises(ValueError):q.review_score(s,[])
    def test_manifest_tamper(self):
        with self.assertRaises(ValueError):q.plan({"shots":[]},Path("."))
    def test_existing_runtime_required(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):q.existing_runtime(Path(t)/"missing.zip",Path(t))
    def test_bad_png(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"x.png";f.write_bytes(b"invalid")
            with self.assertRaises(ValueError):q.png_dimensions(f)
    def test_fixture_if_present(self):
        m=p.ROOT/"phase3i-ci"/"shot-production-manifest.json"
        a=p.ROOT/"phase4i-ci"
        if not (m.is_file() and a.is_dir()):
            self.skipTest("source-derived fixture generated later in CI")
        r=q.plan(p.load(m),a,True)
        self.assertEqual(len(r["jobs"]),12)
        self.assertEqual(r["approved"],0)
        self.assertFalse(r["image_generation_authorized"])
if __name__=="__main__":unittest.main()
