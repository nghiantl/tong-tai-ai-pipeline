"""Integrate locked renderer CLI suites and assemble only synthetic media."""
import argparse,json,math,os,shutil,signal,subprocess,sys,time,uuid,wave
from pathlib import Path
import qualification as h
from qualification import p
import engine as g
MODE="integrated_synthetic_only"
PASS="synthetic_pass_pending_owner_review"
def within(root,name):
    root=Path(root).resolve();x=(root/name).resolve()
    p.require(x.is_relative_to(root) and x!=root,"contained path");return x
def previous(root,path,cache):
    x=Path(path).resolve();p.require(x.parent==root and x.name.startswith("run-"),"same root required")
    if cache:
        d=p.load(x/"qualification-report.json");p.require(d["mode"]==MODE and d["status"]==PASS and d["render_authorized"] is False,"cache gate");return x,d
    p.require(not (x/"qualification-report.json").exists(),"completed run")
    for cp in sorted(x.glob("checkpoint-*.json"),reverse=True):
        try:
            d=p.load(cp)
            if d["mode"]==MODE and d["status"]=="incomplete" and d["render_authorized"] is False:return str(cp)
        except (ValueError,OSError,KeyError):pass
    raise ValueError("no incomplete checkpoint")
def execute(args,env,guard,folder,timeout=1800):
    # Unlike the old runner's single process kill, stop the entire child tree.
    start=time.monotonic();metrics={};token=uuid.uuid4().hex
    p.require(guard(),"disk floor")
    with (folder/(token+".stdout.log")).open("x+b") as out,(folder/(token+".stderr.log")).open("x+b") as err:
        kw={"creationflags":subprocess.CREATE_NEW_PROCESS_GROUP} if os.name=="nt" else {"start_new_session":True}
        with subprocess.Popen(args,env=env,stdout=out,stderr=err,**kw) as proc:
            try:
                while proc.poll() is None:
                    p.require(guard(),"disk floor")
                    p.require(time.monotonic()-start<timeout,"timeout")
                    g.q.sample_process(proc.pid,metrics)
                    try:proc.wait(timeout=.25)
                    except subprocess.TimeoutExpired:pass
            finally:
                if proc.poll() is None:
                    if os.name=="nt":
                        try:subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],capture_output=True,timeout=15)
                        except (OSError,subprocess.TimeoutExpired):pass
                    else:
                        try:os.killpg(proc.pid,signal.SIGKILL)
                        except ProcessLookupError:pass
                    if proc.poll() is None:proc.kill()
                    proc.wait()
            out.seek(0);err.seek(0);data=out.read().decode("utf-8","replace");error=err.read().decode("utf-8","replace")
            p.require(proc.returncode==0,"child failed: "+error[-3000:])
    p.require(guard(),"disk floor")
    return data,{"elapsed_seconds":time.monotonic()-start,"resource_samples":metrics}
def route_report(stdout,root,route):
    d=json.loads(stdout.strip().splitlines()[-1]);x=Path(d["report"]).resolve()
    p.require(x.parent.parent==root.resolve() and x.parent.name.startswith("run-") and x.name==route[4],"route report location")
    r=p.load(x);p.require(r["status"]==route[5] and r["render_authorized"] is False and r["encoder"]=="libx264" and len(r["results"])==6 and all(z["status"]=="pass" for z in r["results"]),"route report gate")
    return x,r
def build_mix(folder,selected):
    # Two independently constructed tracks: the exact source tone WAVs and silence.
    # No background music is introduced; tone gain remains 1.0.
    total=bytearray()
    for row,path,wav in selected:
        n=row["frames"]*960
        if row["route"]=="lip":
            with wave.open(str(wav),"rb") as w:
                p.require((w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())==(1,2,24000,n),"source WAV format")
                total.extend(w.readframes(n))
        else:total.extend(bytes(n*2))
    p.require(len(total)==1440000,"sample count")
    import struct
    peak=max(abs(x[0]) for x in struct.iter_unpack("<h",total))
    p.require(peak<=23170,"clipping/headroom")
    target=folder/"timeline.wav"
    with target.open("xb") as f:
        with wave.open(f,"wb") as w:w.setparams((1,2,24000,0,"NONE","not compressed"));w.writeframes(total)
    return {"filename":target.name,"sha256":p.sha(target),"samples":720000,"peak_pcm":peak,"gain":1.0,"background":"silence"}
def assembly_args(ff,selected,folder):
    args=[ff,"-nostdin","-n","-hide_banner","-loglevel","error","-filter_complex_threads","1"]
    for row,path,wav in selected:args+=["-i",str(path)]
    args+=["-i",str(folder/"timeline.wav")]
    graph=";".join(f"[{i}:v]setpts=PTS-STARTPTS,setsar=1[v{i}]" for i in range(8))+";"+"".join(f"[v{i}]" for i in range(8))+"concat=n=8:v=1:a=0[v]"
    return args+["-filter_complex",graph,"-map","[v]","-map","8:a:0","-c:v","libx264","-pix_fmt","yuv420p","-threads","4","-r","25","-t","30","-c:a","aac","-ar","24000","-ac","1","-b:a","96k",str(folder/"synthetic-30s.mp4")]
def run(out,font,license_file,source,cache_from=None,restart_from=None):
    p.require(not(cache_from and restart_from),"choose cache or recovery")
    root=g.safe_root(out);root.mkdir(parents=True,exist_ok=True)
    font=Path(font).resolve();license_file=Path(license_file).resolve()
    old=previous(root,cache_from,True) if cache_from else None
    recovery=previous(root,restart_from,False) if restart_from else None
    folder=root/("run-"+uuid.uuid4().hex);folder.mkdir();(folder/"temp").mkdir();(folder/"cache").mkdir()
    env=dict(os.environ,TEMP=str(folder/"temp"),TMP=str(folder/"temp"),TMPDIR=str(folder/"temp"),HF_HOME=str(folder/"cache"),XDG_CACHE_HOME=str(folder/"cache"),HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
    system=Path(os.environ.get("SystemDrive","C:")+"/") if os.name=="nt" else Path("/")
    guard=lambda:g.q.disk_ok(system,folder)
    rows=[{"route":r[0],"state":"planned","history":["planned"],"attempts":0,"attempt_log":[]} for r in h.ROUTES]
    report={"mode":MODE,"status":"incomplete","render_authorized":False,"production_tasks_executed":0,"neural":False,"routes":rows,"timeline":h.timeline(),"recovery":recovery,"cache_from":str(old[0]) if old else None}
    seq=0;start=time.monotonic()
    def checkpoint():
        nonlocal seq
        seq+=1;report["progress"]=g.progress(rows,time.monotonic()-start);g.save(folder/f"checkpoint-{seq:04d}.json",report)
    def call(args,timeout=1800):return execute(args,env,guard,folder,timeout)
    checkpoint()
    try:
        ff=shutil.which("ffmpeg");fp=shutil.which("ffprobe");p.require(ff and fp and guard(),"runtime or disk unavailable")
        ff=str(Path(ff).resolve());fp=str(Path(fp).resolve())
        key=h.fingerprint(ff,fp,font,license_file,source)
        report["runtime"]={"fingerprint":key,"ffmpeg_sha256":p.sha(ff),"ffprobe_sha256":p.sha(fp),"font_sha256":p.sha(font),"license_sha256":p.sha(license_file),"source":source}
        if old:p.require(old[1]["runtime"]==report["runtime"],"cache runtime mismatch")
        route_paths={}
        for route,row in zip(h.ROUTES,rows):
            name,phase,runner,validator,report_name,status=route
            g.transition(row,"queued");checkpoint()
            # Shared per-route root is required by the locked renderer cache contract.
            rr=within(root,"renderer-"+name);rr.mkdir(exist_ok=True)
            prev=None
            if old:
                oldrow=next(z for z in old[1]["routes"] if z["route"]==name)
                prev=Path(oldrow["report"]).resolve().parent
                p.require(prev.parent==rr and oldrow["state"]=="completed" and p.sha(prev/report_name)==oldrow["report_sha256"],"cache route location/integrity")
            for n in range(1,4):
                g.transition(row,"running");row["attempts"]=n;checkpoint()
                try:
                    stdout,metric=call(h.route_args(route,rr,font,license_file,source,prev))
                    x,d=route_report(stdout,rr,route)
                    g.transition(row,"validating");checkpoint()
                    verify_args=[sys.executable,str(h.ROOT/("production/Phase-"+phase)/validator),"--report",str(x)]
                    raw,vm=call(verify_args);v=json.loads(raw.strip().splitlines()[-1])
                    p.require(v["errors"]==0 and v["clips"]==6 and v["render_authorized"] is False,"route validator")
                    row.update(report=str(x),report_sha256=p.sha(x),verification=v,cache_hits=sum(z.get("cache_hit",False) for z in d["results"]),metrics=metric,validator_metrics=vm)
                    row["attempt_log"].append({"attempt":n,"status":"pass"});g.transition(row,"completed");route_paths[name]=(x,d);checkpoint();break
                except (ValueError,OSError,RuntimeError,KeyError) as e:
                    if row["state"] in ("running","validating"):g.transition(row,"failed")
                    else:raise
                    row["attempt_log"].append({"attempt":n,"error":str(e)});checkpoint()
                    if n<3 and guard():g.transition(row,"queued");checkpoint()
                    else:raise
        selected=[]
        for row in h.timeline():
            x,d=route_paths[row["route"]]
            z=next(z for z in d["results"] if z["config"].get("id",z["config"].get("effect"))==row["fixture"])
            p.require(z["config"]["frames"]==row["frames"] and z["status"]=="pass","fixture length/status")
            path=within(x.parent,z["filename"]);p.require(path.parent==x.parent and p.sha(path)==z["sha256"],"source clip identity")
            wav=within(x.parent,z["wav_filename"]) if row["route"]=="lip" else None
            if wav:p.require(p.sha(wav)==z["wav_sha256"],"source WAV identity")
            selected.append((row,path,wav))
        report["selected"]=[{**row,"path":str(path),"sha256":p.sha(path),"wav":str(wav) if wav else None,"wav_sha256":p.sha(wav) if wav else None} for row,path,wav in selected]
        report["audio"]=build_mix(folder,selected);checkpoint()
        text=route_paths["text"][1]["font"];report["font"]=text
        p.require(text["font_sha256"]==report["runtime"]["font_sha256"] and text["license_sha256"]==report["runtime"]["license_sha256"],"font binding")
        report["emoji"]={"required":"❤️","missing_production":text["missing_production"],"status":"blocked_pending_glyph_and_visual_qualification","render_authorized":False}
        _,metric=call(assembly_args(ff,selected,folder),300);report["assembly_metrics"]=metric
        target=folder/"synthetic-30s.mp4";report["output"]={"filename":target.name,"sha256":p.sha(target),"bytes":target.stat().st_size}
        import verify_final as v
        report["final_qa"]=v.media(folder,report,ff,fp,env,guard)
        p.require(guard(),"disk floor")
        report["status"]=PASS
    except (ValueError,OSError,RuntimeError,KeyError,StopIteration) as e:report.update(status="failed",error=str(e))
    report["progress"]=g.progress(rows,time.monotonic()-start);g.save(folder/"qualification-report.json",report)
    print(json.dumps({"report":str(folder/"qualification-report.json"),"status":report["status"],"render_authorized":False,"route_cache_hits":sum(r.get("cache_hits",0) for r in rows)}))
    return report
if __name__=="__main__":
    a=argparse.ArgumentParser()
    for k in ("out","font","license"):a.add_argument("--"+k,type=Path,required=True)
    a.add_argument("--source",required=True);a.add_argument("--cache-from",type=Path);a.add_argument("--restart-from",type=Path);x=a.parse_args()
    sys.exit(0 if run(x.out,x.font,x.license,x.source,x.cache_from,x.restart_from)["status"]==PASS else 1)
