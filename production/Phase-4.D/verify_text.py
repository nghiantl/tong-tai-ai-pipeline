"""Independent synthetic text video verification, including sampled visibility and safe zones."""
import argparse,json,os,shutil,subprocess
from pathlib import Path
import text_plan as t
import font_gate as f
def probe_ok(p):
    t.check(len(p["streams"])==1,"silent single stream required")
    s=p["streams"][0]
    t.check((s["codec_type"],s["codec_name"],s["width"],s["height"],s["pix_fmt"],s["avg_frame_rate"],int(s["nb_read_frames"]))==("video","h264",1080,1920,"yuv420p","25/1",125),"video format")
    t.check(abs(float(p["format"]["duration"])-5)<=.001,"duration")
def sample_args(ff,p):
    return [ff,"-nostdin","-v","error","-i",str(p),"-map","0:v:0","-vf","select=eq(n\\,0)+eq(n\\,62)+eq(n\\,124),scale=270:480","-fps_mode","passthrough","-c:v","rawvideo","-threads:v","1","-pix_fmt","rgb24","-f","rawvideo","pipe:1"]
def measure(raw):
    t.check(len(raw)==270*480*3,"sample bytes")
    points=[]
    for i in range(0,len(raw),3):
        if min(raw[i:i+3])>=180:points.append((i//3%270,i//3//270))
    return {"count":len(points),"bbox":[min(x for x,y in points),min(y for x,y in points),max(x for x,y in points),max(y for x,y in points)] if points else None}
def visual(c,frames):
    a,m,b=frames
    t.check(m["count"]>=80 and m["bbox"] is not None,"visible middle text")
    for s in frames:
        if s["bbox"]:
            x,y,r,z=s["bbox"];t.check(x>=27 and y>=48 and r<=242 and z<=431,"bright text safe zone")
    x,y,r,z=m["bbox"]
    t.check(abs((y+z)/2-240)<=20,"vertical center")
    if c["align"]=="center":t.check(abs((x+r)/2-135)<=8,"center alignment")
    elif c["align"]=="left":t.check(30<=x<=40,"left alignment")
    else:t.check(229<=r<=241,"right alignment")
    if c["fade"]:t.check(a["count"]<=m["count"]*.05 and b["count"]<=m["count"]*.05,"fade endpoints")
    else:t.check(all(abs(s["count"]-m["count"])<=max(12,m["count"]*.12) for s in (a,b)),"static visibility")
def verify(path):
    path=Path(path).resolve();folder=path.parent
    d=json.loads(path.read_text(encoding="utf-8"))
    t.check(d["mode"]=="synthetic_only" and d["render_authorized"] is False and d["status"]=="synthetic_pass_pending_visual_review","report state")
    t.check(d["policy"]=={"system_min_gib":3,"production_min_gib":30} and d["encoder"] in t.ENCODERS,"policy")
    for name in ("font.ttf","OFL.txt","temp"):
        t.check((folder/name).resolve().parent==folder,"contained inputs")
    font=f.inspect(folder/"font.ttf",folder/"OFL.txt",d["font"]["source"])
    t.check(font==d["font"],"font evidence")
    rt=d["runtime"];ff=shutil.which("ffmpeg");fp=shutil.which("ffprobe")
    t.check(ff and fp and t.sha(ff)==rt["ffmpeg_sha256"] and t.sha(fp)==rt["ffprobe_sha256"],"binary identity")
    key=t.digest([rt["ffmpeg_sha256"],rt["ffprobe_sha256"],font,*[t.sha(Path(__file__).with_name(n)) for n in ("text_plan.py","font_gate.py","render_text.py","verify_text.py")],"text-v1"])
    t.check(key==rt["fingerprint"],"pipeline fingerprint")
    system=Path(os.environ.get("SystemDrive","C:")+"/") if os.name=="nt" else Path("/")
    def call(a):
        t.check(shutil.disk_usage(system).free>=3*1024**3 and shutil.disk_usage(folder).free>=30*1024**3,"disk floor")
        env=dict(os.environ,TEMP=str(folder/"temp"),TMP=str(folder/"temp"),TMPDIR=str(folder/"temp"),XDG_CACHE_HOME=str(folder/"cache"))
        r=subprocess.run(a,capture_output=True,timeout=300,env=env)
        t.check(r.returncode==0,f"media validation failed ({r.returncode}): "+r.stderr.decode("utf-8","replace")[-4000:])
        return r.stdout
    t.check(len(d["results"])==6,"coverage");samples=[]
    for c,r in zip(t.suite(),d["results"]):
        t.check(r["config"]==c and r["status"]=="pass" and r["key"]==t.digest([c,d["encoder"],key]),"row identity")
        txt=(folder/(c["id"]+".txt")).resolve()
        t.check(txt.parent==folder and txt.read_bytes()==c["text"].encode("utf-8"),"fixture text bytes")
        p=(folder/(c["id"]+".mp4")).resolve()
        t.check(p.parent==folder and p.name==r["filename"] and p.stat().st_size==r["bytes"]>0 and t.sha(p)==r["sha256"],"media identity")
        probe_ok(r["probe"]);probe_ok(json.loads(call([fp,"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(p)])))
        call([ff,"-nostdin","-v","error","-xerror","-i",str(p),"-f","null","-"])
        raw=call(sample_args(ff,p));size=270*480*3;t.check(len(raw)==size*3,"three samples required")
        measures=[measure(raw[i*size:(i+1)*size]) for i in range(3)];visual(c,measures)
        samples.append({"id":c["id"],"samples":measures})
    return {"errors":0,"clips":6,"frames":750,"sample_checks":18,"render_authorized":False,"visual_review_required":True,"samples":samples}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--report",type=Path,required=True);a=p.parse_args();print(json.dumps(verify(a.report)))
