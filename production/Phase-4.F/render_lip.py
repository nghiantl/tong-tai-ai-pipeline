"""Offline tone-mouth mock runner; no film inputs or neural models."""
import argparse, importlib.util, json, os, shutil, sys, time, uuid
from pathlib import Path
import lip_plan as p
import lip_adapter as adapter
ROOT=p.ROOT
spec=importlib.util.spec_from_file_location("qualification",ROOT/"production/Phase-4.A/qualify.py")
q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
ENCODERS=("libx264","h264_qsv","h264_amf")
POLICY={"system_min_gib":3,"production_min_gib":30,"parallel_tasks":1}
MODE="synthetic_lipsync_only"
PASS="lip_mock_pass_pending_visual_review"
def save(path,data):
    with path.open("x",encoding="utf-8") as f:json.dump(data,f,indent=2);f.flush();os.fsync(f.fileno())
def safe_root(path):
    path=Path(path).resolve()
    p.check(path!=ROOT and ROOT not in path.parents and path not in ROOT.parents,"external dedicated output required")
    if os.name=="nt":p.check(path.drive.upper()=="D:","D drive required")
    return path
def gate(lic,conf,filters,encoders,enc):
    p.check(("GNU General Public License" in lic or "GNU Lesser General Public License" in lic) and "--enable-nonfree" not in conf,"license gate")
    names={l.split()[1] for l in filters.splitlines() if len(l.split())>=3}
    p.check({"color","drawbox","format"}<=names,"missing filter")
    p.check(enc in ENCODERS and any(len(l.split())>=2 and l.split()[0].startswith("V") and l.split()[1]==enc for l in encoders.splitlines()),"encoder unavailable")
def fingerprint(rt):
    return p.digest([rt["ffmpeg_sha256"],rt["ffprobe_sha256"],*[p.sha(Path(__file__).with_name(n)) for n in ("lip_plan.py","lip_adapter.py","render_lip.py","verify_lip.py","model-registry.json")],p.sha(ROOT/"production/Phase-4.A/qualify.py"),p.sha(ROOT/"production/Phase-3.I/hardware-preflight.py"),"lip-v1"])
def prior(out,path,cache):
    path=Path(path).resolve()
    p.check(path.parent==out and path.name.startswith("run-") and path.is_dir(),"same root run required")
    final=path/"lip-report.json"
    if cache:
        d=p.load(final)
        p.check(d["mode"]==MODE and d["status"]==PASS and d["render_authorized"] is False and d["neural"] is False,"cache not eligible")
        return path,d
    p.check(not final.exists(),"completed run; use new run")
    for cp in sorted(path.glob("checkpoint-*.json"),reverse=True):
        try:
            d=p.load(cp)
            if d["mode"]==MODE and d["status"]=="incomplete" and d["render_authorized"] is False:return {"previous_run":str(path),"checkpoint":cp.name,"policy":"restart_all_no_reuse"}
        except (ValueError,KeyError,OSError):continue
    raise ValueError("no valid incomplete checkpoint")
def hit(old,c,key):
    if old is None:return None
    folder,d=old
    try:
        r=next(x for x in d["results"] if x["config"]["id"]==c["id"])
        target=(folder/(c["id"]+".mp4")).resolve()
        if target.parent==folder and r["config"]==c and r["key"]==key and r["status"]=="pass" and r["filename"]==target.name and target.stat().st_size==r["bytes"]>0 and p.sha(target)==r["sha256"]:return target
    except (ValueError,KeyError,OSError,StopIteration):pass
    return None
def run(out,encoder="libx264",cache_from=None,restart_from=None):
    p.check(not(cache_from and restart_from),"choose cache or restart")
    p.check(encoder in ENCODERS,"encoder")
    out=safe_root(out);out.mkdir(parents=True,exist_ok=True)
    old=prior(out,cache_from,True) if cache_from else None
    recovery=prior(out,restart_from,False) if restart_from else None
    folder=out/("run-"+uuid.uuid4().hex);folder.mkdir()
    temp=folder/"temp";temp.mkdir();cache=folder/"cache";cache.mkdir()
    env=dict(os.environ,TEMP=str(temp),TMP=str(temp),TMPDIR=str(temp),XDG_CACHE_HOME=str(cache),HF_HOME=str(cache/"hf"),HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
    system=Path(os.environ.get("SystemDrive","C:")+"/") if os.name=="nt" else Path("/")
    guard=lambda:q.disk_ok(system,folder)
    report={"mode":MODE,"neural":False,"adapter":"tone-mouth-mock-v1","render_authorized":False,"status":"incomplete","encoder":encoder,"policy":POLICY,"results":[],"recovery":recovery,"cache_from":str(old[0]) if old else None}
    save(folder/"checkpoint-000.json",report)
    def call(args,metrics=None):
        rc,stdout,err,elapsed=q.execute(args,env,guard,timeout=300,metrics=metrics)
        if rc:raise RuntimeError(f"{rc}: {err[-4000:]}")
        return stdout,elapsed
    def copy(src,dst):
        with src.open("rb") as a,dst.open("xb") as b:
            for block in iter(lambda:a.read(1048576),b""):
                p.check(guard(),"disk blocked");b.write(block)
    try:
        p.check(guard(),"disk floor")
        ff=shutil.which("ffmpeg");fp=shutil.which("ffprobe");p.check(ff and fp,"FFmpeg/FFprobe required")
        ff=str(Path(ff).resolve());fp=str(Path(fp).resolve())
        version,_=call([ff,"-version"]);lic,_=call([ff,"-L"]);conf,_=call([ff,"-buildconf"]);filters,_=call([ff,"-filters"]);encs,_=call([ff,"-encoders"])
        gate(lic,conf,filters,encs,encoder)
        rt={"ffmpeg":ff,"ffprobe":fp,"ffmpeg_sha256":p.sha(ff),"ffprobe_sha256":p.sha(fp),"version":version,"license":lic,"buildconf":conf}
        rt["fingerprint"]=fingerprint(rt);report["runtime"]=rt
        p.check(any(len(l.split())>=2 and l.split()[0].startswith("A") and l.split()[1]=="aac" for l in encs.splitlines()),"AAC encoder unavailable")
        engine=adapter.select(report["adapter"])
        for i,c in enumerate(p.suite(),1):
            p.check(guard(),"disk blocked before WAV")
            wav=folder/(c["id"]+".wav");p.write_wav(c,wav)
            row={"config":c,"wav_filename":wav.name,"wav_sha256":p.sha(wav),"key":p.digest([c,encoder,rt["fingerprint"],p.sha(wav)]),"status":"running"}
            report["results"].append(row);save(folder/f"checkpoint-{i:03d}-start.json",report)
            target=folder/(c["id"]+".mp4");metrics={}
            try:
                cached=hit(old,c,row["key"])
                if cached:
                    start=time.monotonic();copy(cached,target);p.check(p.sha(target)==p.sha(cached),"cache copy mismatch");elapsed=time.monotonic()-start
                else:_,elapsed=call(engine.command(ff,c,wav,encoder,target),metrics)
                import verify_lip as v
                raw,_=call([fp,"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(target)])
                probe=json.loads(raw);v.probe_ok(probe,c["frames"])
                call([ff,"-nostdin","-v","error","-xerror","-i",str(target),"-f","null","-"])
                row.update(status="pass",filename=target.name,sha256=p.sha(target),bytes=target.stat().st_size,cache_hit=bool(cached),elapsed_seconds=elapsed,resource_samples=metrics,probe=probe)
            except (ValueError,RuntimeError,OSError,KeyError) as e:row.update(status="failed",error=str(e),resource_samples=metrics)
            save(folder/f"checkpoint-{i:03d}-end.json",report)
            if row["status"]!="pass" or not guard():break
        report["status"]=PASS if len(report["results"])==6 and all(r["status"]=="pass" for r in report["results"]) and guard() else "blocked_or_failed"
    except (ValueError,RuntimeError,OSError,KeyError) as e:report.update(status="blocked_or_failed",error=str(e))
    save(folder/"lip-report.json",report)
    print(json.dumps({"report":str(folder/"lip-report.json"),"status":report["status"],"passed":sum(r["status"]=="pass" for r in report["results"]),"neural":False,"render_authorized":False}))
    return report
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--out",type=Path,required=True);a.add_argument("--encoder",choices=ENCODERS,default="libx264");a.add_argument("--cache-from",type=Path);a.add_argument("--restart-from",type=Path);x=a.parse_args();r=run(x.out,x.encoder,x.cache_from,x.restart_from);sys.exit(0 if r["status"]==PASS else 1)
