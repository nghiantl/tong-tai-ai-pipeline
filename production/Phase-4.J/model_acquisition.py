"""A3 owner-authorized pinned checkpoint download and read-only integrity check.
No model execution, inference, external uploads or third-party SDK dependencies.
"""
import argparse, hashlib, json, os, platform, shutil, time, urllib.parse, urllib.request
from pathlib import Path
import prepare as p
import runtime_acquisition as acq

REPOSITORY="stable-diffusion-v1-5/stable-diffusion-v1-5"
REVISION="f03de327dd89b501a01da37fc5240cf4fdba85a1"
NAME="v1-5-pruned-emaonly.safetensors"
SIZE=4265146304
SHA=p.MODEL_SHA
URL="https://huggingface.co/"+REPOSITORY+"/resolve/"+REVISION+"/"+NAME
TARGET=acq.MODEL_DIR/NAME
RESERVE=30*p.GIB
DENIED={"model_load_authorized":False,"inference_authorized":False,"render_authorized":False,"redistribution_authorized":False,"commercial_clearance":False,"blocked":460}
EXPECTED={"scope":"A3_single_pinned_sd15_checkpoint","approval_date":"2026-12-04","repository":REPOSITORY,"revision":REVISION,"filename":NAME,"bytes":SIZE,"sha256":SHA,"destination":r"D:\AI-Models\StableDiffusion\Models\v1-5-pruned-emaonly.safetensors","license":"CreativeML OpenRAIL-M","download_authorized":True,**DENIED}

def gate():
    d=p.load(p.HERE/"A3-APPROVAL.json")
    p.require(d==EXPECTED and all(type(d[k]) is type(v) for k,v in EXPECTED.items()),"A3 exact approval required")
    acq.gate()
    a=p.load(p.HERE/"A2-ACCEPTANCE.json")
    p.require(a["a2_accepted"] is True and a["verified_files"]==22 and a["runtime_archive_sha256"]==acq.q.RUNTIME and a["cli_sha256"]==acq.q.CLI and a["offline_owner_confirmed"] is True,"A2 acceptance binding")
    p.require([(r["arg"],r["exit_code"]) for r in a["runs"]]==[("--help",0),("--version",0)],"A2 smoke acceptance")
    for k in ("commercial_clearance","model_download_authorized","inference_authorized","render_authorized","redistribution_authorized","server_execution_authorized"):
        p.require(a[k] is False,"historical A2 scope")
    reg=p.load(p.HERE/"model-registry.json")
    p.validate_registry(reg)
    m=reg["model"]
    p.require(m["candidate_url"]==URL and m["sha256"]==SHA and m["size_bytes"]==SIZE,"checkpoint registry binding")
    return d

def verify_acceptance(record):
    """Check accepted owner report bindings; not proof of local model execution."""
    p.require(record["scope"]=="owner_measured_A3_checkpoint_integrity_accepted" and record["a3_accepted"] is True,"A3 acceptance scope")
    r=record["owner_report"]
    p.require(r=={"filename":"a3-checkpoint.json","bytes":1034,"sha256":"bc8bc4806969d6ea15413e64a79e4646db35b07be599b8f415c0fd617788498a"},"A3 report binding")
    c=record["checkpoint"]
    p.require((c["filename"],c["repository"],c["revision"],c["bytes"],c["sha256"],c["tensor_count"])==(NAME,REPOSITORY,REVISION,SIZE,SHA,1145),"A3 checkpoint acceptance")
    p.require(c["integrity_verified"] is True and c["structure_verified"] is True and c["acquisition"]=="downloaded_verified" and c["download_bytes"]==SIZE,"A3 integrity evidence")
    for key,value in DENIED.items():
        p.require(type(record[key]) is type(value) and record[key]==value,"A3 acceptance authority")
    p.require(record["model_download_authorized"] is False,"A3 acceptance does not authorize further acquisition")
    for key,minimum in (("preflight",40*p.GIB),("postflight",RESERVE)):
        d=record[key]
        p.require(d["required_output_free_bytes"]==minimum and d["output_free_bytes"]>=minimum and d["system_free_bytes"]>=3*p.GIB,"A3 disk acceptance")
    return record

def approved_redirect(url):
    u=urllib.parse.urlsplit(url)
    h=u.hostname or ""
    allowed=h=="huggingface.co" or h.endswith(".huggingface.co") or h.endswith(".hf.co") or h.endswith(".huggingfaceusercontent.com")
    p.require(u.scheme=="https" and allowed and u.username is None and u.password is None and u.port in (None,443) and not u.fragment,"unapproved download redirect")
    return url

class Redirect(urllib.request.HTTPRedirectHandler):
    max_redirections=8
    max_repeats=2
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return super().redirect_request(req,fp,code,msg,headers,approved_redirect(newurl))

def preflight(required):
    p.require(platform.system()=="Windows","owner Windows only")
    root=Path(r"D:\AI-Models")
    p.require(root.is_dir() and root.resolve()==root,"exact D drive root required")
    p.require(TARGET.parent.resolve()==TARGET.parent,"model directory resolution")
    s=shutil.disk_usage(Path(os.environ.get("SystemDrive","C:")+"/")).free
    d=shutil.disk_usage(root).free
    p.require(s>=3*p.GIB and d>=required,"A3 disk reserve: system="+str(s)+", D="+str(d)+", required D="+str(required))
    return {"system_free_bytes":s,"output_free_bytes":d,"required_output_free_bytes":required}

def stream(source,dest,size,sha,check_space=lambda:None,progress=lambda n:None):
    h=hashlib.sha256()
    count=0
    while True:
        chunk=source.read(1024*1024)
        if not chunk:break
        count+=len(chunk)
        p.require(count<=size,"download exceeded pinned byte count")
        h.update(chunk)
        dest.write(chunk)
        check_space()
        progress(count)
    p.require(count==size and h.hexdigest()==sha,"download length or SHA256 mismatch")
    return count

def verify(path):
    r=p.verify_existing_model(path)
    return {**r,"scope":"A3_checkpoint_integrity","repository":REPOSITORY,"revision":REVISION,"structure_verified":True,**DENIED}

def acquire():
    gate()
    measured=preflight(RESERVE if TARGET.exists() else max(40*p.GIB,RESERVE+SIZE))
    if TARGET.exists():
        p.require(TARGET.resolve()==TARGET,"checkpoint path resolution")
        return {**verify(TARGET),"acquisition":"existing_verified","download_bytes":0,"preflight":measured}
    TARGET.parent.mkdir(parents=True,exist_ok=True)
    p.require(TARGET.parent.resolve()==TARGET.parent,"model directory resolution")
    lock=TARGET.parent/".phase4j-a3.lock"
    handle=lock.open("x")
    try:
        stage=TARGET.parent/".a3-staging"
        try:
            stage.mkdir()
            temp=stage/NAME
            last=0
            def progress(n):
                nonlocal last
                if n-last>=64*1024**2 or n==SIZE:
                    print(f"A3: {n}/{SIZE} bytes ({n*100/SIZE:.1f}%)",file=__import__("sys").stderr,flush=True)
                    last=n
            def check():
                preflight(RESERVE)
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),Redirect())
            req=urllib.request.Request(URL,headers={"User-Agent":"tong-tai-a3/1.0","Accept-Encoding":"identity"})
            start=time.monotonic()
            with opener.open(req,timeout=120) as response:
                approved_redirect(response.geturl())
                p.require(response.status==200,"expected complete HTTP response")
                p.require(response.headers.get("Content-Encoding","identity").lower()=="identity","unexpected content encoding")
                length=response.headers.get("Content-Length")
                p.require(length is None or int(length)==SIZE,"unexpected content length")
                with temp.open("xb") as out:
                    stream(response,out,SIZE,SHA,check,progress)
                    out.flush();os.fsync(out.fileno())
            verified=verify(temp)
            p.require(not TARGET.exists(),"checkpoint destination already exists")
            # Windows rename refuses to overwrite an existing file.
            temp.rename(TARGET)
            stage.rmdir()
            return {**verified,"acquisition":"downloaded_verified","download_bytes":SIZE,"elapsed_seconds":round(time.monotonic()-start,3),"preflight":measured,"postflight":preflight(RESERVE)}
        finally:
            # Failed stage is retained for diagnosis; do not reuse, overwrite or execute it.
            pass
    finally:
        handle.close()
        lock.unlink()

def main():
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=["plan","download","verify"])
    a.add_argument("--out",type=Path)
    x=a.parse_args()
    if x.out is not None:
        p.require(x.out.is_absolute() and x.out.drive.upper()=="D:" and x.out.parent.is_dir() and x.out.parent.resolve()==x.out.parent and not x.out.exists(),"new D evidence file")
    if x.mode=="plan":
        r={**gate(),"url":URL,"output_reserve_bytes":RESERVE}
    elif x.mode=="verify":
        gate();measured=preflight(RESERVE);p.require(TARGET.resolve()==TARGET,"checkpoint path resolution");r={**verify(TARGET),"acquisition":"existing_verified","download_bytes":0}
    else:
        r=acquire()
    if x.out is not None:
        with x.out.open("x",encoding="utf-8",newline="\n") as f:json.dump(r,f,indent=2);f.write("\n")
    print(json.dumps(r,indent=2))

if __name__=="__main__":main()
