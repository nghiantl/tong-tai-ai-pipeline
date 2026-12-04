"""A2 staged extraction and CLI smoke tooling. Locked until explicit review/approval."""
import argparse, hashlib, json, os, platform, shutil, subprocess, tempfile, zipfile
from pathlib import Path
import prepare as p
import archive_audit as a
import qualification_plan as q
import commercial_rights_gate as rights
import cli_scope

ARCHIVE=Path(r"D:\AI-Models\StableDiffusion\Downloads\Quarantine\sd-master-95bb623-bin-win-cpu-x64.zip")
TARGET=Path(r"D:\AI-Models\StableDiffusion\Runtime\master-1173-95bb623")
MODEL_DIR=Path(r"D:\AI-Models\StableDiffusion\Models")
# Owner-approved A2 only; no model acquisition or inference.
A2_APPROVAL_SHA256="3c01802b373849bf76cc84b11844c7147feaa0f9301a69bb42e7818610d80c00"
def gate():
    cli_scope.approval()
    p.require(A2_APPROVAL_SHA256 is not None,"A2 owner approval has not been committed")
    approval=p.HERE/"A2-APPROVAL.json"
    p.require(approval.is_file() and hashlib.sha256(approval.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==A2_APPROVAL_SHA256,"A2 approval binding")
    d=p.load(approval)
    p.require(d["scope"]=="A2_cpu_cli_only" and d["runtime_archive_sha256"]==q.RUNTIME and d["cli_sha256"]==q.CLI and d["blocked"]==460 and d["extraction_authorized"] is True and d["cli_help_version_authorized"] is True,"A2 scope")
    for k in ("model_download_authorized","inference_authorized","render_authorized","server_execution_authorized","redistribution_authorized","commercial_clearance"):
        p.require(d[k] is False,"A2 scope escalation")
    report=rights.audit(*[p.load(p.HERE/n) for n in ("raw-rights-evidence.json","model-provenance-review.json","STATIC-DEPENDENCY-ACCEPTANCE.json")])
    p.require(report["reference_rights"]["owner_confirmed"] and report["model_acceptance"]["owner_accepted"],"owner rights records missing")
    native=rights.audit_a2_native()
    p.require(native["scope"]=="internal_cpu_cli_install_and_help_version_only" and native["known_license_notices_retained"] is True,"A2 native notice review")
    return d
A2_LIMITS={"system_free_bytes":3*p.GIB,"output_free_bytes":p.GIB+49538673,"total_ram_bytes":4*p.GIB,"available_ram_bytes":2*p.GIB}
def a2_preflight_report(measured, machine):
    # A2 only extracts ~47 MiB and calls help/version; no checkpoint or inference.
    # Retain AVX2, x64 and conservative resource reserves. Later phases still use p.preflight.
    issues=[]
    for key,minimum in A2_LIMITS.items():
        value=measured.get(key)
        if type(value) is not int or value<minimum:
            issues.append({"resource":key,"actual":value,"minimum":minimum})
    if measured.get("avx2") is not True:
        issues.append({"resource":"avx2","actual":measured.get("avx2"),"required":True})
    if machine.lower() not in ("amd64","x86_64"):
        issues.append({"resource":"architecture","actual":machine,"required":"x64"})
    return {**measured,"mode":"A2_read_only_preflight","architecture":machine,"minimums":dict(A2_LIMITS),"full_pipeline_findings":measured.get("findings",[]),"full_pipeline_preflight_pass":measured.get("preflight_pass",False),"findings":issues,"preflight_pass":not issues,"model_download_authorized":False,"inference_authorized":False,"render_authorized":False,"blocked":460}
def a2_preflight():
    return a2_preflight_report(p.preflight(Path(r"D:\AI-Models")),platform.machine())
def require_a2_preflight():
    r=a2_preflight()
    p.require(r["preflight_pass"],"A2 hardware preflight: "+json.dumps(r["findings"],ensure_ascii=True))
    return r

def plan():
    r=p.load(p.HERE/"model-registry.json")
    return {"scope":"A2_A3_plan_only","archive":str(ARCHIVE),"target":str(TARGET),"runtime_archive_sha256":q.RUNTIME,"expected_archive_files":25,"expected_files":22,"excluded_files":sorted(cli_scope.EXCLUDED),"archive_uncompressed_bytes":51460669,"planned_bytes":49538673,"cli_sha256":q.CLI,"smoke_args":[["--help"],["--version"]],"model":{"destination":str(MODEL_DIR/r["model"]["filename"]),"url":r["model"]["candidate_url"],"bytes":r["model"]["size_bytes"],"sha256":r["model"]["sha256"]},"separate_owner_approval_required":True,"a2_approval_sha256":A2_APPROVAL_SHA256,**q.DENIED}
def stage_members(z,rows,dest,excluded=()):
    """Copy only flat, reviewed members to a newly created destination; no launch."""
    expected={x["path"]:x for x in rows}
    p.require(len(expected)==len(rows)>0 and all(Path(n).name==n and n not in (".","..") and "/" not in n and "\\" not in n and ":" not in n for n in expected),"flat reviewed inventory required")
    p.require(set(x.filename for x in z.infolist() if not x.is_dir())==set(expected)|set(excluded) and not set(expected)&set(excluded),"ZIP membership changed")
    p.require(dest.is_dir() and not dest.is_symlink() and not any(dest.iterdir()),"new empty stage required")
    for name,row in expected.items():
        h=hashlib.sha256();count=0
        with z.open(name) as src,(dest/name).open("xb") as out:
            for chunk in iter(lambda:src.read(1024*1024),b""):
                count+=len(chunk);p.require(count<=row["bytes"],"entry expanded beyond expected bytes")
                h.update(chunk);out.write(chunk)
        p.require(count==row["bytes"] and h.hexdigest()==row["sha256"],"staged member hash")
    return len(expected)
def install():
    gate()
    p.require(platform.system()=="Windows","owner Windows only")
    p.require(ARCHIVE.resolve()==ARCHIVE and TARGET.parent.resolve()==TARGET.parent,"resolved paths must be exact")
    preflight=require_a2_preflight()
    report=a.verify_pinned_runtime(ARCHIVE)
    p.require(len(report["files"])==25 and report["uncompressed_bytes"]==51460669,"exact archive inventory")
    subset=cli_scope.plan(ARCHIVE)
    keep=subset["planned_files"];excluded=[r["path"] for r in subset["excluded_files"]]
    TARGET.parent.mkdir(parents=True,exist_ok=True)
    lock=TARGET.parent/".phase4j-a2.lock"
    handle=lock.open("x")
    try:
        p.require(not TARGET.exists(),"never overwrite existing installation")
        stage=Path(tempfile.mkdtemp(prefix=".a2-stage-",dir=TARGET.parent))
        with zipfile.ZipFile(ARCHIVE) as z:stage_members(z,keep,stage,excluded)
        p.require(p.sha(ARCHIVE)==q.RUNTIME,"archive changed")
        q.existing_runtime(ARCHIVE,stage)
        p.require(not TARGET.exists(),"installation collision")
        stage.rename(TARGET)
        return {**q.existing_runtime(ARCHIVE,TARGET),"scope":"A2_cli_install","preflight":preflight}
    finally:handle.close();lock.unlink()
def smoke(offline_confirmed):
    gate()
    p.require(platform.system()=="Windows" and offline_confirmed is True,"disconnect network and explicitly confirm offline")
    preflight=require_a2_preflight()
    result=q.existing_runtime(ARCHIVE,TARGET)
    exe=TARGET/"sd-cli.exe"
    env=dict(os.environ);env["PATH"]=str(TARGET)+os.pathsep+str(Path(os.environ["SystemRoot"])/"System32")
    env["HF_HUB_OFFLINE"]="1";env["TRANSFORMERS_OFFLINE"]="1"
    for key in list(env):
        if key.lower().endswith("_proxy"):env.pop(key)
    runs=[]
    for flag in ("--help","--version"):
        proc=subprocess.run([str(exe),flag],cwd=TARGET,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60,check=False,shell=False)
        p.require(proc.returncode==0 and 0<len(proc.stdout)<=1024*1024,"CLI smoke failed")
        runs.append({"arg":flag,"exit_code":proc.returncode,"output":proc.stdout.decode("utf-8",errors="replace")})
    p.require(q.existing_runtime(ARCHIVE,TARGET)==result,"runtime changed during smoke")
    return {**result,"scope":"A2_offline_cli_smoke","preflight":preflight,"execution_tested":True,"offline_owner_confirmed":True,"runs":runs,"inference_authorized":False,"render_authorized":False}
def main():
    parser=argparse.ArgumentParser();parser.add_argument("mode",choices=["plan","preflight","install","smoke"]);parser.add_argument("--offline-confirmed",action="store_true");parser.add_argument("--out",type=Path);x=parser.parse_args()
    if x.out is not None:
        p.require(x.out.is_absolute() and x.out.drive.upper()=="D:" and x.out.parent.is_dir() and x.out.parent.resolve()==x.out.parent and not x.out.exists(),"new D evidence file")
    result=plan() if x.mode=="plan" else a2_preflight() if x.mode=="preflight" else install() if x.mode=="install" else smoke(x.offline_confirmed)
    if x.out is not None:
        with x.out.open("x",encoding="utf-8",newline="\n") as f:json.dump(result,f,indent=2);f.write("\n")
    print(json.dumps(result,indent=2))
    if x.mode=="preflight" and not result["preflight_pass"]:raise SystemExit(1)
if __name__=="__main__":main()
