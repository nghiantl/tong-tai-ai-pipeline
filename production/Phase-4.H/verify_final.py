"""Independent final synthetic assembly QA, including every frame and PCM window."""
import argparse,json,math,os,shutil,struct,subprocess,time,wave
from pathlib import Path
import qualification as h
from qualification import p
def check_probe(d):
    p.require(len(d["streams"])==2,"stream count")
    v=next(x for x in d["streams"] if x["codec_type"]=="video")
    a=next(x for x in d["streams"] if x["codec_type"]=="audio")
    p.require((v["codec_name"],v["width"],v["height"],v["pix_fmt"],v["avg_frame_rate"],int(v["nb_read_frames"]),v.get("sample_aspect_ratio"))==("h264",1080,1920,"yuv420p","25/1",750,"1:1"),"video format")
    p.require((a["codec_name"],a["sample_rate"],a["channels"])==("aac","24000",1),"audio format")
    p.require(all(abs(float(x["start_time"]))<=.001 and abs(float(x["duration"])-30)<=.001 for x in (v,a)) and abs(float(d["format"]["duration"])-30)<=.001,"stream timing")
def call(args,env,guard):
    p.require(guard(),"disk floor")
    with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env) as proc:
        end=time.monotonic()+300
        try:
            while True:
                p.require(guard() and time.monotonic()<end,"disk floor or timeout")
                try:raw,err=proc.communicate(timeout=.25);break
                except subprocess.TimeoutExpired:continue
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()
        p.require(proc.returncode==0,"decode failed: "+err.decode("utf-8","replace")[-2000:])
        return raw
def active_frames():
    return {i for r in h.timeline() for a,b in r["active_windows"] for i in range(a,b)}
def audio_check(pcm,decoded=False):
    p.require(len(pcm)%2==0 and 1440000<=len(pcm)<=1440000+(2048 if decoded else 0),"PCM length")
    active=active_frames();peak=max(abs(x[0]) for x in struct.iter_unpack("<h",pcm))
    p.require(peak<=23170,"audio peak/headroom")
    for i in range(750):
        values=[x[0]/32768 for x in struct.iter_unpack("<h",pcm[i*1920+480:i*1920+1440])]
        rms=math.sqrt(sum(x*x for x in values)/len(values))
        p.require(.07<=rms<=.20 if i in active else rms<=(.02 if decoded else 0),f"audio timeline frame {i}")
    return {"active_frames":len(active),"silent_frames":750-len(active),"peak_pcm":peak}
def read_wav(path,n):
    with wave.open(str(path),"rb") as w:
        p.require((w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getcomptype(),w.getnframes())==(1,2,24000,"NONE",n),"WAV format")
        return w.readframes(n)
def media(folder,d,ff,fp,env,guard):
    folder=Path(folder).resolve();root=folder.parent
    p.require(d["mode"]=="integrated_synthetic_only" and d["render_authorized"] is False and d["production_tasks_executed"]==0 and d["neural"] is False,"authorization")
    p.require(d["timeline"]==h.timeline() and len(d["selected"])==8,"timeline")
    target=folder/"synthetic-30s.mp4";wav=folder/"timeline.wav"
    p.require(target.resolve().parent==folder and wav.resolve().parent==folder,"output containment")
    p.require(d["output"]["filename"]==target.name and target.stat().st_size==d["output"]["bytes"]>0 and p.sha(target)==d["output"]["sha256"],"output integrity")
    p.require(d["audio"]["filename"]==wav.name and p.sha(wav)==d["audio"]["sha256"],"WAV integrity")
    probe=json.loads(call([fp,"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(target)],env,guard));check_probe(probe)
    prefix=[ff,"-nostdin","-v","error","-xerror","-i",str(target)]
    call(prefix+["-f","null","-"],env,guard)
    def pixels(path):
        return call([ff,"-nostdin","-v","error","-xerror","-i",str(path),"-map","0:v:0","-vf","scale=108:192","-fps_mode","passthrough","-c:v","rawvideo","-threads:v","1","-pix_fmt","rgb24","-f","rawvideo","pipe:1"],env,guard)
    raw=pixels(target);size=108*192*3;p.require(len(raw)==750*size,"decoded frame count")
    pcm=read_wav(wav,720000);expected=bytearray();max_mae=0
    p.require(len(d["routes"])==4,"route count")
    route_reports={}
    for route,r in zip(h.ROUTES,d["routes"]):
        name,phase,runner,validator,report_name,status=route
        x=Path(r["report"]).resolve()
        p.require(r["route"]==name and r["state"]=="completed" and 1<=r["attempts"]<=3 and x.parent.parent==root/("renderer-"+name) and x.name==report_name and p.sha(x)==r["report_sha256"],"route identity")
        z=p.load(x);p.require(z["status"]==status and z["render_authorized"] is False and len(z["results"])==6,"source gate")
        p.require(r["verification"]["errors"]==0 and r["verification"]["clips"]==6 and r["verification"]["render_authorized"] is False,"source QA")
        route_reports[name]=(x,z)
    for row,selected in zip(h.timeline(),d["selected"]):
        p.require(all(selected[k]==v for k,v in row.items()),"selected timeline")
        x,z=route_reports[row["route"]]
        src=next(r for r in z["results"] if r["config"].get("id",r["config"].get("effect"))==row["fixture"])
        path=Path(selected["path"]).resolve()
        p.require(path.parent==x.parent and path.name==src["filename"] and p.sha(path)==src["sha256"]==selected["sha256"],"source identity")
        source=pixels(path);p.require(len(source)==row["frames"]*size,"source frames")
        for i in range(row["frames"]):
            a=source[i*size:(i+1)*size];offset=(row["start_frame"]+i)*size;b=raw[offset:offset+size]
            mae=sum(abs(x-y) for x,y in zip(a,b))/size
            p.require(mae<=5.0,"frame mismatch at "+str(row["start_frame"]+i));max_mae=max(max_mae,mae)
        n=row["frames"]*960
        if row["route"]=="lip":
            w=Path(selected["wav"]).resolve()
            p.require(w.parent==x.parent and w.name==src["wav_filename"] and p.sha(w)==src["wav_sha256"]==selected["wav_sha256"],"source WAV identity")
            expected.extend(read_wav(w,n))
        else:
            p.require(selected["wav"] is None and selected["wav_sha256"] is None,"unexpected audio");expected.extend(bytes(n*2))
    p.require(bytes(expected)==pcm,"PCM assembly differs")
    decoded=call(prefix+["-map","0:a:0","-ac","1","-ar","24000","-f","s16le","pipe:1"],env,guard)
    a=audio_check(pcm);b=audio_check(decoded,True)
    return {"errors":0,"frames":750,"duration":30,"shots":8,"route_clips":24,"samples":720000,"max_frame_mae":round(max_mae,6),"pcm":a,"aac":b,"render_authorized":False}
def verify(path):
    path=Path(path).resolve();folder=path.parent;d=p.load(path)
    p.require(d["status"]=="synthetic_pass_pending_owner_review","report status")
    ff=shutil.which("ffmpeg");fp=shutil.which("ffprobe");p.require(ff and fp,"FFmpeg required")
    text=next(r for r in d["routes"] if r["route"]=="text")
    fontdir=Path(text["report"]).resolve().parent
    p.require(fontdir.parent==folder.parent/"renderer-text","font location")
    rt=d["runtime"];p.require(h.fingerprint(ff,fp,fontdir/"font.ttf",fontdir/"OFL.txt",rt["source"])==rt["fingerprint"],"runtime fingerprint")
    system=Path(os.environ.get("SystemDrive","C:")+"/") if os.name=="nt" else Path("/")
    guard=lambda:shutil.disk_usage(system).free>=3*1024**3 and shutil.disk_usage(folder).free>=30*1024**3
    for name in ("temp","cache"):p.require((folder/name).resolve().parent==folder and (folder/name).is_dir(),"contained temp/cache")
    env=dict(os.environ,TEMP=str(folder/"temp"),TMP=str(folder/"temp"),TMPDIR=str(folder/"temp"),HF_HOME=str(folder/"cache"),XDG_CACHE_HOME=str(folder/"cache"),HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
    fresh=media(folder,d,ff,fp,env,guard);p.require(fresh==d["final_qa"],"fresh final QA differs")
    return fresh
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--report",type=Path,required=True);x=a.parse_args();print(json.dumps(verify(x.report)))
