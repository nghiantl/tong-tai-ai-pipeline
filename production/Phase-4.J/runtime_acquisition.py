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
# Intentionally null until a separately reviewed owner approval is committed.
A2_APPROVAL_SHA256=None
def gate():
    cli_scope.approval()
    p.require(A2_APPROVAL_SHA256 is not None,"A2 owner approval has not been committed")
    approval=p.HERE/"A2-APPROVAL.json"
    p.require(approval.is_file() and p.sha(approval)==A2_APPROVAL_SHA256,"A2 approval binding")
    d=p.load(approval)
    p.require(d["scope"]=="A2_cpu_cli_only" and d["runtime_archive_sha256"]==q.RUNTIME and d["extraction_authorized"] is True and d["cli_help_version_authorized"] is True,"A2 scope")
    for k in ("model_download_authorized","inference_authorized","render_authorized","server_execution_authorized"):
        p.require(d[k] is False,"A2 scope escalation")
    report=rights.audit(*[p.load(p.HERE/n) for n in ("raw-rights-evidence.json","model-provenance-review.json","STATIC-DEPENDENCY-ACCEPTANCE.json")])
    p.require(report["commercial_clearance"] is True,"rights gate not cleared")
    return d
def plan():
    r=p.load(p.HERE/"model-registry.json")
    return {"scope":"A2_A3_plan_only","archive":str(ARCHIVE),"target":str(TARGET),"runtime_archive_sha256":q.RUNTIME,"expected_archive_files":25,"expected_files":22,"excluded_files":sorted(cli_scope.EXCLUDED),"uncompressed_bytes":51460669,"cli_sha256":q.CLI,"smoke_args":[["--help"],["--version"]],"model":{"destination":str(MODEL_DIR/r["model"]["filename"]),"url":r["model"]["candidate_url"],"bytes":r["model"]["size_bytes"],"sha256":r["model"]["sha256"]},"separate_owner_approval_required":True,"a2_approval_sha256":A2_APPROVAL_SHA256,**q.DENIED}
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
    p.require(p.preflight(Path(r"D:\AI-Models"))["preflight_pass"],"fresh hardware preflight")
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
        return q.existing_runtime(ARCHIVE,TARGET)
    finally:handle.close();lock.unlink()
def smoke(offline_confirmed):
    gate()
    p.require(platform.system()=="Windows" and offline_confirmed is True,"disconnect network and explicitly confirm offline")
    p.require(p.preflight(Path(r"D:\AI-Models"))["preflight_pass"],"fresh hardware preflight")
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
    return {**result,"execution_tested":True,"offline_owner_confirmed":True,"runs":runs,"inference_authorized":False,"render_authorized":False}
def main():
    parser=argparse.ArgumentParser();parser.add_argument("mode",choices=["plan","install","smoke"]);parser.add_argument("--offline-confirmed",action="store_true");x=parser.parse_args()
    result=plan() if x.mode=="plan" else install() if x.mode=="install" else smoke(x.offline_confirmed)
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
