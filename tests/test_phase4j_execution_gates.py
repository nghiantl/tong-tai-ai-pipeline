import copy,hashlib,io,os,platform,struct,sys,tempfile,unittest,zipfile,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"production/Phase-4.J"))
import prepare as p
import commercial_rights_gate as rights
import qualification_plan as q
import qualification_evidence as ev
import runtime_acquisition as acq
import benchmark_runner as bench
import shot_candidate_runner as shots
import windows_resource_guard as guard
import final_review as review
import reference_trial_runner as reference
import collect_frontend_rights as collector
import cli_scope
import model_acquisition as a3

def png(w,h,filter_byte=0):
    # Synthetic PNG framing fixture only, not production or benchmark output.
    def chunk(t,b):return struct.pack(">I",len(b))+t+b+struct.pack(">I",zlib.crc32(t+b)&0xffffffff)
    raw=(bytes([filter_byte])+bytes(w*3))*h
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b"")
def sha(b):return hashlib.sha256(b).hexdigest()
def settings():
    return {"strategy":"cpu_sd15_txt2img","seed":1,"steps":20,"width":432,"height":768,"threads":4,"sampler":"euler","rng":"cpu","cfg_scale":7,"reference_ids":[],"reference_hashes":{},"strength":None}
def job():
    return {"source_fingerprint":"f"*64,"references":[{"id":"REF-1","sha256":"a"*64}],"prompt":{"image_prompt":"fixture","negative_prompt":"text"}}

class ExecutionGateTests(unittest.TestCase):
    def test_reference_denied(self):
        with self.assertRaises(ValueError):reference.gate({}, {})
    def test_frontend_metadata_plan(self):
        rows=collector.packages()
        self.assertEqual(len(rows),36)
        self.assertTrue(all(x[2].startswith("sha512-") for x in rows))
    def test_metadata_binary_forbidden(self):
        with self.assertRaises(ValueError):collector.get_text("https://registry.npmjs.org/package.tgz")
    def test_final_checklist_missing(self):
        with self.assertRaises(ValueError):review.checklist_audit({"requirements":[]},Path("."))
    def test_a2_scope_and_native_evidence(self):
        d=acq.gate()
        self.assertTrue(d["extraction_authorized"])
        self.assertTrue(d["cli_help_version_authorized"])
        self.assertFalse(d["commercial_clearance"])
        self.assertFalse(d["model_download_authorized"])
        self.assertFalse(d["inference_authorized"])
        self.assertEqual(rights.audit_a2_native()["native_notice_count"],6)
    def test_a2_missing_approval_denied(self):
        from unittest.mock import patch
        with patch.object(acq,"A2_APPROVAL_SHA256",None),self.assertRaises(ValueError):acq.gate()
    def test_a2_requires_offline(self):
        with self.assertRaises(ValueError):acq.smoke(False)
    def test_a2_preflight_is_stage_specific(self):
        m={"system_free_bytes":4*p.GIB,"output_free_bytes":2*p.GIB,"total_ram_bytes":16*p.GIB,"available_ram_bytes":3*p.GIB,"avx2":True,"findings":["output_disk_with_download_reserve_low_or_unknown","total_ram_low_or_unknown"],"preflight_pass":False}
        r=acq.a2_preflight_report(m,"AMD64")
        self.assertTrue(r["preflight_pass"])
        self.assertFalse(r["full_pipeline_preflight_pass"])
        self.assertFalse(r["inference_authorized"])
        self.assertTrue(p.findings(m["system_free_bytes"],m["output_free_bytes"],m["total_ram_bytes"],m["available_ram_bytes"],True))
    def test_a2_preflight_boundaries(self):
        m={**acq.A2_LIMITS,"avx2":True}
        self.assertTrue(acq.a2_preflight_report(m,"x86_64")["preflight_pass"])
        for key in acq.A2_LIMITS:
            for value in (None,acq.A2_LIMITS[key]-1):
                r=acq.a2_preflight_report({**m,key:value},"AMD64")
                self.assertFalse(r["preflight_pass"])
                self.assertEqual(r["findings"][0]["resource"],key)
        self.assertFalse(acq.a2_preflight_report({**m,"avx2":False},"AMD64")["preflight_pass"])
        self.assertFalse(acq.a2_preflight_report(m,"ARM64")["preflight_pass"])
    def test_a3_scope(self):
        d=a3.gate()
        self.assertTrue(d["download_authorized"])
        self.assertEqual(d["bytes"],4265146304)
        self.assertEqual(d["sha256"],p.MODEL_SHA)
        for key in a3.DENIED:
            self.assertEqual(d[key],a3.DENIED[key])
    def test_a3_measured_acceptance(self):
        d=p.load(p.HERE/"A3-ACCEPTANCE.json")
        self.assertTrue(a3.verify_acceptance(d)["a3_accepted"])
        for key,value in (("sha256","0"*64),("tensor_count",1),("bytes",1),("structure_verified",False)):
            bad=copy.deepcopy(d);bad["checkpoint"][key]=value
            with self.assertRaises(ValueError):a3.verify_acceptance(bad)
        bad=copy.deepcopy(d);bad["inference_authorized"]=True
        with self.assertRaises(ValueError):a3.verify_acceptance(bad)
    def test_a3_stream_integrity(self):
        data=b"synthetic checkpoint fixture"
        dest=io.BytesIO()
        self.assertEqual(a3.stream(io.BytesIO(data),dest,len(data),sha(data)),len(data))
        self.assertEqual(dest.getvalue(),data)
        for n,digest in ((len(data)-1,sha(data)),(len(data)+1,sha(data)),(len(data),"0"*64)):
            with self.assertRaises(ValueError):a3.stream(io.BytesIO(data),io.BytesIO(),n,digest)
    def test_a3_redirect_policy(self):
        self.assertEqual(a3.approved_redirect(a3.URL),a3.URL)
        self.assertEqual(a3.approved_redirect("https://cas-bridge.xethub.hf.co/file"),"https://cas-bridge.xethub.hf.co/file")
        for url in ("http://huggingface.co/file","https://huggingface.co.example.org/file","https://user@huggingface.co/file","https://huggingface.co:444/file","https://example.org/file"):
            with self.assertRaises(ValueError):a3.approved_redirect(url)
    def test_a2_inventory_lock(self):
        d=p.load(p.HERE/"CLI-SUBSET-ACCEPTANCE.json")
        rows=d["planned_files"]+d["excluded_files"]
        self.assertEqual(cli_scope.verify_accepted_inventory(rows)["planned_bytes"],49538673)
        bad=copy.deepcopy(rows);bad[0]["sha256"]="a"*64
        with self.assertRaises(ValueError):cli_scope.verify_accepted_inventory(bad)
    def test_windows_env_casing(self):
        for source in ({"SYSTEMROOT":r"C:\WINDOWS","SYSTEMDRIVE":"C:","PATH":"old"},
                       {"SystemRoot":r"C:\WINDOWS","SystemDrive":"C:","Path":"old"},
                       {"systemroot":r"C:\WINDOWS","systemdrive":"C:","path":"old"}):
            env=guard.normalize_windows_env(source)
            self.assertEqual(env["SYSTEMROOT"],r"C:\WINDOWS")
            self.assertEqual(env["SYSTEMDRIVE"],"C:")
            self.assertEqual(env["PATH"],"old")
        for bad in ({},{"SYSTEMROOT":r"C:\WINDOWS","SYSTEMDRIVE":"D:"},
                    {"SYSTEMROOT":r"C:\WINDOWS","SystemRoot":r"C:\Other","SYSTEMDRIVE":"C:"}):
            with self.assertRaises(ValueError):guard.normalize_windows_env(bad)
    def test_offline_env_normalization(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as t,patch.object(Path,"is_dir",return_value=True):
            root=Path(t)
            env=guard.offline_env(root,{"SYSTEMROOT":r"C:\WINDOWS","SYSTEMDRIVE":"C:","Path":"old","https_proxy":"old","Temp":"old"},root)
            self.assertEqual(env["SYSTEMDRIVE"],"C:")
            self.assertEqual(env["HF_HUB_OFFLINE"],"1")
            self.assertEqual(env["TRANSFORMERS_OFFLINE"],"1")
            self.assertEqual(env["TEMP"],str(root))
            self.assertEqual(env["TMP"],str(root))
            self.assertNotIn("HTTPS_PROXY",env)
            self.assertNotIn("Path",env)
            self.assertTrue(env["PATH"].startswith(str(root)+os.pathsep))
    def test_benchmark_approval_scope(self):
        d=bench.gate()
        self.assertTrue(d["benchmark_inference_authorized"])
        self.assertEqual(d["run_count"],8)
        self.assertEqual(d["ram_ceiling_bytes"],24*p.GIB)
        self.assertEqual(d["timeout_seconds"],1800)
        for k in ("commercial_clearance","reference_inference_authorized","production_image_generation_authorized","render_authorized","model_download_authorized"):
            self.assertFalse(d[k])
        with self.assertRaises(ValueError):bench.require_full_rights_for_film()
    def test_benchmark_missing_approval_denied(self):
        from unittest.mock import patch
        with patch.object(bench,"BENCHMARK_APPROVAL_SHA256",None),self.assertRaises(ValueError):bench.gate()
    def test_benchmark_evidence_binding(self):
        d=bench.gate()
        with self.assertRaises(ValueError):bench.pinned_document("A3-ACCEPTANCE.json","0"*40)
        self.assertTrue(bench.pinned_document("A3-ACCEPTANCE.json",d["a3_acceptance_git_blob"])["a3_accepted"])
    def test_benchmark_cpu_only_command_matrix(self):
        rows=bench.commands(Path("model.safetensors"),Path("sd-cli.exe"),Path("out"))
        self.assertEqual(len(rows),8)
        for row in rows:
            argv=row["argv"]
            self.assertEqual(argv[argv.index("--backend")+1],"cpu")
            self.assertEqual(argv[argv.index("--prompt")+1],q.benchmark_plan()["prompt"])
            self.assertNotIn("--init-img",argv)
            self.assertNotIn("--ref-image",argv)
    def test_shots_denied(self):
        with self.assertRaises(ValueError):shots.gate({})
    def test_readiness_denied(self):
        r=review.readiness();self.assertFalse(r["merge_ready"]);self.assertFalse(r["render_authorized"]);self.assertEqual(r["blocked"],460)
    def cli_fixture(self):
        names=["sd-cli.exe",*sorted(cli_scope.EXCLUDED),*sorted(cli_scope.NOTICES),*[f"ggml-cpu-test-{i}.dll" for i in range(17)]]
        return [{"path":n,"bytes":1,"sha256":q.CLI if n=="sd-cli.exe" else "a"*64} for n in names]
    def test_cli_scope_approved_not_execution(self):
        d=cli_scope.approval()
        self.assertTrue(d["internal_film_workflow_only"])
        for k in ("server_execution_authorized","redistribution_authorized","installation_authorized","executable_launch_authorized","model_download_authorized","inference_authorized"):
            self.assertFalse(d[k])
    def test_cli_subset(self):
        keep,excluded=cli_scope.select(self.cli_fixture())
        self.assertEqual(len(keep),22)
        self.assertEqual({r["path"] for r in excluded},cli_scope.EXCLUDED)
        self.assertEqual([r["path"] for r in keep if r["path"].endswith(".exe")],["sd-cli.exe"])
    def test_cli_subset_reject_unknown_gpu(self):
        rows=self.cli_fixture()
        for n in ("unexpected.exe","ggml-cuda.dll","sd-server-helper.dll"):
            bad=copy.deepcopy(rows);bad[-1]["path"]=n
            with self.assertRaises(ValueError):cli_scope.select(bad)
    def test_cli_subset_reject_tampered_cli(self):
        rows=self.cli_fixture();rows[0]["sha256"]="b"*64
        with self.assertRaises(ValueError):cli_scope.select(rows)
    def test_stage_exclusion(self):
        with tempfile.TemporaryDirectory() as t:
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:
                z.writestr("fixture.txt",b"abc");z.writestr("sd-server.exe",b"not an executable")
            with zipfile.ZipFile(buf) as z:
                self.assertEqual(acq.stage_members(z,[{"path":"fixture.txt","bytes":3,"sha256":sha(b"abc")}],Path(t),["sd-server.exe"]),1)
            self.assertFalse((Path(t)/"sd-server.exe").exists())
    def test_stage_fixture(self):
        with tempfile.TemporaryDirectory() as t:
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:z.writestr("fixture.txt",b"abc")
            with zipfile.ZipFile(buf) as z:
                self.assertEqual(acq.stage_members(z,[{"path":"fixture.txt","bytes":3,"sha256":sha(b"abc")}],Path(t)),1)
            self.assertEqual((Path(t)/"fixture.txt").read_bytes(),b"abc")
    def test_stage_rejects_escape(self):
        with tempfile.TemporaryDirectory() as t:
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:z.writestr("../escape.txt",b"x")
            with zipfile.ZipFile(buf) as z,self.assertRaises(ValueError):
                acq.stage_members(z,[{"path":"../escape.txt","bytes":1,"sha256":sha(b"x")}],Path(t))
    def test_stage_rejects_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t)/"fixture.txt").write_bytes(b"old")
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:z.writestr("fixture.txt",b"abc")
            with zipfile.ZipFile(buf) as z,self.assertRaises(ValueError):
                acq.stage_members(z,[{"path":"fixture.txt","bytes":3,"sha256":sha(b"abc")}],Path(t))
            self.assertEqual((Path(t)/"fixture.txt").read_bytes(),b"old")
    def test_png_payload(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"fixture.png";f.write_bytes(png(8,8))
            self.assertEqual(q.png_dimensions(f,(8,8)),(8,8))
            with self.assertRaises(ValueError):q.png_dimensions(f,(9,8))
    def test_png_bad_filter(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"fixture.png";f.write_bytes(png(8,8,5))
            with self.assertRaises(ValueError):q.png_dimensions(f,(8,8))
    def test_png_bad_crc(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"fixture.png";b=bytearray(png(8,8));b[-1]^=1;f.write_bytes(b)
            with self.assertRaises(ValueError):q.png_dimensions(f,(8,8))
    def test_commands(self):
        rows=bench.commands(Path("model.safetensors"),Path("sd-cli.exe"),Path("out"))
        self.assertEqual(len(rows),8)
        self.assertEqual(len({x["stem"] for x in rows}),8)
        for row in rows:
            a=row["argv"];self.assertEqual(a[a.index("--rng")+1],"cpu");self.assertNotIn("--init-img",a)
    def test_cache_seed(self):
        a=settings();_,k=shots.settings_for(job(),a);a["seed"]=2;_,other=shots.settings_for(job(),a)
        self.assertNotEqual(k,other)
    def test_reference_tamper(self):
        a=settings();a.update(strategy="cpu_sd15_img2img",reference_ids=["REF-1"],reference_hashes={"REF-1":"b"*64},strength=0.4)
        with self.assertRaises(ValueError):shots.settings_for(job(),a)
    def test_adapter_denied(self):
        a=settings();a["strategy"]="ip_adapter"
        with self.assertRaises(ValueError):shots.settings_for(job(),a)
    def test_file_escape(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):ev.file_bound(Path(t),{"path":"../x","sha256":"a"*64})
    def test_fixture_not_measured(self):
        with self.assertRaises(ValueError):ev.bindings({"mode":"fixture_only"})
    def test_frontend_closure(self):
        raw=rights.verify_raw(p.load(p.HERE/"raw-rights-evidence.json"));d=p.load(p.HERE/"frontend-dependency-inventory.json")
        self.assertEqual(rights.verify_frontend_closure(raw,d)["closure_count"],36)
        d["dependency_closure"].pop()
        with self.assertRaises(ValueError):rights.verify_frontend_closure(raw,d)
    def test_benchmark_rounding_not_qualification(self):
        case=q.benchmark_plan()["cases"][3]
        with tempfile.TemporaryDirectory() as t:
            im=Path(t)/"rounded.png";im.write_bytes(png(448,768))
            self.assertEqual(ev.benchmark_png(im,case),{"actual_dimensions":[448,768],"dimension_target_met":False})
            with self.assertRaises(ValueError):q.png_dimensions(im,(432,768))
            with self.assertRaises(ValueError):ev.benchmark_png(im,q.benchmark_plan()["cases"][0])
            im.write_bytes(png(464,768))
            with self.assertRaises(ValueError):ev.benchmark_png(im,case)
    def test_recovery_exact_scope(self):
        d=bench.pinned_document("BENCHMARK-PARTIAL-ACCEPTANCE.json",bench.PARTIAL_BLOB)
        self.assertEqual([r["stem"] for r in d["runs"]],["B01-1","B02-1","B03-1","B04-1"])
        self.assertEqual(d["remaining"],["B05-1","B06-1","B06-2","B06-3"])
        self.assertFalse(d["rerun_authorized"])
        self.assertFalse(d["benchmark_qualified"])
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/d["workspace"];root.mkdir()
            (root/"benchmark-report.json").write_text("{}")
            with self.assertRaises(ValueError):bench.recover_prefix(root)
    def test_benchmark_fixture_schema(self):
        # Exercise byte/coverage validator with synthetic fixtures, never evidence of model execution.
        b=q.benchmark_plan()
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);rows=[]
            for c in b["cases"]:
                for rep in range(1,c["repetitions"]+1):
                    stem=c["id"]+"-"+str(rep);im=root/(stem+".png");log=root/(stem+".log")
                    im.write_bytes(png(c["width"],c["height"]));log.write_text("synthetic fixture")
                    rows.append({"case":c["id"],"repeat":rep,**{k:c[k] for k in ("width","height","steps","threads")},"seed":b["seed"],"exit_code":0,"timed_out":False,"resource_guard_triggered":False,"elapsed_seconds":1,"peak_job_memory_bytes":1,"min_system_free_bytes":3*p.GIB,"min_output_free_bytes":30*p.GIB,"image":{"path":im.name,"sha256":p.sha(im)},"log":{"path":log.name,"sha256":p.sha(log)}})
            d={"mode":"measured_local","runtime_archive_sha256":q.RUNTIME,"cli_sha256":q.CLI,"model_sha256":q.MODEL,"offline_owner_confirmed":True,"backend":"CPU","render_authorized":False,"blocked":460,"plan_sha256":q.digest(b),"runs":rows}
            r=ev.benchmark(d,root);self.assertEqual(r["runs_verified"],8);self.assertFalse(r["inference_authorized"])
            row=d["runs"][3];im=root/row["image"]["path"];im.write_bytes(png(448,768));row["image"]["sha256"]=p.sha(im)
            with self.assertRaises(ValueError):ev.benchmark(d,root)
            row.update({"actual_dimensions":[448,768],"dimension_target_met":False,"elapsed_seconds":976.094})
            r=ev.benchmark(d,root);self.assertEqual(r["runs_verified"],8);self.assertFalse(r["dimensions_met"]);self.assertFalse(r["time_targets_met"]);self.assertFalse(r["targets_met"])
            prefix={**d,"runs":d["runs"][:4]};self.assertFalse(ev.benchmark(prefix,root,partial=True)["complete"])
            with self.assertRaises(ValueError):ev.benchmark(prefix,root)
            d["runs"].pop()
            with self.assertRaises(ValueError):ev.benchmark(d,root)
    @unittest.skipUnless(platform.system()=="Windows","Windows job object fixture only")
    def test_job_guard_fixture(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            r=guard.guarded_run([sys.executable,"-c","print('synthetic fixture')"],root,dict(os.environ),root/"fixture.log",15,512*1024**2,root,root,0,0)
            self.assertEqual(r["exit_code"],0);self.assertGreater(r["peak_job_memory_bytes"],0);self.assertFalse(r["timed_out"])
    @unittest.skipUnless(platform.system()=="Windows","Windows job object fixture only")
    def test_job_guard_timeout(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            r=guard.guarded_run([sys.executable,"-c","import time;time.sleep(10)"],root,dict(os.environ),root/"timeout.log",1,512*1024**2,root,root,0,0)
            self.assertTrue(r["timed_out"])
if __name__=="__main__":unittest.main()
