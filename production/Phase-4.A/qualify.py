"""Synthetic-only encoder qualification. No film inputs, downloads or deletion."""
import platform, argparse, importlib.util, json, os, subprocess, time, uuid, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location("hw",ROOT/"production/Phase-3.I/hardware-preflight.py")
hw=importlib.util.module_from_spec(s);s.loader.exec_module(hw)
ENCODERS=("libx264","h264_qsv","h264_amf")
SIZES=((720,1280),(1080,1920))
SYSTEM_MIN=3
PRODUCTION_MIN=30
FPS=25
SECONDS=3
def require(ok,msg):
    if not ok:raise ValueError(msg)
def safe_root(path):
    p=Path(path).resolve()
    require(p!=ROOT and ROOT not in p.parents and p not in ROOT.parents or p.parent==ROOT and p.name=="phase4a-local","use external dedicated directory or phase4a-local")
    if platform.system()=="Windows":require(p.drive.upper()=="D:","qualification output must be on D:")
    require(not p.exists() or p.is_dir(),"output must be directory")
    return p
def args_for(exe,encoder,w,h,out):
    require(encoder in ENCODERS and (w,h) in SIZES,"unsupported profile")
    return [exe,"-nostdin","-n","-hide_banner","-loglevel","error","-f","lavfi","-i",f"testsrc2=size={w}x{h}:rate={FPS}","-f","lavfi","-i","sine=frequency=440:sample_rate=48000","-t",str(SECONDS),"-c:v",encoder,"-pix_fmt","nv12" if encoder!="libx264" else "yuv420p","-b:v","4M","-c:a","aac","-b:a","128k","-ac","2",str(out)]
def validate_probe(data,w,h):
    v=[x for x in data["streams"] if x["codec_type"]=="video"];a=[x for x in data["streams"] if x["codec_type"]=="audio"]
    require(len(v)==len(a)==1,"stream count")
    require(v[0]["codec_name"]=="h264" and (v[0]["width"],v[0]["height"])==(w,h),"video format")
    require(v[0]["avg_frame_rate"]=="25/1" and int(v[0]["nb_read_frames"])==75,"frame count/rate")
    require(a[0]["codec_name"]=="aac" and a[0]["sample_rate"]=="48000" and a[0]["channels"]==2,"audio format")
    require(abs(float(data["format"]["duration"])-SECONDS)<=0.08,"duration")
def disk_ok(system,output):
    return all(d["available"] and d["free_bytes"]>=minimum*hw.GIB for d,minimum in ((hw.disk(system),SYSTEM_MIN),(hw.disk(output),PRODUCTION_MIN)))
def findings_for(inventory):
    findings=[x for x in inventory["findings"] if x["code"] not in ("system_disk_low_or_unknown","production_disk_low_or_unknown")]
    for name,minimum in (("system",SYSTEM_MIN),("production",PRODUCTION_MIN)):
        d=inventory[name+"_disk"]
        if not d["available"] or d["free_bytes"]<minimum*hw.GIB:findings.append({"code":name+"_disk_low_or_unknown","severity":"blocker","planning_minimum_gib":minimum})
    return findings
def execute(args,env,guard=lambda:True,timeout=180,metrics=None):
    start=time.monotonic()
    if not guard():return -2,"","disk_blocked",0
    try:
        logs=Path(env["TEMP"]); token=uuid.uuid4().hex
        with (logs/(token+".stdout.log")).open("x+b") as stdout, (logs/(token+".stderr.log")).open("x+b") as stderr:
            with subprocess.Popen(args,env=env,stdout=stdout,stderr=stderr) as p:
                reason=None
                try:
                    while p.poll() is None:
                        if not guard():reason="disk_blocked";break
                        if time.monotonic()-start>=timeout:reason="timeout";break
                        if metrics is not None:sample_process(p.pid,metrics)
                        try:p.wait(timeout=0.25)
                        except subprocess.TimeoutExpired:pass
                finally:
                    if p.poll() is None:p.kill();p.wait()
                if not guard():reason="disk_blocked"
                stdout.seek(0);stderr.seek(0)
                return (-2 if reason=="disk_blocked" else -1 if reason else p.returncode),stdout.read().decode("utf-8","replace"),reason or stderr.read().decode("utf-8","replace"),time.monotonic()-start
    except OSError as e:return -1,"",str(e),time.monotonic()-start
def sample_process(pid,metrics):
    try:
        import psutil
        p=psutil.Process(pid)
        t=p.cpu_times()
        metrics["cpu_seconds_sampled"]=max(metrics.get("cpu_seconds_sampled",0),t.user+t.system)
        metrics["peak_rss_sampled_bytes"]=max(metrics.get("peak_rss_sampled_bytes",0),p.memory_info().rss)
    except Exception:
        metrics["sampling_unavailable_or_process_exited"]=True
    if platform.system()=="Windows":
        try:
            import ctypes
            from ctypes import wintypes
            class Counters(ctypes.Structure):
                _fields_=[("cb",wintypes.DWORD),("PageFaultCount",wintypes.DWORD)]+[(name,ctypes.c_size_t) for name in ("PeakWorkingSetSize","WorkingSetSize","QuotaPeakPagedPoolUsage","QuotaPagedPoolUsage","QuotaPeakNonPagedPoolUsage","QuotaNonPagedPoolUsage","PagefileUsage","PeakPagefileUsage")]
            k=ctypes.WinDLL("kernel32",use_last_error=True)
            k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];k.OpenProcess.restype=wintypes.HANDLE
            k.CloseHandle.argtypes=[wintypes.HANDLE]
            k.GetProcessTimes.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
            handle=k.OpenProcess(0x1000|0x0010,False,pid)
            if not handle:return
            try:
                times=[wintypes.FILETIME() for _ in range(4)]
                if k.GetProcessTimes(handle,*[ctypes.byref(t) for t in times]):
                    seconds=sum((t.dwHighDateTime<<32)+t.dwLowDateTime for t in times[2:])/1e7
                    metrics["cpu_seconds_sampled"]=max(metrics.get("cpu_seconds_sampled",0),seconds)
                counters=Counters();counters.cb=ctypes.sizeof(counters)
                p=ctypes.WinDLL("psapi",use_last_error=True)
                p.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
                if p.GetProcessMemoryInfo(handle,ctypes.byref(counters),counters.cb):
                    metrics["peak_working_set_observed_bytes"]=max(metrics.get("peak_working_set_observed_bytes",0),counters.PeakWorkingSetSize)
            finally:k.CloseHandle(handle)
        except (OSError,ValueError,AttributeError):
            metrics["windows_metrics_unavailable"]=True
def save_report(folder,report):
    # Unique snapshots preserve evidence even if a later operation is interrupted.
    path=folder/("checkpoint-"+str(time.time_ns())+"-"+uuid.uuid4().hex+".json")
    with path.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2);f.flush();os.fsync(f.fileno())
def recover(previous):
    """Read checkpoint only; never trust prior output as qualified. Restart in a new run."""
    previous=Path(previous).resolve()
    require(previous.is_dir() and previous.name.startswith("run-"),"expected prior run directory")
    require(not (previous/"qualification.json").exists(),"completed run; start a new benchmark normally")
    for p in sorted(previous.glob("checkpoint-*.json"),reverse=True):
        try:
            d=json.loads(p.read_text(encoding="utf-8"))
            if d["status"]=="incomplete" and d["render_authorized"] is False and d["mode"]=="synthetic_runtime":
                return {"previous_run":str(previous),"checkpoint":p.name,"recorded_results":len(d["results"]),"policy":"restart_all_no_reuse"}
        except (ValueError,KeyError,OSError):continue
    raise ValueError("no readable incomplete synthetic benchmark checkpoint")
def run(out,benchmark=False,restart_from=None):
    out=safe_root(out)
    recovery=recover(restart_from) if restart_from else None
    if recovery:require(benchmark and Path(recovery["previous_run"]).parent==out,"restart requires same output root and --benchmark")
    out.mkdir(parents=True,exist_ok=True)
    folder=out/("run-"+uuid.uuid4().hex);folder.mkdir()
    inventory=hw.inventory(folder)
    inventory["legacy_findings"]=inventory["findings"]
    inventory["findings"]=findings_for(inventory)
    inventory["system_recommended_gib"]=5
    inventory["disk_policy"]={"system_min_gib":3,"production_min_gib":30,"system_recommended_gib":5}
    inventory["system_warning"]=inventory["system_disk"]["available"] and inventory["system_disk"]["free_bytes"]<5*hw.GIB
    guard=lambda:disk_ok(inventory["system_disk"]["path"],folder)
    stopped=False
    report={"mode":"synthetic_runtime" if benchmark else "inventory_only","inventory":inventory,"results":[],"recommended_profile":None,"render_authorized":False,"resource_metrics":"wall time and bytes; native Windows CPU times and observed peak working set, optional psutil sampled RSS; sampling may miss final activity; VRAM unavailable; no dependency downloads"}
    report["recovery"]=recovery
    report["status"]="incomplete"
    save_report(folder,report)
    if benchmark and not inventory["findings"]:
        temp=folder/"temp";temp.mkdir();cache=folder/"cache";cache.mkdir();env=dict(os.environ,TEMP=str(temp),TMP=str(temp),TMPDIR=str(temp),XDG_CACHE_HOME=str(cache),HF_HOME=str(cache/"hf"),HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
        for enc in ENCODERS:
            for w,h in SIZES:
                save_report(folder,report)
                r={"encoder":enc,"width":w,"height":h,"status":"not_advertised"}
                report["results"].append(r)
                if stopped or not guard():
                    stopped=True;r["status"]="disk_blocked";continue
                if enc not in inventory["ffmpeg"]["encoders"]:continue
                target=folder/f"{enc}-{w}.mp4"
                metrics={};rc,_,err,elapsed=execute(args_for(inventory["ffmpeg"]["path"],enc,w,h,target),env,guard,metrics=metrics)
                r["resource_samples"]=metrics
                if "cpu_seconds_sampled" in metrics:metrics["average_cpu_percent_sampled"]=100*metrics["cpu_seconds_sampled"]/max(elapsed,0.001)
                if rc==-2:stopped=True
                r.update(elapsed_seconds=elapsed,returncode=rc,status="timeout" if err=="timeout" else "encode_failed",error=err[-4000:])
                if rc:
                    if stopped:r["status"]="disk_blocked"
                    continue
                try:
                    rc,stdout,err,_=execute([inventory["ffprobe"]["path"],"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(target)],env,guard)
                    require(rc==0,"ffprobe failed: "+err)
                    probe=json.loads(stdout);validate_probe(probe,w,h)
                    rc,_,err,_=execute([inventory["ffmpeg"]["path"],"-nostdin","-v","error","-xerror","-i",str(target),"-f","null","-"],env,guard)
                    require(rc==0,"decode failed: "+err)
                    require(guard(),"disk_blocked")
                    r.update(status="pass",bytes=target.stat().st_size,sha256=hashlib.sha256(target.read_bytes()).hexdigest(),probe=probe,filename=target.name,encoding_fps=75/max(elapsed,0.001))
                except (ValueError,KeyError,OSError) as e:
                    if rc==-2 or not guard():stopped=True
                    r.update(status="disk_blocked" if stopped else "validation_failed",error=str(e))
        if not stopped and guard() and sum(r["status"]=="pass" and r["encoder"]=="libx264" for r in report["results"])==2:
            report["recommended_profile"]={"encoder":"libx264","fps":25,"audio":"aac","status":"pending_owner_approval"}
    report["disk_stop"]=stopped or not guard()
    if report["disk_stop"]:report["recommended_profile"]=None
    report["final_disks"]={"system":hw.disk(inventory["system_disk"]["path"]),"production":hw.disk(folder)}
    report["status"]="qualified_pending_review" if report["recommended_profile"] else "blocked_or_not_qualified"
    with (folder/"qualification.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2);f.flush();os.fsync(f.fileno())
    print(json.dumps({"report":str(folder/"qualification.json"),"status":report["status"],"findings":inventory["findings"],"results":[{k:v for k,v in r.items() if k!="probe"} for r in report["results"]]}))
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);p.add_argument("--benchmark",action="store_true");p.add_argument("--restart-from",type=Path);a=p.parse_args();run(a.out,a.benchmark,a.restart_from)
