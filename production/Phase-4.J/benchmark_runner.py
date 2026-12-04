"""Local non-film benchmark runner. No network/downloads; committed authorization required."""
import argparse, hashlib, json, os, platform, re, sys
from pathlib import Path
import prepare as p
import qualification_plan as q
import runtime_acquisition as acq
import windows_resource_guard as guard
import qualification_evidence as evidence
import model_acquisition as a3

BENCHMARK_APPROVAL_SHA256="6ab19df5d49aaea9949ec0f379532f59a9749d7535c19a7dea1040897fa32324"
MODEL=acq.MODEL_DIR/"v1-5-pruned-emaonly.safetensors"

def pinned_document(name,blob):
    raw=(p.HERE/name).read_bytes().replace(b"\r\n",b"\n")
    actual=hashlib.sha1(("blob "+str(len(raw))+"\x00").encode()+raw).hexdigest()
    p.require(actual==blob,"changed benchmark evidence "+name)
    return json.loads(raw)

def gate():
    p.require(BENCHMARK_APPROVAL_SHA256 is not None,"non-film benchmark approval not committed")
    approval=p.HERE/"BENCHMARK-APPROVAL.json"
    p.require(approval.is_file() and hashlib.sha256(approval.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==BENCHMARK_APPROVAL_SHA256,"benchmark approval binding")
    d=p.load(approval)
    b=q.benchmark_plan()
    p.require(d["scope"]=="nonfilm_cpu_benchmark_only" and d["benchmark_plan_sha256"]==q.digest(b) and d["model_sha256"]==q.MODEL and d["runtime_archive_sha256"]==q.RUNTIME and d["cli_sha256"]==q.CLI,"benchmark scope")
    p.require(d["benchmark_inference_authorized"] is True and d["offline_only"] is True and d["case_count"]==len(b["cases"])==6 and d["run_count"]==sum(x["repetitions"] for x in b["cases"])==8 and d["ram_ceiling_bytes"]==b["ram_ceiling_bytes"]==24*p.GIB and d["timeout_seconds"]==b["timeout_seconds"]==1800,"benchmark authority")
    denied=("commercial_clearance","reference_inference_authorized","production_image_generation_authorized","render_authorized","model_download_authorized","redistribution_authorized","server_execution_authorized")
    p.require(all(d[k] is False for k in denied) and d["blocked"]==460,"benchmark scope escalation")
    acq.gate()
    report=acq.rights.audit(*[p.load(p.HERE/n) for n in ("raw-rights-evidence.json","model-provenance-review.json","STATIC-DEPENDENCY-ACCEPTANCE.json")])
    p.require(report["reference_rights"]["owner_confirmed"] is True and report["model_acceptance"]["owner_accepted"] is True,"owner rights records missing")
    native=acq.rights.audit_a2_native()
    p.require(native["known_license_notices_retained"] is True,"native notice verification")
    review=pinned_document("BENCHMARK-RIGHTS-REVIEW.json",d["rights_review_git_blob"])
    p.require(review["scope"]=="internal_nonfilm_cpu_benchmark_rights_review" and review["conclusion"]=="conditional_internal_benchmark_only","benchmark rights assessment")
    p.require(all(review[k] is False for k in denied) and review["blocked"]==460,"review authority escalation")
    for name,blob in review["evidence_blobs"].items():
        pinned_document(name,blob)
    a2=pinned_document("A2-ACCEPTANCE.json",d["a2_acceptance_git_blob"])
    p.require(a2["a2_accepted"] is True and a2["verified_files"]==22 and a2["offline_owner_confirmed"] is True,"A2 measured acceptance")
    a3.verify_acceptance(pinned_document("A3-ACCEPTANCE.json",d["a3_acceptance_git_blob"]))
    return d

def require_full_rights_for_film():
    report=acq.rights.audit(*[p.load(p.HERE/n) for n in ("raw-rights-evidence.json","model-provenance-review.json","STATIC-DEPENDENCY-ACCEPTANCE.json")])
    p.require(report["commercial_clearance"] is True,"benchmark-only review does not clear film or reference inference")

def commands(model,exe,output):
    b=q.benchmark_plan();rows=[]
    for case in b["cases"]:
        for rep in range(1,case["repetitions"]+1):
            stem=case["id"]+"-"+str(rep)
            img=output/(stem+".png")
            argv=[str(exe),"--mode","img_gen","--backend","cpu","--model",str(model),"--prompt",b["prompt"],"--negative-prompt",b["negative_prompt"],"--width",str(case["width"]),"--height",str(case["height"]),"--steps",str(case["steps"]),"--threads",str(case["threads"]),"--seed",str(b["seed"]),"--rng","cpu","--sampling-method",b["sampler"],"--cfg-scale",str(b["cfg_scale"]),"--output",str(img)]
            rows.append({"case":case,"repeat":rep,"stem":stem,"argv":argv})
    return rows
def atomic_report(path,doc):
    temp=path.with_suffix(".partial")
    with temp.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(doc,f,indent=2,allow_nan=False);f.write("\n");f.flush();os.fsync(f.fileno())
    os.replace(temp,path)
def run(output,offline):
    gate()
    p.require(platform.system()=="Windows" and offline is True,"owner Windows and physical offline confirmation required")
    p.require(output.is_absolute() and output.drive.upper()=="D:" and output.parent.is_dir() and output.parent.resolve()==output.parent,"new absolute D directory")
    p.require(output.parent==Path(r"D:\Phase4J-UAT") and re.fullmatch(r"Benchmark-[A-Za-z0-9-]+",output.name),"dedicated benchmark workspace")
    preflight=p.preflight(Path(r"D:\AI-Models"))
    p.require(preflight["preflight_pass"],"fresh preflight: "+json.dumps(preflight["findings"]))
    p.verify_existing_model(MODEL);q.existing_runtime(acq.ARCHIVE,acq.TARGET)
    p.require(not output.exists(),"new benchmark output required")
    b=q.benchmark_plan()
    env=guard.offline_env(acq.TARGET,temp=Path(r"D:\AI-Models\Temp"))
    attempt=output.parent/(".phase4j-benchmark-"+BENCHMARK_APPROVAL_SHA256[:16]+".attempt.json")
    with attempt.open("x",encoding="utf-8") as f:json.dump({"scope":"one_approved_eight_run_attempt","output":str(output)},f)
    output.mkdir()
    report={"mode":"measured_local","preflight":preflight,"status":"running","plan_sha256":q.digest(b),"runtime_archive_sha256":q.RUNTIME,"cli_sha256":q.CLI,"model_sha256":q.MODEL,"offline_owner_confirmed":True,"backend":"CPU","render_authorized":False,"blocked":460,"runs":[]}
    return execute(output,env,report,commands(MODEL,acq.TARGET/"sd-cli.exe",output))

def execute(output,env,report,jobs):
    b=q.benchmark_plan()
    dest=output/"benchmark-report.json";atomic_report(dest,report)
    try:
        for job in jobs:
            fresh=p.preflight(Path(r"D:\AI-Models"))
            p.require(fresh["preflight_pass"],"preflight changed: "+json.dumps(fresh["findings"]))
            print("Benchmark "+job["stem"]+" started",file=sys.stderr,flush=True)
            q.existing_runtime(acq.ARCHIVE,acq.TARGET)
            case=job["case"];stem=job["stem"];log=output/(stem+".log");img=output/(stem+".png")
            p.require(not img.exists() and not log.exists(),"no output overwrite")
            stats=guard.guarded_run(job["argv"],acq.TARGET,env,log,b["timeout_seconds"],b["ram_ceiling_bytes"],Path(env["SYSTEMDRIVE"]+"/"),output,b["system_reserve_bytes"],b["output_reserve_bytes"])
            row={"case":case["id"],"repeat":job["repeat"],"seed":b["seed"],**{k:case[k] for k in ("width","height","steps","threads")},**stats,"log":{"path":log.name,"sha256":p.sha(log)}}
            report["runs"].append(row)
            p.require(stats["exit_code"]==0 and not stats["resource_guard_triggered"] and not stats["timed_out"],"benchmark process failed")
            row.update(evidence.benchmark_png(img,case))
            row["image"]={"path":img.name,"sha256":p.sha(img)}
            if not row["dimension_target_met"]:print("Observed dimensions "+str(row["actual_dimensions"])+" differ from requested; qualification remains failed",file=sys.stderr,flush=True)
            atomic_report(dest,report)
            print("Benchmark "+job["stem"]+" finished in "+str(round(stats["elapsed_seconds"],2))+" seconds",file=sys.stderr,flush=True)
        p.verify_existing_model(MODEL)
        summary=evidence.benchmark(report,output);report["status"]="complete";report["verification"]=summary;atomic_report(dest,report)
        return summary
    except BaseException as exc:
        report["status"]="failed";report["failure"]=str(exc)
        atomic_report(dest,report)
        raise
PARTIAL_BLOB="2425ecf496ccb7ae895ecf5e65b9c6a7958389a3"

def recover_prefix(output):
    record=pinned_document("BENCHMARK-PARTIAL-ACCEPTANCE.json",PARTIAL_BLOB)
    p.require(record["scope"]=="measured_benchmark_interruption_prefix" and record["workspace"]==output.name and record["rerun_authorized"] is False and record["benchmark_qualified"] is False and record["blocked"]==460,"interrupted scope")
    dest=output/"benchmark-report.json"
    p.require(dest.is_file() and p.sha(dest)==record["report_sha256"],"original interrupted report changed")
    report=p.load(dest)
    p.require(report["status"]=="failed" and report["failure"]=="PNG format" and len(report["runs"])==4,"unexpected interrupted report")
    jobs=commands(MODEL,acq.TARGET/"sd-cli.exe",output)
    p.require(len(jobs)==8 and [j["stem"] for j in jobs[:4]]==[r["stem"] for r in record["runs"]] and [j["stem"] for j in jobs[4:]]==record["remaining"],"approved remaining runs changed")
    names={"benchmark-report.json"}
    for row,expected,job in zip(report["runs"],record["runs"],jobs[:4]):
        stem=job["stem"];img=output/(stem+".png");log=output/(stem+".log")
        p.require(row["case"]==job["case"]["id"] and row["repeat"]==job["repeat"],"interrupted run ordering")
        for file,kind in ((img,"image"),(log,"log")):
            names.add(file.name)
            p.require(file.is_file() and not file.is_symlink() and file.resolve()==file and p.sha(file)==expected[kind+"_sha256"],"interrupted artifact changed: "+file.name)
            binding={"path":file.name,"sha256":expected[kind+"_sha256"]}
            if kind=="image" and stem=="B04-1":
                p.require("image" not in row,"unexpected original B04 image binding")
                row["image"]=binding
            else:p.require(row[kind]==binding,"interrupted artifact report binding")
        dimensions=evidence.benchmark_png(img,job["case"])
        p.require(dimensions["actual_dimensions"]==expected["actual_dimensions"],"interrupted image dimensions changed")
        row.update(dimensions)
    p.require({x.name for x in output.iterdir()}==names,"unexpected workspace files; no repeat allowed")
    evidence.benchmark(report,output,partial=True)
    return report,jobs[4:]

def resume(output,offline):
    gate()
    p.require(platform.system()=="Windows" and offline is True,"Windows and physical offline confirmation required")
    p.require(output.is_absolute() and output.parent==Path(r"D:\Phase4J-UAT") and output.resolve()==output and output.is_dir(),"exact interrupted D workspace")
    attempt=output.parent/(".phase4j-benchmark-"+BENCHMARK_APPROVAL_SHA256[:16]+".attempt.json")
    p.require(attempt.is_file() and not attempt.is_symlink() and p.load(attempt)=={"scope":"one_approved_eight_run_attempt","output":str(output)},"original approved attempt required")
    report,jobs=recover_prefix(output)
    fresh=p.preflight(Path(r"D:\AI-Models"))
    p.require(fresh["preflight_pass"],"fresh preflight: "+json.dumps(fresh["findings"]))
    p.verify_existing_model(MODEL);q.existing_runtime(acq.ARCHIVE,acq.TARGET)
    env=guard.offline_env(acq.TARGET,temp=Path(r"D:\AI-Models\Temp"))
    marker=output.parent/(".phase4j-benchmark-"+BENCHMARK_APPROVAL_SHA256[:16]+".resume.json")
    with marker.open("x",encoding="utf-8") as f:json.dump({"scope":"remaining_four_only","output":str(output),"remaining":[j["stem"] for j in jobs]},f)
    original=output/"benchmark-report.json"
    backup=output/"benchmark-interrupted.json"
    with backup.open("xb") as f:f.write(original.read_bytes())
    p.require(p.sha(backup)==pinned_document("BENCHMARK-PARTIAL-ACCEPTANCE.json",PARTIAL_BLOB)["report_sha256"],"original report preservation")
    report["interrupted_report"]={"path":backup.name,"sha256":p.sha(backup)}
    report["resume_preflight"]=fresh
    report["status"]="running"
    report.pop("failure")
    return execute(output,env,report,jobs)

def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["plan","run","resume"]);a.add_argument("--out",type=Path);a.add_argument("--offline-confirmed",action="store_true");x=a.parse_args()
    if x.mode=="plan":
        r={"scope":"argv_plan_only","commands":commands(MODEL,acq.TARGET/"sd-cli.exe",Path("BENCHMARK_OUTPUT")),"benchmark_approval_sha256":BENCHMARK_APPROVAL_SHA256,**q.DENIED}
    else:
        p.require(x.out is not None,"--out required");r=resume(x.out,x.offline_confirmed) if x.mode=="resume" else run(x.out,x.offline_confirmed)
    print(json.dumps(r,indent=2))
if __name__=="__main__":main()
