"""Synthetic drawtext runtime; no film inputs and no network."""
import argparse,importlib.util,json,os,shutil,sys,time,uuid,subprocess
from pathlib import Path
import text_plan as t
import font_gate as f
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location("qualification",ROOT/"production/Phase-4.A/qualify.py")
q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
def save(p,d):
    with p.open("x",encoding="utf-8") as a:json.dump(d,a,ensure_ascii=False,indent=2);a.flush();os.fsync(a.fileno())
def safe_root(p):
    p=Path(p).resolve()
    t.check(p!=ROOT and ROOT not in p.parents and p not in ROOT.parents,"external dedicated output required")
    if os.name=="nt":t.check(p.drive.upper()=="D:","D drive required")
    return p
def graph(c):
    t.validate(c)
    # Use relative ASCII names inside dedicated run cwd, not user paths or filter literals.
    x={"left":"128","right":"w-128-tw","center":"(w-tw)/2"}[c["align"]]
    alpha=":alpha='min(1,min(t/1,(4.96-t)/1))'" if c["fade"] else ""
    style=":borderw=3:bordercolor=black:shadowx=4:shadowy=4:shadowcolor=black" if c["outline"] else ""
    return f"drawtext=fontfile=font.ttf:textfile={c['id']}.txt:expansion=none:fontsize=64:fontcolor=white:line_spacing=24:x={x}:y=(h-th)/2:text_shaping=1{alpha}{style},format=yuv420p"
def args(ff,c,enc):
    t.check(enc in t.ENCODERS,"encoder")
    bg="0x526070" if c["outline"] else "0x182433"
    return [ff,"-nostdin","-n","-hide_banner","-loglevel","error","-filter_threads","1","-f","lavfi","-i",f"color=c={bg}:s=1080x1920:r=25","-vf",graph(c),"-frames:v","125","-an","-c:v",enc,"-pix_fmt","yuv420p" if enc=="libx264" else "nv12","-b:v","4M","-threads","4",c["id"]+".mp4"]
def gate(lic,conf,filters,encoders,enc,helptext):
    t.check(("GNU General Public License" in lic or "GNU Lesser General Public License" in lic) and "--enable-nonfree" not in conf,"license gate")
    t.check("drawtext" in filters and "text_shaping" in helptext and "textfile" in helptext,"drawtext shaping unavailable")
    t.check(enc in t.ENCODERS and any(len(l.split())>=2 and l.split()[0].startswith("V") and l.split()[1]==enc for l in encoders.splitlines()),"encoder unavailable")
def fingerprint(rt,font):
    return t.digest([rt["ffmpeg_sha256"],rt["ffprobe_sha256"],font,*[t.sha(Path(__file__).with_name(n)) for n in ("text_plan.py","font_gate.py","render_text.py","verify_text.py")],"text-v1"])
def previous(out,p,cache):
    p=Path(p).resolve();t.check(p.parent==out and p.name.startswith("run-"),"same output root required")
    report=p/"text-report.json"
    if cache:
        d=json.loads(report.read_text(encoding="utf-8"));t.check(d["status"]=="synthetic_pass_pending_visual_review" and d["render_authorized"] is False and d["mode"]=="synthetic_only","cache state")
        return p,d
    t.check(not report.exists(),"completed run cannot restart")
    for cp in sorted(p.glob("checkpoint-*.json"),reverse=True):
        try:
            d=json.loads(cp.read_text(encoding="utf-8"))
            if d["mode"]=="synthetic_only" and d["render_authorized"] is False and d["status"]=="incomplete":return str(cp)
        except (ValueError,KeyError,OSError):pass
    raise ValueError("no valid incomplete checkpoint")
def cache_hit(prior,c,key):
    if prior is None:return None
    p,d=prior
    for r in d["results"]:
        if r["config"]!=c or r["key"]!=key or r["status"]!="pass":continue
        x=(p/(c["id"]+".mp4")).resolve()
        if x.parent==p and x.is_file() and r["filename"]==x.name and x.stat().st_size==r["bytes"]>0 and t.sha(x)==r["sha256"]:return x
    return None
def run(out,font,license_file,source,encoder="libx264",cache_from=None,restart_from=None):
    t.check(not(cache_from and restart_from),"choose cache or restart")
    out=safe_root(out);out.mkdir(parents=True,exist_ok=True)
    prior=previous(out,cache_from,True) if cache_from else None
    recovery=previous(out,restart_from,False) if restart_from else None
    font=Path(font).resolve();license_file=Path(license_file).resolve()
    folder=out/("run-"+uuid.uuid4().hex);folder.mkdir()
    (folder/"temp").mkdir();(folder/"cache").mkdir()
    env=dict(os.environ,TEMP=str(folder/"temp"),TMP=str(folder/"temp"),TMPDIR=str(folder/"temp"),XDG_CACHE_HOME=str(folder/"cache"),HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
    system=Path(os.environ.get("SystemDrive","C:")+"/") if os.name=="nt" else Path("/")
    guard=lambda:q.disk_ok(system,folder)
    report={"mode":"synthetic_only","render_authorized":False,"status":"incomplete","encoder":encoder,"results":[],"recovery":recovery,"cache_from":str(prior[0]) if prior else None,"policy":{"system_min_gib":3,"production_min_gib":30}}
    save(folder/"checkpoint-000.json",report)
    def call(a,metrics=None):
        rc,stdout,err,elapsed=q.execute(a,env,guard,timeout=300,metrics=metrics)
        if rc:raise RuntimeError(f"{rc}: {err[-4000:]}")
        return stdout,elapsed
    def copy(src,dst):
        with src.open("rb") as a,dst.open("xb") as b:
            for block in iter(lambda:a.read(1048576),b""):
                t.check(guard(),"disk blocked");b.write(block)
    cwd=Path.cwd()
    try:
        t.check(guard(),"disk floor")
        report["font"]=f.inspect(font,license_file,source)
        copy(font,folder/"font.ttf");copy(license_file,folder/"OFL.txt")
        t.check(f.inspect(folder/"font.ttf",folder/"OFL.txt",source)==report["font"],"font copy mismatch")
        ff=shutil.which("ffmpeg");fp=shutil.which("ffprobe");t.check(ff and fp,"FFmpeg/FFprobe required")
        ff=str(Path(ff).resolve());fp=str(Path(fp).resolve())
        os.chdir(folder)
        version,_=call([ff,"-version"]);lic,_=call([ff,"-L"]);conf,_=call([ff,"-buildconf"]);filters,_=call([ff,"-filters"]);encs,_=call([ff,"-encoders"]);helptext,_=call([ff,"-h","filter=drawtext"])
        gate(lic,conf,filters,encs,encoder,helptext)
        rt={"ffmpeg_sha256":t.sha(ff),"ffprobe_sha256":t.sha(fp),"version":version,"license":lic,"buildconf":conf,"drawtext_help":helptext}
        rt["fingerprint"]=fingerprint(rt,report["font"]);report["runtime"]=rt
        for i,c in enumerate(t.suite(),1):
            t.validate(c)
            with (folder/(c["id"]+".txt")).open("xb") as a:a.write(c["text"].encode("utf-8"))
            row={"config":c,"key":t.digest([c,encoder,rt["fingerprint"]]),"status":"running"}
            report["results"].append(row);save(folder/f"checkpoint-{i:03d}-start.json",report)
            target=folder/(c["id"]+".mp4");metrics={}
            try:
                hit=cache_hit(prior,c,row["key"]);start=time.monotonic()
                if hit:copy(hit,target);t.check(t.sha(target)==t.sha(hit),"cache copy mismatch");elapsed=time.monotonic()-start
                else:_,elapsed=call(args(ff,c,encoder),metrics)
                import verify_text as v
                raw,_=call([fp,"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(target)])
                probe=json.loads(raw);v.probe_ok(probe)
                call([ff,"-nostdin","-v","error","-xerror","-i",str(target),"-f","null","-"])
                row.update(status="pass",filename=target.name,sha256=t.sha(target),bytes=target.stat().st_size,cache_hit=bool(hit),elapsed_seconds=elapsed,resource_samples=metrics,probe=probe)
            except (ValueError,RuntimeError,OSError,KeyError) as e:row.update(status="failed",error=str(e))
            save(folder/f"checkpoint-{i:03d}-end.json",report)
            if row["status"]!="pass" or not guard():break
        report["status"]="synthetic_pass_pending_visual_review" if len(report["results"])==6 and all(r["status"]=="pass" for r in report["results"]) and guard() else "blocked_or_failed"
    except (ValueError,RuntimeError,OSError,KeyError) as e:report.update(status="blocked_or_failed",error=str(e))
    finally:os.chdir(cwd)
    save(folder/"text-report.json",report)
    print(json.dumps({"report":str(folder/"text-report.json"),"status":report["status"],"passed":sum(r["status"]=="pass" for r in report["results"])}))
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("out","font","license"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--source",required=True);p.add_argument("--encoder",choices=t.ENCODERS,default="libx264");p.add_argument("--cache-from",type=Path);p.add_argument("--restart-from",type=Path)
    a=p.parse_args();r=run(a.out,a.font,a.license,a.source,a.encoder,a.cache_from,a.restart_from);sys.exit(0 if r["status"]=="synthetic_pass_pending_visual_review" else 1)
