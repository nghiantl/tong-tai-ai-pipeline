"""Stage A tests: no model downloads or inference."""
import copy,json,struct,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"production/Phase-4.J"))
import prepare as p
import audit_preparation as a
import archive_audit as z
import zipfile
class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.docs=[p.load(p.HERE/n) for n in ("model-registry.json","download-policy.json","license-review.json","model-runtime.lock.json")]
    def test_registry(self):self.assertEqual(p.validate_registry(self.docs[0])["errors"],0)
    def test_audit(self):self.assertEqual(a.audit(*self.docs)["errors"],0)
    def test_authorization(self):
        for i in (1,3):
            for key in ("download_authorized","inference_authorized","render_authorized"):
                d=copy.deepcopy(self.docs);d[i][key]=True
                with self.assertRaises(ValueError):a.audit(*d)
    def test_registry_authorization(self):
        d=copy.deepcopy(self.docs);d[0]["policy"]["download_authorized"]=True
        with self.assertRaises(ValueError):a.audit(*d)
    def test_model_revision(self):
        d=copy.deepcopy(self.docs);d[0]["model"]["revision"]="main"
        with self.assertRaises(ValueError):a.audit(*d)
    def test_model_size(self):
        d=copy.deepcopy(self.docs);d[0]["model"]["size_bytes"]=1
        with self.assertRaises(ValueError):a.audit(*d)
    def test_model_hash(self):
        d=copy.deepcopy(self.docs);d[0]["model"]["sha256"]="0"*64
        with self.assertRaises(ValueError):a.audit(*d)
    def test_unpinned_url(self):
        d=copy.deepcopy(self.docs);d[1]["allowlist_candidates"][0]["url"]="https://example.org/latest"
        with self.assertRaises(ValueError):a.audit(*d)
    def test_runtime_unverified(self):
        d=copy.deepcopy(self.docs);d[3]["runtime"]["archive_sha256"]="0"*64
        with self.assertRaises(ValueError):a.audit(*d)
    def test_runtime_metadata_registry_tamper(self):
        for key,value in (("commit","a"*40),("archive_bytes",1),("asset_name","cuda.zip"),("archive_sha256","0"*64)):
            d=copy.deepcopy(self.docs);d[0]["runtime"][key]=value
            with self.assertRaises(ValueError):a.audit(*d)
    def test_runtime_metadata_policy_tamper(self):
        for key,value in (("bytes",1),("sha256","0"*64)):
            d=copy.deepcopy(self.docs);d[1]["allowlist_candidates"][1][key]=value
            with self.assertRaises(ValueError):a.audit(*d)
    def test_license_hash_binding(self):
        for i,key in ((0,"model"),(0,"runtime"),(3,"model"),(3,"runtime")):
            d=copy.deepcopy(self.docs);d[i][key]["license_sha256"]="0"*64
            with self.assertRaises(ValueError):a.audit(*d)
        for i in (0,1):
            d=copy.deepcopy(self.docs);d[2]["components"][i]["license_sha256"]=None
            with self.assertRaises(ValueError):a.audit(*d)
    def test_rights(self):
        d=copy.deepcopy(self.docs);d[2]["components"][0]["cleared"]=True
        with self.assertRaises(ValueError):a.audit(*d)
    def test_approval(self):
        d=copy.deepcopy(self.docs);d[1]["owner_approval"]={"approved":True}
        with self.assertRaises(ValueError):a.audit(*d)
    def test_preflight_pass(self):self.assertEqual(p.findings(3*p.GIB,40*p.GIB,28*p.GIB,8*p.GIB,True),[])
    def test_preflight_disk(self):self.assertIn("output_disk_with_download_reserve_low_or_unknown",p.findings(3*p.GIB,39*p.GIB,28*p.GIB,8*p.GIB,True))
    def test_preflight_unknown(self):self.assertEqual(len(p.findings(None,None,None,None,None)),5)
    def test_preflight_avx2(self):self.assertIn("avx2_unconfirmed",p.findings(3*p.GIB,40*p.GIB,28*p.GIB,8*p.GIB,False))
    def test_sha(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"data";f.write_bytes(b"abc")
            self.assertEqual(p.sha(f),"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
    def tensor(self,header,data):
        raw=json.dumps(header).encode();return struct.pack("<Q",len(raw))+raw+data
    def test_tensor_valid(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"sample";f.write_bytes(self.tensor({"x":{"dtype":"F32","shape":[1],"data_offsets":[0,4]}},b"1234"))
            self.assertEqual(p.inspect_safetensors(f),1)
    def test_tensor_invalid(self):
        for h,d in [({"x":{"dtype":"F32","shape":[2],"data_offsets":[0,4]}},b"1234"),({"x":{"dtype":"F32","shape":[1],"data_offsets":[1,5]}},b"12345"),({},b"")]:
            with tempfile.TemporaryDirectory() as t:
                f=Path(t)/"sample";f.write_bytes(self.tensor(h,d))
                with self.assertRaises(ValueError):p.inspect_safetensors(f)
    def test_existing_model_wrong_size(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"v1-5-pruned-emaonly.safetensors";f.write_bytes(b"not a model")
            with self.assertRaises(ValueError):p.verify_existing_model(f)
    def test_sample_ids(self):self.assertEqual(len(set(a.SAMPLES)),12)
    def test_fixture_if_present(self):
        f=p.ROOT/"phase4i-ci"
        if not f.exists():self.skipTest("source-derived fixture generated later in CI")
        self.assertEqual(a.sample_audit(f)["samples"],12)
    def test_pinned_archive_rejects_wrong_length(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"sd-master-95bb623-bin-win-cpu-x64.zip"
            with zipfile.ZipFile(f,"w") as w:w.writestr("ggml.txt","fixture")
            with self.assertRaises(ValueError):z.verify_pinned_runtime(f)
    def test_pinned_archive_rejects_wrong_name(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"cuda.zip"
            f.write_bytes(b"fixture")
            with self.assertRaises(ValueError):z.verify_pinned_runtime(f)
    def test_archive_valid(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"fixture.zip"
            with zipfile.ZipFile(f,"w") as w:w.writestr("bin/example.txt","fixture")
            r=z.inspect(f);self.assertTrue(r["structural_audit_pass"]);self.assertFalse(r["publisher_digest_verified"]);self.assertFalse(r["inference_authorized"])
    def test_archive_unsafe_path(self):
        for name in ("../bad","/absolute","C:/bad","a/CON.txt","a/file."):
            with tempfile.TemporaryDirectory() as t:
                f=Path(t)/"fixture.zip"
                with zipfile.ZipFile(f,"w") as w:w.writestr(name,"fixture")
                with self.assertRaises(ValueError):z.inspect(f)
    def test_archive_case_collision(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"fixture.zip"
            with zipfile.ZipFile(f,"w") as w:w.writestr("A.txt","a");w.writestr("a.txt","b")
            with self.assertRaises(ValueError):z.inspect(f)
    def test_archive_symlink(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"fixture.zip";i=zipfile.ZipInfo("link");i.create_system=3;i.external_attr=0o120777<<16
            with zipfile.ZipFile(f,"w") as w:w.writestr(i,"target")
            with self.assertRaises(ValueError):z.inspect(f)
if __name__=="__main__":unittest.main()
