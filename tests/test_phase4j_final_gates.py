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
    def test_confirmed_reference_scope(self):
        result=rights.audit(*self.docs)
        self.assertTrue(result["reference_rights"]["owner_confirmed"])
        self.assertEqual(result["reference_rights"]["asset_count"],204)
        self.assertFalse(result["reference_rights"]["independently_verified_legal_title"])
        self.assertFalse(result["commercial_clearance"])
    def test_reference_scope_cannot_expand(self):
        for key,value in (("asset_count",205),("registry_git_blob","a"*40),("independently_verified_legal_title",True)):
            docs=copy.deepcopy(self.docs)
            docs[1]["owner_reference_rights"][key]=value
            with self.assertRaises(ValueError):rights.audit(*docs)
    def test_unstructured_model_acceptance_rejected(self):
        docs=copy.deepcopy(self.docs)
        docs[1]["owner_commercial_use_acceptance"]=True
        with self.assertRaises(ValueError):rights.audit(*docs)
    def test_model_acceptance_bound(self):
        result=rights.audit(*self.docs)
        self.assertTrue(result["model_acceptance"]["owner_accepted"])
        self.assertFalse(result["model_acceptance"]["checkpoint_download_verified"])
        self.assertFalse(result["model_download_authorized"])
        for key,value in (("checkpoint_sha256","0"*64),("license_sha256","0"*64),("original_publisher_authenticated",True),("license_conditions_accepted",False)):
            docs=copy.deepcopy(self.docs)
            docs[1]["owner_commercial_use_acceptance"][key]=value
            with self.assertRaises(ValueError):rights.audit(*docs)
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

class FrontendMetadataTests(unittest.TestCase):
    def report(self):
        import urllib.parse
        import collect_frontend_rights as c
        rows=[]
        for name,version,integrity in c.packages():
            rows.append({"package":name,"version":version,"lock_integrity":integrity,"metadata_url":"https://registry.npmjs.org/"+urllib.parse.quote(name,safe="")+"/"+version,"license_reviewed":False,"metadata_match":False,"status":"unresolved"})
        return {"scope":"exact_frontend_metadata_and_source_license_text_only","packages":rows,"package_count":36,"metadata_matches":0,"source_license_count":0,"npm_tarballs_downloaded":0,"packages_installed":0,"commercial_clearance":False,"installation_authorized":False,"inference_authorized":False,"render_authorized":False,"blocked":460}
    def one_source(self):
        import json
        import collect_frontend_rights as c
        d=self.report();r=d["packages"][0];rev="a"*40
        meta={"name":r["package"],"version":r["version"],"dist":{"integrity":r["lock_integrity"]},"license":"MIT","repository":{"url":"https://github.com/example/repo.git"},"gitHead":rev}
        r.update(status="source_license_found",metadata_match=True,metadata=c.pack(json.dumps(meta).encode()),declared_license="MIT",source_license={"repo":"example/repo","revision":rev,"path":"LICENSE","url":"https://raw.githubusercontent.com/example/repo/"+rev+"/LICENSE",**c.pack(b"synthetic license")})
        d.update(metadata_matches=1,source_license_count=1)
        return d
    def test_missing_metadata_is_not_clearance(self):
        import collect_frontend_rights as c
        r=c.verify_report(self.report())
        self.assertEqual(len(r["unresolved"]),36)
        self.assertFalse(r["commercial_clearance"])
    def test_valid_synthetic_source(self):
        import collect_frontend_rights as c
        r=c.verify_report(self.one_source())
        self.assertEqual(r["source_license_count"],1)
        self.assertFalse(r["source_authenticity_verified"])
    def test_tampered_source(self):
        import collect_frontend_rights as c
        d=self.one_source();d["packages"][0]["source_license"]["base64"]="YQ=="
        with self.assertRaises(ValueError):c.verify_report(d)
    def test_unpinned_source_location(self):
        import collect_frontend_rights as c
        d=self.one_source();d["packages"][0]["source_license"]["path"]="README.md"
        with self.assertRaises(ValueError):c.verify_report(d)
    def test_tampered_manifest(self):
        import collect_frontend_rights as c
        d=self.one_source();d["packages"][0]["metadata"]["sha256"]="0"*64
        with self.assertRaises(ValueError):c.verify_report(d)
    def test_duplicate(self):
        import collect_frontend_rights as c
        d=self.report();d["packages"][1]=d["packages"][0]
        with self.assertRaises(ValueError):c.verify_report(d)
    def test_summary_tampering(self):
        import collect_frontend_rights as c
        d=self.report();d["metadata_matches"]=36
        with self.assertRaises(ValueError):c.verify_report(d)
    def test_scope_escalation(self):
        import collect_frontend_rights as c
        d=self.report();d["commercial_clearance"]=True
        with self.assertRaises(ValueError):c.verify_report(d)


class FrontendArtifactTests(unittest.TestCase):
    def fixture(self, extra=None):
        import io, json, tarfile, base64
        b=io.BytesIO()
        with tarfile.open(fileobj=b,mode="w:gz") as t:
            files={"package/package.json":json.dumps({"name":"demo","version":"1.0.0","license":"MIT"}).encode(),"package/LICENSE":b"synthetic license"}
            files.update(extra or {})
            for name,data in files.items():
                m=tarfile.TarInfo(name);m.size=len(data);t.addfile(m,io.BytesIO(data))
        raw=b.getvalue()
        return raw,"sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode()
    def test_artifact_notice(self):
        import audit_frontend_artifacts as a
        b,h=self.fixture({"package/ThirdPartyNotices.txt":b"notice"})
        r=a.inspect(b,"demo","1.0.0",h)
        self.assertEqual(len(r["notices"]),2)
    def test_artifact_notice_text_variant(self):
        import audit_frontend_artifacts as a
        b,h=self.fixture({"package/ThirdPartyNoticeText.txt":b"third party notice"})
        r=a.inspect(b,"demo","1.0.0",h)
        self.assertEqual({n["path"] for n in r["notices"]},{"package/LICENSE","package/ThirdPartyNoticeText.txt"})
    def test_recorded_owner_root_notice_coverage(self):
        import collect_frontend_rights as c
        import base64
        d=p.load(p.HERE/"FRONTEND-ARTIFACT-ACCEPTANCE.json")
        names=[k for group in d["root_notices"] for k in group["packages"]]
        self.assertEqual(sorted(names),sorted(n+"@"+v for n,v,_ in c.packages()))
        self.assertEqual(len(d["root_notices"]),19)
        self.assertEqual(d["owner_report"]["notice_bytes_hash_verified"],36)
        self.assertFalse(d["owner_report"]["archive_hash_recomputed_by_reviewer"])
        for row in [d["supplementary_pinned_source_notice"],*d["supplementary_babel_source"]]:
            b=base64.b64decode(row["base64"],validate=True)
            blob=hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
            self.assertEqual(blob,row["git_blob"])
            self.assertFalse(row["actual_npm_notice_match_verified"])
        for k in ("commercial_clearance","installation_authorized","inference_authorized","render_authorized"):
            self.assertFalse(d[k])
        self.assertEqual(d["blocked"],460)
    def test_artifact_tamper(self):
        import audit_frontend_artifacts as a
        b,h=self.fixture()
        with self.assertRaises(ValueError):a.inspect(b+b"x","demo","1.0.0",h)
    def test_artifact_traversal(self):
        import audit_frontend_artifacts as a
        b,h=self.fixture({"package/../escape":b"x"})
        with self.assertRaises(ValueError):a.inspect(b,"demo","1.0.0",h)
    def test_artifact_wrong_version(self):
        import audit_frontend_artifacts as a
        b,h=self.fixture()
        with self.assertRaises(ValueError):a.inspect(b,"demo","2.0.0",h)
    def test_artifact_approval_required(self):
        import audit_frontend_artifacts as a
        from unittest.mock import patch
        with patch.object(a,"APPROVAL_SHA256",None):
            with self.assertRaises(ValueError):a.approval()
    def test_artifact_approval_bound(self):
        import audit_frontend_artifacts as a
        a.approval()
    def test_artifact_approval_line_endings(self):
        import audit_frontend_artifacts as a
        from unittest.mock import patch
        raw=(p.HERE/"FRONTEND-ARTIFACT-APPROVAL.json").read_bytes().replace(b"\r\n",b"\n")
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            f=root/"FRONTEND-ARTIFACT-APPROVAL.json"
            with patch.object(p,"HERE",root):
                for data in (raw,raw.replace(b"\n",b"\r\n")):
                    f.write_bytes(data)
                    self.assertEqual(a.approval_digest(f),a.APPROVAL_SHA256)
                    a.approval()
                for data in (raw.replace(b'"download_authorized":true',b'"download_authorized":false'),raw+b" ",raw.replace(b'"package_install_authorized":false',b'"package_install_authorized":true')):
                    f.write_bytes(data)
                    with self.assertRaisesRegex(ValueError,"artifact approval binding"):
                        a.approval()
    def test_artifact_missing_license_visible(self):
        import audit_frontend_artifacts as a
        import io, json, tarfile, base64
        out=io.BytesIO()
        with tarfile.open(fileobj=out,mode="w:gz") as t:
            root=tarfile.TarInfo("package");root.type=tarfile.DIRTYPE;t.addfile(root)
            b=json.dumps({"name":"demo","version":"1.0.0","license":"MIT"}).encode()
            m=tarfile.TarInfo("package/package.json");m.size=len(b);t.addfile(m,io.BytesIO(b))
        raw=out.getvalue();h="sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode()
        self.assertFalse(a.inspect(raw,"demo","1.0.0",h)["root_license_present"])
    def test_artifact_scoped_url(self):
        import audit_frontend_artifacts as a
        self.assertEqual(a.official_url("@vue/shared","3.5.32"),"https://registry.npmjs.org/@vue/shared/-/shared-3.5.32.tgz")

if __name__=="__main__":unittest.main()
