"""Independent geometric mock validation; no renderer imports or neural claims."""
import argparse,json,os,shutil,subprocess
from pathlib import Path
import i2v_plan as p
def probe_ok(doc,n):
    p.check(len(doc["streams"])==1,"single silent video required")
    s=doc["streams"][0]
    p.check((s["codec_type"],s["codec_name"],s["width"],s["height"],s["pix_fmt"],s["avg_frame_rate"],int(s["nb_read_frames"]))==("video","h264",1080,1920,"yuv420p","25/1",n),"format or frame count")
    p.check(s.get("sample_aspect_ratio","1:1") in ("1:1","N/A"),"SAR")
    p.check(abs(float(doc["format"]["duration"])-n/25)<=.001,"duration")
def sample_args(ff,path,n):
    return [ff,"-nostdin","-v","error","-xerror","-i",str(path),"-map","0:v:0","-vf",f"select=eq(n\\,0)+eq(n\\,{n//2})+eq(n\\,{n-1}),scale=270:480","-fps_mode","passthrough","-c:v","rawvideo","-threads:v","1","-pix_fmt","rgb24","-f","rawvideo","pipe:1"]
def measure(raw):
    p.check(len(raw)==270*480*3,"sample size")
    xs=[];ys=[]
    for i in range(0,len(raw),3):
        r,g,b=raw[i:i+3]
        if r>=150 and r>=g+80 and r>=b+80:xs.append(i//3%270);ys.append(i//3//270)
    p.check(3200<=len(xs)<=4000,"red square coverage")
    x,y,z,w=min(xs),min(ys),max(xs),max(ys)
    p.check(56<=z-x+1<=64 and 56<=w-y+1<=64,"square size")
    return {"count":len(xs),"bbox":[x,y,z,w],"center":[(x+z)/2,(y+w)/2]}
def visual(c,measures):
    p.validate(c);p.check(len(measures)==3,"three samples")
    dx={"right":240,"left":-160,"down":0,"hold":0}[c["direction"]];dy=200 if c["direction"]=="down" else 0
    n=c["frames"]
    for i,m in zip((0,n//2,n-1),measures):
        t=i/(n-1);x=(280+c["seed"]%40+120+dx*t)/4-.5;y=(700+120+dy*t)/4-.5
        p.check(abs(m["center"][0]-x)<=3 and abs(m["center"][1]-y)<=3,"unexpected sampled trajectory")
        p.check(0<=m["bbox"][0]<m["bbox"][2]<270 and 0<=m["bbox"][1]<m["bbox"][3]<480,"bounds")
    p.check(max(m["count"] for m in measures)-min(m["count"] for m in measures)<=400,"sample area instability")
def verify(report_path):
    path=Path(report_path).resolve();folder=path.parent;d=p.load(path)
    p.check(d["mode"]=="synthetic_mock_only" and d["neural"] is False and d["adapter"]=="geometric-mock-v1" and d["render_authorized"] is False and d["status"]=="mock_pass_pending_visual_review","report gate")
    p.check(d["policy"]=={"system_min_gib":3,"production_min_gib":30,"parallel_tasks":1} and d["encoder"] in ("libx264","h264_qsv","h264_amf"),"policy")
    p.check(len(d["results"])==6,"fixture coverage")
    rt=d["runtime"];ff=shutil.which("ffmpeg");fp=shutil.which("ffprobe")
    p.check(ff and fp and p.sha(ff)==rt["ffmpeg_sha256"] and p.sha(fp)==rt["ffprobe_sha256"],"binary identity")
    key=p.digest([rt["ffmpeg_sha256"],rt["ffprobe_sha256"],*[p.sha(Path(__file__).with_name(n)) for n in ("i2v_plan.py","adapter.py","render_mock.py","verify_mock.py","model-registry.json")],p.sha(p.ROOT/"production/Phase-4.A/qualify.py"),p.sha(p.ROOT/"production/Phase-3.I/hardware-preflight.py"),"mock-v1"])
    p.check(key==rt["fingerprint"],"source fingerprint")
    system=Path(os.environ.get("SystemDrive","C:")+"/") if os.name=="nt" else Path("/")
    for name in ("temp","cache"):
        q=(folder/name).resolve();p.check(q.parent==folder and q.is_dir(),"contained temp/cache required")
    def call(a):
        p.check(shutil.disk_usage(system).free>=3*1024**3 and shutil.disk_usage(folder).free>=30*1024**3,"disk floor")
        env=dict(os.environ,TEMP=str(folder/"temp"),TMP=str(folder/"temp"),TMPDIR=str(folder/"temp"),XDG_CACHE_HOME=str(folder/"cache"),HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
        r=subprocess.run(a,capture_output=True,timeout=300,env=env)
        p.check(r.returncode==0,"media validation failed: "+r.stderr.decode("utf-8","replace")[-3000:])
        return r.stdout
    samples=[]
    for c,r in zip(p.suite(),d["results"]):
        p.check(r["config"]==c and r["status"]=="pass" and r["key"]==p.digest([c,d["encoder"],key]),"fixture identity")
        target=(folder/(c["id"]+".mp4")).resolve()
        p.check(target.parent==folder and target.name==r["filename"] and target.stat().st_size==r["bytes"]>0 and p.sha(target)==r["sha256"],"media identity")
        n=c["frames"];probe_ok(r["probe"],n)
        probe_ok(json.loads(call([fp,"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(target)])),n)
        call([ff,"-nostdin","-v","error","-xerror","-i",str(target),"-f","null","-"])
        raw=call(sample_args(ff,target,n));size=270*480*3
        p.check(len(raw)==3*size,"sample count")
        ms=[measure(raw[i*size:(i+1)*size]) for i in range(3)];visual(c,ms)
        samples.append({"id":c["id"],"samples":ms})
    return {"errors":0,"clips":6,"frames":sum(c["frames"] for c in p.suite()),"sample_checks":18,"neural":False,"render_authorized":False,"visual_review_required":True,"samples":samples}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--report",type=Path,required=True);x=a.parse_args();print(json.dumps(verify(x.report)))
