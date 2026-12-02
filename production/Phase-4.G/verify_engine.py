"""Independent synthetic media and scheduler validation."""
import argparse,json,math,os,shutil,struct,subprocess,time
from pathlib import Path
import engine_plan as p
POLICY={"system_min_gib":3,"production_min_gib":30,"parallel_tasks":1,"timeout_seconds":120,"max_attempts":3}
def probe_ok(doc,t):
    p.authorize(t);n=t["frames"];streams=doc["streams"];lip=t["technique"]=="lip_sync"
    p.require(len(streams)==(2 if lip else 1),"stream count")
    v=next(s for s in streams if s["codec_type"]=="video")
    p.require((v["codec_name"],v["width"],v["height"],v["pix_fmt"],v["avg_frame_rate"],int(v["nb_read_frames"]))==("h264",320,568,"yuv420p","25/1",n),"video format")
    p.require(abs(float(v["start_time"]))<=.001 and abs(float(v["duration"])-n/25)<=.001,"video timing")
    p.require(abs(float(doc["format"]["duration"])-n/25)<=.002,"container duration")
    if lip:
        a=next(s for s in streams if s["codec_type"]=="audio")
        p.require((a["codec_name"],a["sample_rate"],a["channels"])==("aac","24000",1),"audio format")
        p.require(abs(float(a["start_time"]))<=.001 and abs(float(a["duration"])-n/25)<=.002,"audio timing")
def red_bbox(raw,w):
    pts=[(i%w,i//w) for i,(r,g,b) in enumerate(zip(raw[0::3],raw[1::3],raw[2::3])) if r>=150 and r>=g+80 and r>=b+80]
    p.require(bool(pts),"red object missing")
    return [min(x for x,y in pts),min(y for x,y in pts),max(x for x,y in pts),max(y for x,y in pts)]
def check_geometry(t,raw,audio=None):
    w,h=160,284;size=w*h*3;n=t["frames"];tech=t["technique"]
    p.require(len(raw)==n*size,"all-frame decode")
    result={"frames":n,"geometry_errors":0}
    for i in range(n):
        frame=raw[i*size:(i+1)*size]
        if tech in ("motion_2_5d","image_to_video"):
            x,y,z,b=red_bbox(frame,w)
            ex=(40+120*i/(n-1))/2 if tech=="motion_2_5d" else 68
            ey=110 if tech=="motion_2_5d" else (100+160*i/(n-1))/2
            p.require(abs(x-ex)<=2 and abs(y-ey)<=2 and 22<=z-x+1<=26 and 22<=b-y+1<=26,"trajectory")
        elif tech=="text_overlay":
            for x,y,width in ((30,110,100),(40,125,80),(50,140,60)):
                j=(y+3)*w*3+(x+width//2)*3
                p.require(min(frame[j:j+3])>=200,"layout bar")
            j=20*w*3+20*3;p.require(max(frame[j:j+3])<100,"layout background")
        else:
            p.require(audio is not None and n*1920<=len(audio)<=n*1920+2048 and len(audio)%2==0,"audio length")
            x,y,z,b=red_bbox(frame,w)
            p.require(abs(x-56)<=2 and abs(y-140)<=2 and 46<=z-x+1<=50,"mouth position")
            opened=18<=b-y+1<=22;closed=3<=b-y+1<=5
            p.require(opened or closed,"mouth geometry")
            values=[x[0]/32768 for x in struct.iter_unpack("<h",audio[i*1920+480:i*1920+1440])]
            rms=math.sqrt(sum(x*x for x in values)/len(values));expected=10<=i<40
            p.require(opened==expected and (.07<=rms<=.20 if expected else rms<=.02),"AV mismatch")
    if tech=="lip_sync":result.update(active_frames=30,silent_frames=n-30,av_mismatches=0)
    return result
def media(ff,fp,path,t,env,guard):
    p.authorize(t)
    def call(args):
        p.require(guard(),"disk floor")
        with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env) as proc:
            end=time.monotonic()+120
            try:
                while True:
                    p.require(guard(),"disk floor");p.require(time.monotonic()<end,"validation timeout")
                    try:data,err=proc.communicate(timeout=.25);break
                    except subprocess.TimeoutExpired:continue
            finally:
                if proc.poll() is None:proc.kill();proc.communicate()
            p.require(proc.returncode==0,"media decode: "+err.decode("utf-8","replace")[-2000:])
            return data
    probe=json.loads(call([fp,"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(path)]));probe_ok(probe,t)
    base=[ff,"-nostdin","-v","error","-xerror","-i",str(path)]
    call(base+["-f","null","-"])
    raw=call(base+["-map","0:v:0","-vf","scale=160:284","-fps_mode","passthrough","-c:v","rawvideo","-threads:v","1","-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
    audio=call(base+["-map","0:a:0","-ac","1","-ar","24000","-f","s16le","pipe:1"]) if t["technique"]=="lip_sync" else None
    return {"probe":probe,**check_geometry(t,raw,audio)}
def stable_qa(qa):
    # FFprobe reports the path supplied at invocation, not a media property.
    # Keep every other field, including stream metadata, timing and geometry.
    import copy
    result=copy.deepcopy(qa)
    result["probe"]["format"].pop("filename",None)
    return result
def verify(report):
    path=Path(report).resolve();folder=path.parent;d=p.load(path)
    p.require(d["mode"]=="synthetic_engine_only" and d["status"]=="synthetic_pass_pending_owner_review" and d["render_authorized"] is False and d["production_tasks_executed"]==0 and d["neural"] is False and d["policy"]==POLICY,"report gate")
    ff=shutil.which("ffmpeg");fp=shutil.which("ffprobe");p.require(ff and fp,"FFmpeg")
    rt=d["runtime"];finger=p.fingerprint(ff,fp)
    p.require(rt["fingerprint"]==finger and rt["ffmpeg_sha256"]==p.sha(ff) and rt["ffprobe_sha256"]==p.sha(fp),"runtime fingerprint")
    for name in ("temp","cache"):
        x=(folder/name).resolve();p.require(x.parent==folder and x.is_dir(),"contained runtime dirs")
    system=Path(os.environ.get("SystemDrive","C:")+"/") if os.name=="nt" else Path("/")
    guard=lambda:shutil.disk_usage(system).free>=3*1024**3 and shutil.disk_usage(folder).free>=30*1024**3
    env=dict(os.environ,TEMP=str(folder/"temp"),TMP=str(folder/"temp"),TMPDIR=str(folder/"temp"),XDG_CACHE_HOME=str(folder/"cache"),HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
    rows=d["tasks"];p.require(len(rows)==8,"task coverage");completed={};results=[]
    for t,r in zip(p.fixtures(),rows):
        sid=t["task_id"];p.require(r["task"]==t and r["route"]==p.authorize(t),"fixture identity")
        expected="failed" if sid=="SYN-FAIL" else "blocked" if sid=="SYN-DEPENDENT" else "completed"
        p.require(r["state"]==expected and r["history"][0]=="planned" and r["history"][-1]==expected,"state")
        transitions={"planned":{"queued","blocked"},"queued":{"running","validating"},"running":{"validating","failed"},"validating":{"completed","failed"},"failed":{"queued"}}
        p.require(all(b in transitions.get(a,set()) for a,b in zip(r["history"],r["history"][1:])),"history")
        p.require(r["attempts"]==len(r["attempt_log"])==r["history"].count("running"),"attempt count")
        p.require(r["attempts"]==(0 if r["cache_hit"] or expected=="blocked" else 2 if sid=="SYN-RETRY" else 3 if sid=="SYN-FAIL" else 1),"expected retry count")
        p.require(not r["cache_hit"] or t["fault"] is None,"fault cache prohibited")
        target=(folder/(sid+".mp4")).resolve();p.require(target.parent==folder,"media containment")
        if expected=="blocked":
            p.require(any(completed.get(dep)!="completed" for dep in t["dependencies"]) and not target.exists(),"dependency blocking")
        else:
            p.require(all(completed.get(dep)=="completed" for dep in t["dependencies"]) and r["key"]==p.digest([t,finger]),"dependency/key")
            if expected=="completed":
                p.require(target.name==r["filename"] and target.stat().st_size==r["bytes"]>0 and p.sha(target)==r["sha256"],"media identity")
                fresh=media(ff,fp,target,t,env,guard);p.require(stable_qa(fresh)==stable_qa(r["qa"]),f"fresh QA differs: {sid}")
                results.append({"task_id":sid,"frames":fresh["frames"],"cache_hit":r["cache_hit"]})
            else:p.require(not target.exists() and all(a["error"]=="injected_fixture_failure" for a in r["attempt_log"]),"expected injected failure")
        if sid=="SYN-RETRY":p.require(r["attempt_log"][0]["error"]=="injected_fixture_failure","expected first failure")
        completed[sid]=expected
    p.require(d["progress"]["terminal"]==8 and d["progress"]["total"]==8 and d["progress"]["percent"]==100 and d["progress"]["eta_seconds"]==0,"progress")
    return {"errors":0,"completed":6,"expected_failed":1,"dependency_blocked":1,"frames":sum(x["frames"] for x in results),"cache_hits":sum(x["cache_hit"] for x in results),"production_tasks_executed":0,"render_authorized":False,"results":results}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--report",type=Path,required=True);x=a.parse_args();print(json.dumps(verify(x.report)))
