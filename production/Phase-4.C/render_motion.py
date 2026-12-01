"""Synthetic-only FFmpeg adapter, using locked Phase 4.A safety primitives."""
import argparse, hashlib, importlib.util, json, os, shutil, sys, uuid, time
from pathlib import Path
import motion as m
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("qualification",ROOT/"production/Phase-4.A/qualify.py")
q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
def save(p,d):
    with p.open("x",encoding="utf-8") as f:json.dump(d,f,indent=2);f.flush();os.fsync(f.fileno())
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def safe_root(p):
    p=p.resolve()
    m.check(p!=ROOT and ROOT not in p.parents and p not in ROOT.parents,"dedicated external output required")
    if os.name=="nt":m.check(p.drive.upper()=="D:","D drive required")
    return p
def graph(c):
    m.validate(c)
    n=c["frames"];t=f"(on/{n-1})";s=f"({t}*{t}*(3-2*{t}))" if c["easing"]=="smoothstep" else t
    a,b=c["keyframes"]
    def expr(k):return f"({a[k]}+({b[k]-a[k]})*{s})"
    if c["effect"]=="parallax":
        # Three distinct opaque/transparent geometric planes, no external image or mask.
        t=f"(clip(n-1,0,{n-1})/{n-1})";s=f"({t}*{t}*(3-2*{t}))" if c["easing"]=="smoothstep" else t
        return ("[0:v]format=yuv420p[bg];[1:v]format=rgba,colorkey=0x00ff00:0.12:0[mid];"
                "[2:v]format=rgba,colorkey=0x00ff00:0.12:0[fg];"
                f"[bg][mid]overlay=x='24*{s}':y=0:eval=frame[tmp];"
                f"[tmp][fg]overlay=x='48*{s}':y=0:eval=frame,format=yuv420p[v]")
    # One input frame is expanded into exactly n output frames.
    return f"[0:v]zoompan=z='{expr('zoom')}':x='(iw-iw/zoom)*{expr('x')}':y='(ih-ih/zoom)*{expr('y')}':d={n}:s=1080x1920:fps=25,format=yuv420p[v]"
def args(exe,c,enc,target):
    m.check(enc in m.ENCODERS,"encoder")
    base=[exe,"-nostdin","-n","-hide_banner","-loglevel","error","-filter_complex_threads","1"]
    if c["effect"]=="parallax":
        sources=["color=c=0x203050:s=1080x1920:r=25,drawgrid=w=120:h=120:t=3:c=white","color=c=0x00ff00:s=1080x1920:r=25,drawbox=x=100:y=400:w=200:h=1000:color=blue:t=fill","color=c=0x00ff00:s=1080x1920:r=25,drawbox=x=400:y=600:w=280:h=700:color=red:t=fill"]
    else:
        sources=["color=c=0x203050:s=1080x1920:r=25,drawgrid=w=120:h=120:t=3:c=white,drawbox=x=400:y=600:w=280:h=700:color=red:t=fill"]
    for src in sources:base+=["-f","lavfi","-i",src]
    return base+["-filter_complex",graph(c),"-map","[v]","-frames:v",str(c["frames"]),"-an","-c:v",enc,"-pix_fmt","yuv420p" if enc=="libx264" else "nv12","-b:v","4M","-threads","4",str(target)]
def runtime_gate(version,lic,conf,filters,encoders,encoder):
    m.check("ffmpeg version" in version.lower(),"unrecognized FFmpeg")
    m.check(("GNU General Public License" in lic or "GNU Lesser General Public License" in lic) and "--enable-nonfree" not in conf,"unrecognized or nonfree build")
    names={line.split()[1] for line in filters.splitlines() if len(line.split())>=3}
    available={line.split()[1] for line in encoders.splitlines() if len(line.split())>=3 and line.split()[0].startswith("V")}
    m.check({"zoompan","overlay","format","colorkey","drawgrid","drawbox","color"}<=names,"missing filter")
    m.check(encoder in m.ENCODERS and encoder in available,"encoder not advertised")
    return sorted(names)
def fingerprint(rt):
    # Cache identity includes pipeline source, both binaries and policy.
    return m.digest([rt["ffmpeg_sha256"],rt["ffprobe_sha256"],sha(Path(__file__)),sha(Path(m.__file__)),sha(Path(__file__).with_name("verify_motion.py")), "synthetic-v2"])
def recover(previous,out):
    p=Path(previous).resolve()
    m.check(p.parent==out and p.name.startswith("run-") and p.is_dir(),"same root prior run required")
    m.check(not (p/"motion-report.json").exists(),"completed run; use --cache-from or new run")
    for cp in sorted(p.glob("checkpoint-*.json"),reverse=True):
        try:
            d=json.loads(cp.read_text(encoding="utf-8"))
            if d["mode"]=="synthetic_only" and d["render_authorized"] is False and d["status"]=="incomplete":
                return {"previous_run":str(p),"checkpoint":cp.name,"policy":"restart_all_no_reuse"}
        except (ValueError,KeyError,OSError):continue
    raise ValueError("no valid incomplete checkpoint")
def cache_source(previous,out):
    p=Path(previous).resolve()
    m.check(p.parent==out and p.name.startswith("run-") and p.is_dir(),"same root cache required")
    d=json.loads((p/"motion-report.json").read_text(encoding="utf-8"))
    m.check(d["mode"]=="synthetic_only" and d["render_authorized"] is False and d["status"]=="synthetic_pass_pending_visual_review","cache not qualified")
    return p,d
def cache_hit(folder,old,key,c):
    try:
        row=next(r for r in old["results"] if r["config"]["effect"]==c["effect"])
        target=(folder/(c["effect"]+".mp4")).resolve()
        if target.parent==folder and row["status"]=="pass" and row["key"]==key and row["config"]==c and row["filename"]==target.name and target.stat().st_size==row["bytes"]>0 and sha(target)==row["sha256"]:
            return target
    except (StopIteration,ValueError,KeyError,OSError):pass
    return None
def run(out,encoder="libx264",restart_from=None,cache_from=None):
    m.check(not (restart_from and cache_from),"choose restart or cache")
    m.check(encoder in m.ENCODERS,"encoder")
    out=safe_root(out);out.mkdir(parents=True,exist_ok=True)
    recovery=recover(restart_from,out) if restart_from else None
    cached=cache_source(cache_from,out) if cache_from else None
    folder=out/("run-"+uuid.uuid4().hex);folder.mkdir()
    temp=folder/"temp";temp.mkdir();cache=folder/"cache";cache.mkdir()
    env=dict(os.environ,TEMP=str(temp),TMP=str(temp),TMPDIR=str(temp),XDG_CACHE_HOME=str(cache),HF_HOME=str(cache/"hf"),HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
    system=Path(os.environ.get("SystemDrive","C:")+"/") if os.name=="nt" else Path("/")
    guard=lambda:q.disk_ok(system,folder)
    report={"recovery":recovery,"cache_from":str(cached[0]) if cached else None,"mode":"synthetic_only","render_authorized":False,"encoder":encoder,"status":"incomplete","results":[],"policy":{"system_min_gib":3,"production_min_gib":30},"license_scope":"synthetic_test_only"}
    save(folder/"checkpoint-000.json",report)
    def call(a,metrics=None):
        rc,stdout,err,elapsed=q.execute(a,env,guard,timeout=300,metrics=metrics)
        if rc:raise RuntimeError(f"{rc}: {err[-2000:]}")
        return stdout,elapsed
    try:
        ff=shutil.which("ffmpeg");fp=shutil.which("ffprobe");m.check(ff and fp,"FFmpeg/FFprobe missing")
        version,_=call([ff,"-version"]);lic,_=call([ff,"-L"]);conf,_=call([ff,"-buildconf"]);filters,_=call([ff,"-hide_banner","-filters"]);encoders,_=call([ff,"-hide_banner","-encoders"])
        names=runtime_gate(version,lic,conf,filters,encoders,encoder)
        report["runtime"]={"ffmpeg":ff,"ffprobe":fp,"ffmpeg_sha256":sha(Path(ff)),"ffprobe_sha256":sha(Path(fp)),"version":version,"license":lic,"buildconf":conf,"filters":names}
        report["runtime"]["fingerprint"]=fingerprint(report["runtime"])
        for i,c in enumerate(m.suite(),1):
            row={"config":c,"status":"running","key":m.digest([c,encoder,report["runtime"]["fingerprint"]])}
            report["results"].append(row);save(folder/f"checkpoint-{i:03d}-start.json",report)
            target=folder/(c["effect"]+".mp4");metrics={}
            try:
                hit=cache_hit(*cached,row["key"],c) if cached else None
                if hit:
                    m.check(guard(),"disk blocked before cache copy");start=time.monotonic()
                    with hit.open("rb") as src,target.open("xb") as dst:
                        for block in iter(lambda:src.read(1048576),b""):
                            m.check(guard(),"disk blocked during cache copy");dst.write(block)
                    m.check(sha(target)==sha(hit),"cache copy mismatch");elapsed=time.monotonic()-start
                else:_,elapsed=call(args(ff,c,encoder,target),metrics)
                row["cache_hit"]=bool(hit)
                raw,_=call([fp,"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(target)])
                probe=json.loads(raw)
                import verify_motion as v
                v.probe_ok(probe,c["frames"])
                call([ff,"-nostdin","-v","error","-xerror","-i",str(target),"-f","null","-"])
                row.update(status="pass",filename=target.name,sha256=sha(target),bytes=target.stat().st_size,elapsed_seconds=elapsed,resource_samples=metrics,probe=probe)
            except (ValueError,RuntimeError,OSError,KeyError) as e:
                row.update(status="failed",error=str(e),resource_samples=metrics)
            save(folder/f"checkpoint-{i:03d}-end.json",report)
            if row["status"]!="pass" or not guard():break
        report["status"]="synthetic_pass_pending_visual_review" if len(report["results"])==6 and all(r["status"]=="pass" for r in report["results"]) and guard() else "blocked_or_failed"
    except (ValueError,RuntimeError,OSError,KeyError) as e:report.update(status="blocked_or_failed",error=str(e))
    save(folder/"motion-report.json",report)
    print(json.dumps({"report":str(folder/"motion-report.json"),"status":report["status"],"passed":sum(r["status"]=="pass" for r in report["results"])}))
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--encoder",choices=m.ENCODERS,default="libx264");p.add_argument("--restart-from",type=Path);p.add_argument("--cache-from",type=Path);a=p.parse_args();r=run(a.out,a.encoder,a.restart_from,a.cache_from);sys.exit(0 if r["status"]=="synthetic_pass_pending_visual_review" else 1)
