"""Synthetic-only encoder qualification. No film inputs, downloads or deletion."""
import argparse, importlib.util, json, os, subprocess, time, uuid, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location("hw",ROOT/"production/Phase-3.I/hardware-preflight.py")
hw=importlib.util.module_from_spec(s);s.loader.exec_module(hw)
ENCODERS=("libx264","h264_qsv","h264_amf")
SIZES=((720,1280),(1080,1920))
FPS=25
SECONDS=3
def require(ok,msg):
    if not ok:raise ValueError(msg)
def safe_root(path):
    p=Path(path).resolve()
    require(p!=ROOT and ROOT not in p.parents or p.parent==ROOT and p.name=="phase4a-local","use external dedicated directory or phase4a-local")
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
def execute(args,env):
    start=time.monotonic()
    try:
        p=subprocess.run(args,env=env,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=180)
        return p.returncode,p.stdout,p.stderr,time.monotonic()-start
    except (OSError,subprocess.TimeoutExpired) as e:return -1,"",str(e),time.monotonic()-start
def run(out,benchmark=False):
    out=safe_root(out);out.mkdir(parents=True,exist_ok=True)
    folder=out/("run-"+uuid.uuid4().hex);folder.mkdir()
    inventory=hw.inventory(folder)
    report={"mode":"synthetic_runtime" if benchmark else "inventory_only","inventory":inventory,"results":[],"recommended_profile":None,"render_authorized":False,"resource_metrics":"wall time and output bytes measured; CPU utilization and peak RAM/VRAM not measured"}
    if benchmark and not inventory["findings"]:
        temp=folder/"temp";temp.mkdir();env=dict(os.environ,TEMP=str(temp),TMP=str(temp),TMPDIR=str(temp))
        for enc in ENCODERS:
            for w,h in SIZES:
                r={"encoder":enc,"width":w,"height":h,"status":"not_advertised"}
                report["results"].append(r)
                if enc not in inventory["ffmpeg"]["encoders"]:continue
                if not hw.disk(folder)["available"] or hw.disk(folder)["free_bytes"]<30*hw.GIB or hw.disk(inventory["system_disk"]["path"])["free_bytes"] is None or hw.disk(inventory["system_disk"]["path"])["free_bytes"]<15*hw.GIB:
                    r["status"]="disk_blocked";continue
                target=folder/f"{enc}-{w}.mp4"
                rc,_,err,elapsed=execute(args_for(inventory["ffmpeg"]["path"],enc,w,h,target),env)
                r.update(elapsed_seconds=elapsed,returncode=rc,status="encode_failed",error=err[-4000:])
                if rc:continue
                try:
                    rc,stdout,err,_=execute([inventory["ffprobe"]["path"],"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(target)],env)
                    require(rc==0,"ffprobe failed: "+err)
                    probe=json.loads(stdout);validate_probe(probe,w,h)
                    rc,_,err,_=execute([inventory["ffmpeg"]["path"],"-nostdin","-v","error","-xerror","-i",str(target),"-f","null","-"],env)
                    require(rc==0,"decode failed: "+err)
                    r.update(status="pass",bytes=target.stat().st_size,sha256=hashlib.sha256(target.read_bytes()).hexdigest(),probe=probe,filename=target.name,encoding_fps=75/max(elapsed,0.001))
                except (ValueError,KeyError,OSError) as e:r.update(status="validation_failed",error=str(e))
        if sum(r["status"]=="pass" and r["encoder"]=="libx264" for r in report["results"])==2:
            report["recommended_profile"]={"encoder":"libx264","fps":25,"audio":"aac","status":"pending_owner_approval"}
    report["status"]="qualified_pending_review" if report["recommended_profile"] else "blocked_or_not_qualified"
    (folder/"qualification.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps({"report":str(folder/"qualification.json"),"status":report["status"],"findings":inventory["findings"],"results":[{k:v for k,v in r.items() if k!="probe"} for r in report["results"]]}))
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);p.add_argument("--benchmark",action="store_true");a=p.parse_args();run(a.out,a.benchmark)
