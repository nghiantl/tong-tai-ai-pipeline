"""Sequential synthetic scheduler; production inventory is never executable."""
import argparse,importlib.util,json,os,shutil,sys,time,uuid
from pathlib import Path
from collections import Counter
import engine_plan as p
import mock_routes
import verify_engine as v
spec=importlib.util.spec_from_file_location("phase4a",p.ROOT/"production/Phase-4.A/qualify.py")
q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
MODE="synthetic_engine_only"
POLICY={"system_min_gib":3,"production_min_gib":30,"parallel_tasks":1,"timeout_seconds":120,"max_attempts":3}
NEXT={"planned":{"queued","blocked"},"queued":{"running","validating","blocked"},"running":{"validating","failed"},"validating":{"completed","failed"},"failed":{"queued"},"completed":set(),"blocked":set()}
def transition(row,state):
    p.require(state in NEXT[row["state"]],"illegal transition")
    row["state"]=state;row["history"].append(state)
def save(path,d):
    with path.open("x",encoding="utf-8") as f:json.dump(d,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
def safe_root(path):
    x=Path(path).resolve()
    p.require(x!=p.ROOT and p.ROOT not in x.parents and x not in p.ROOT.parents,"external dedicated output root")
    if os.name=="nt":p.require(x.drive.upper()=="D:","D drive required")
    return x
def contained(folder,name):
    x=(folder/name).resolve();p.require(x.parent==folder and not x.is_symlink(),"contained file required");return x
def prior(root,path,restart):
    x=Path(path).resolve();p.require(x.parent==root and x.name.startswith("run-") and x.is_dir(),"same-root previous run")
    final=x/"engine-report.json"
    if not restart:
        d=p.load(final);p.require(d["mode"]==MODE and d["status"]=="synthetic_pass_pending_owner_review" and d["render_authorized"] is False,"cache eligibility");return x,d
    p.require(not final.exists(),"completed run cannot restart")
    for cp in sorted(x.glob("checkpoint-*.json"),reverse=True):
        try:
            d=p.load(cp)
            if d["mode"]==MODE and d["status"]=="incomplete" and d["render_authorized"] is False:return {"previous_run":str(x),"checkpoint":cp.name,"policy":"restart_all_no_reuse"}
        except (ValueError,KeyError,OSError):pass
    raise ValueError("no valid incomplete checkpoint")
def cache_source(old,task,key):
    if old is None or task["fault"] is not None:return None
    folder,d=old
    try:
        r=next(r for r in d["tasks"] if r["task"]==task)
        f=contained(folder,task["task_id"]+".mp4")
        if r["state"]=="completed" and r["key"]==key and r["filename"]==f.name and r["bytes"]==f.stat().st_size>0 and r["sha256"]==p.sha(f):return f
    except (ValueError,KeyError,OSError,StopIteration):pass
    return None
def progress(rows,elapsed):
    states=Counter(r["state"] for r in rows);terminal=sum(states[s] for s in ("completed","failed","blocked") )
    remaining=len(rows)-terminal
    return {"states":dict(states),"terminal":terminal,"total":len(rows),"percent":round(100*terminal/max(1,len(rows)),2),"elapsed_seconds":elapsed,"eta_seconds":None if not terminal else elapsed/terminal*remaining}
def plan_report(manifest,queue,episode=None,scene=None,shot=None,technique=None):
    registry=p.load(p.ROOT/"production/Phase-4.B/renderer-registry.json")
    d=p.inventory(p.load(manifest),p.load(queue),registry)
    rows=d.pop("tasks");selected=p.select(rows,episode,scene,shot,technique)
    d["selection"]={"episode":episode,"scene":scene,"shot":shot,"technique":technique,"count":len(selected)}
    d["selected_tasks"]=selected
    d["episode_reports"]=[{"episode":ep,"tasks":len(a),"blocked":len(a),"duration":sum(t["duration"] for t in a),"render_ready":0} for ep in [f"EP{i:02d}" for i in range(1,12)] for a in [[t for t in rows if t["episode"]==ep]]]
    d["techniques"]=dict(Counter(t["technique"] for t in rows));d["production_eta_seconds"]=None
    return d
def run(out,cache_from=None,restart_from=None):
    p.require(not(cache_from and restart_from),"choose cache or restart")
    root=safe_root(out);root.mkdir(parents=True,exist_ok=True)
    old=prior(root,cache_from,False) if cache_from else None
    recovery=prior(root,restart_from,True) if restart_from else None
    folder=root/("run-"+uuid.uuid4().hex);folder.mkdir()
    temp=folder/"temp";temp.mkdir();cache=folder/"cache";cache.mkdir()
    env=dict(os.environ,TEMP=str(temp),TMP=str(temp),TMPDIR=str(temp),XDG_CACHE_HOME=str(cache),HF_HOME=str(cache/"hf"),HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
    system=Path(os.environ.get("SystemDrive","C:")+"/") if os.name=="nt" else Path("/")
    guard=lambda:q.disk_ok(system,folder)
    rows=[{"task":t,"route":p.authorize(t),"state":"planned","history":["planned"],"attempts":0,"attempt_log":[],"cache_hit":False} for t in p.fixtures()]
    report={"mode":MODE,"status":"incomplete","policy":POLICY,"render_authorized":False,"production_tasks_executed":0,"neural":False,"tasks":rows,"cache_from":str(old[0]) if old else None,"recovery":recovery}
    started=time.monotonic();seq=0
    def checkpoint():
        nonlocal seq
        report["progress"]=progress(rows,time.monotonic()-started);seq+=1
        save(folder/f"checkpoint-{seq:04d}.json",report)
    def call(args,metrics=None):
        rc,s,e,elapsed=q.execute(args,env,guard,timeout=POLICY["timeout_seconds"],metrics=metrics)
        if rc:raise RuntimeError(f"{rc}: {e[-2000:]}")
        return s,elapsed
    def copy(src,dst):
        with src.open("rb") as a,dst.open("xb") as b:
            for chunk in iter(lambda:a.read(1048576),b""):
                p.require(guard(),"disk blocked during cache copy");b.write(chunk)
    checkpoint()
    try:
        p.require(guard(),"disk floor")
        ff=shutil.which("ffmpeg");fp=shutil.which("ffprobe");p.require(ff and fp,"FFmpeg required")
        ff=str(Path(ff).resolve());fp=str(Path(fp).resolve())
        lic,_=call([ff,"-L"]);conf,_=call([ff,"-buildconf"]);enc,_=call([ff,"-encoders"]);filters,_=call([ff,"-filters"])
        p.require(("GNU General Public License" in lic or "GNU Lesser General Public License" in lic) and "--enable-nonfree" not in conf,"license gate")
        p.require(all(any(len(l.split())>=2 and l.split()[1]==x for l in enc.splitlines()) for x in ("libx264","aac")),"encoder gate")
        names={l.split()[1] for l in filters.splitlines() if len(l.split())>=3};p.require({"color","overlay","drawbox","aevalsrc","scale"}<=names,"filter gate")
        fingerprint=p.fingerprint(ff,fp)
        report["runtime"]={"ffmpeg_sha256":p.sha(ff),"ffprobe_sha256":p.sha(fp),"fingerprint":fingerprint,"license":lic,"buildconf":conf}
        done={r["task"]["task_id"]:r for r in rows}
        for r in rows:
            p.require(guard(),"disk floor")
            t=r["task"];sid=t["task_id"]
            if any(done[d]["state"]!="completed" for d in t["dependencies"]):
                transition(r,"blocked");r["reason"]="dependency_not_completed";checkpoint();continue
            transition(r,"queued");r["key"]=p.digest([t,fingerprint]);checkpoint()
            src=cache_source(old,t,r["key"])
            target=contained(folder,sid+".mp4")
            if src:
                transition(r,"validating")
                try:
                    copy(src,target);p.require(p.sha(src)==p.sha(target),"cache copy hash")
                    r["qa"]=v.media(ff,fp,target,t,env,guard);r["cache_hit"]=True
                    transition(r,"completed")
                except (ValueError,RuntimeError,OSError,KeyError) as e:
                    transition(r,"failed");r["reason"]="cache_validation_failed: "+str(e)
                checkpoint()
            else:
                while r["attempts"]<t["max_attempts"]:
                    p.require(guard(),"disk floor")
                    transition(r,"running");r["attempts"]+=1
                    n=r["attempts"];tmp=contained(folder,f"{sid}-attempt-{n}.mp4")
                    entry={"attempt":n,"metrics":{}};r["attempt_log"].append(entry);checkpoint()
                    try:
                        if t["fault"]=="always_fail" or (t["fault"]=="fail_once" and n==1):raise RuntimeError("injected_fixture_failure")
                        _,elapsed=call(mock_routes.command(ff,t,tmp),entry["metrics"]);entry["elapsed_seconds"]=elapsed
                        transition(r,"validating");checkpoint()
                        r["qa"]=v.media(ff,fp,tmp,t,env,guard);p.require(guard(),"disk floor")
                        p.require(not target.exists(),"output already exists");tmp.rename(target)
                        transition(r,"completed");entry["status"]="pass"
                    except (ValueError,RuntimeError,OSError,KeyError) as e:
                        if r["state"] in ("running","validating"):transition(r,"failed")
                        entry.update(status="failed",error=str(e))
                    checkpoint()
                    if r["state"]=="completed":break
                    p.require(guard(),"disk floor")
                    if n<t["max_attempts"]:transition(r,"queued");checkpoint()
            if r["state"]=="completed":
                r.update(filename=target.name,bytes=target.stat().st_size,sha256=p.sha(target))
            checkpoint()
        expected={"SYN-FAIL":"failed","SYN-DEPENDENT":"blocked"}
        ok=all(r["state"]==expected.get(r["task"]["task_id"],"completed") for r in rows)
        ok=ok and done["SYN-FAIL"]["attempts"]==3 and done["SYN-RETRY"]["attempts"]==2 and guard()
        report["status"]="synthetic_pass_pending_owner_review" if ok else "failed"
    except (ValueError,RuntimeError,OSError,KeyError) as e:report.update(status="failed",error=str(e))
    report["progress"]=progress(rows,time.monotonic()-started);save(folder/"engine-report.json",report)
    print(json.dumps({"report":str(folder/"engine-report.json"),"status":report["status"],"progress":report["progress"],"cache_hits":sum(r["cache_hit"] for r in rows),"render_authorized":False}))
    return report
if __name__=="__main__":
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest="action",required=True)
    b=sub.add_parser("plan");b.add_argument("--manifest",type=Path,required=True);b.add_argument("--queue",type=Path,required=True)
    for k in ("episode","scene","shot","technique"):b.add_argument("--"+k)
    b=sub.add_parser("run");b.add_argument("--out",type=Path,required=True);b.add_argument("--cache-from",type=Path);b.add_argument("--restart-from",type=Path)
    x=a.parse_args()
    if x.action=="plan":
        d=plan_report(x.manifest,x.queue,x.episode,x.scene,x.shot,x.technique);print(json.dumps(d))
    else:sys.exit(0 if run(x.out,x.cache_from,x.restart_from)["status"]=="synthetic_pass_pending_owner_review" else 1)
