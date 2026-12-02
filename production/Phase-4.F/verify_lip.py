"""Independent all-frame tone/mouth synchronization checks, not phoneme QA."""
import argparse,json,os,shutil,subprocess,struct,math,wave
from pathlib import Path
import lip_plan as p
def probe_ok(doc,n):
    streams=doc["streams"];p.check(len(streams)==2,"two streams")
    v=next(s for s in streams if s["codec_type"]=="video");a=next(s for s in streams if s["codec_type"]=="audio")
    p.check((v["codec_name"],v["width"],v["height"],v["pix_fmt"],v["avg_frame_rate"],int(v["nb_read_frames"]))==("h264",1080,1920,"yuv420p","25/1",n),"video format")
    p.check((a["codec_name"],a["sample_rate"],a["channels"])==("aac","24000",1),"audio format")
    p.check(all(abs(float(s.get("start_time",0)))<=.001 for s in (a,v)),"stream start")
    p.check(abs(float(doc["format"]["duration"])-n/25)<=.001,"container duration")
    p.check(all(abs(float(s["duration"])-n/25)<=.001 for s in (a,v)),"stream duration")
def wav_ok(path,c):
    with wave.open(str(path),"rb") as w:
        p.check((w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getcomptype(),w.getnframes())==(1,2,24000,"NONE",c["frames"]*960),"synthetic WAV format")
        p.check(w.readframes(w.getnframes())==p.pcm(c),"synthetic PCM identity")
def compare(c,raw_video,raw_audio):
    n=c["frames"];size=120*60*3
    p.check(len(raw_video)==size*n,"video frame coverage")
    # AAC may have decoder tail padding; do not interpret it as timeline speech.
    p.check(n*1920<=len(raw_audio)<=n*1920+2048 and len(raw_audio)%2==0,"decoded audio length")
    active_count=0;max_silent=0.;min_active=None
    for i in range(n):
        frame=raw_video[i*size:(i+1)*size]
        red=sum(1 for r,g,b in zip(frame[0::3],frame[1::3],frame[2::3]) if r>=150 and r>=g+80 and r>=b+80)
        # Crop 240x120 to 120x60; closed bar 12px high, open bar 60px.
        closed=1200<=red<=1700;opened=6500<=red<=7200
        p.check(closed or opened,"invalid mouth geometry")
        pcm=raw_audio[i*1920:(i+1)*1920]
        # Central 20ms avoids AAC transient leakage at fixture boundaries.
        values=[v[0]/32768 for v in struct.iter_unpack("<h",pcm[480:1440])]
        rms=math.sqrt(sum(x*x for x in values)/len(values))
        expected=p.active(c,i);detected=rms>=.04
        p.check(opened==detected==expected,f"AV mismatch frame {i}")
        if expected:
            p.check(.07<=rms<=.20,"active RMS")
            active_count+=1;min_active=rms if min_active is None else min(min_active,rms)
        else:
            p.check(rms<=.02,"silent leakage");max_silent=max(max_silent,rms)
    return {"frames":n,"active_frames":active_count,"silent_frames":n-active_count,"mismatches":0,"min_active_rms":min_active,"max_silent_rms":max_silent}
def verify(path):
    path=Path(path).resolve();folder=path.parent;d=p.load(path)
    p.check(d["mode"]=="synthetic_lipsync_only" and d["neural"] is False and d["adapter"]=="tone-mouth-mock-v1" and d["render_authorized"] is False and d["status"]=="lip_mock_pass_pending_visual_review","report gate")
    p.check(d["policy"]=={"system_min_gib":3,"production_min_gib":30,"parallel_tasks":1} and d["encoder"] in ("libx264","h264_qsv","h264_amf"),"policy")
    p.check(len(d["results"])==6,"fixture coverage")
    rt=d["runtime"];ff=shutil.which("ffmpeg");fp=shutil.which("ffprobe")
    p.check(ff and fp and p.sha(ff)==rt["ffmpeg_sha256"] and p.sha(fp)==rt["ffprobe_sha256"],"binary identity")
    key=p.digest([rt["ffmpeg_sha256"],rt["ffprobe_sha256"],*[p.sha(Path(__file__).with_name(n)) for n in ("lip_plan.py","lip_adapter.py","render_lip.py","verify_lip.py","model-registry.json")],p.sha(p.ROOT/"production/Phase-4.A/qualify.py"),p.sha(p.ROOT/"production/Phase-3.I/hardware-preflight.py"),"lip-v1"])
    p.check(key==rt["fingerprint"],"source fingerprint")
    system=Path(os.environ.get("SystemDrive","C:")+"/") if os.name=="nt" else Path("/")
    for name in ("temp","cache"):
        q=(folder/name).resolve();p.check(q.parent==folder and q.is_dir(),"contained temp/cache required")
    def call(args):
        p.check(shutil.disk_usage(system).free>=3*1024**3 and shutil.disk_usage(folder).free>=30*1024**3,"disk floor")
        env=dict(os.environ,TEMP=str(folder/"temp"),TMP=str(folder/"temp"),TMPDIR=str(folder/"temp"),XDG_CACHE_HOME=str(folder/"cache"),HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
        r=subprocess.run(args,capture_output=True,timeout=300,env=env)
        p.check(r.returncode==0,"media validation failed: "+r.stderr.decode("utf-8","replace")[-2000:]);return r.stdout
    results=[]
    for c,r in zip(p.suite(),d["results"]):
        wav=(folder/(c["id"]+".wav")).resolve();target=(folder/(c["id"]+".mp4")).resolve()
        p.check(wav.parent==target.parent==folder and wav.name==r["wav_filename"] and p.sha(wav)==r["wav_sha256"],"WAV identity")
        wav_ok(wav,c)
        p.check(r["config"]==c and r["status"]=="pass" and r["key"]==p.digest([c,d["encoder"],key,p.sha(wav)]),"fixture key")
        p.check(target.name==r["filename"] and target.stat().st_size==r["bytes"]>0 and p.sha(target)==r["sha256"],"MP4 identity")
        n=c["frames"];probe_ok(r["probe"],n)
        probe_ok(json.loads(call([fp,"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(target)])),n)
        call([ff,"-nostdin","-v","error","-xerror","-i",str(target),"-f","null","-"])
        prefix=[ff,"-nostdin","-v","error","-xerror","-i",str(target)]
        video=call(prefix+["-map","0:v:0","-vf","crop=240:120:420:900,scale=120:60","-fps_mode","passthrough","-c:v","rawvideo","-threads:v","1","-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
        audio=call(prefix+["-map","0:a:0","-ac","1","-ar","24000","-f","s16le","pipe:1"])
        results.append({"id":c["id"],**compare(c,video,audio)})
    return {"errors":0,"clips":6,"frames":sum(x["frames"] for x in results),"active_frames":sum(x["active_frames"] for x in results),"silent_frames":sum(x["silent_frames"] for x in results),"av_mismatches":0,"neural":False,"render_authorized":False,"visual_review_required":True,"results":results}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--report",type=Path,required=True);x=a.parse_args();print(json.dumps(verify(x.report)))
