"""Independent verification of synthetic motion clips; no production authorization."""
import argparse,hashlib,json,math,os,subprocess,shutil
from pathlib import Path
EFFECTS=("zoom_in","zoom_out","pan","tilt","parallax","hold")
FRAMES=(75,75,25,75,75,225)
def check(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def probe_ok(p,n):
    check(len(p["streams"])==1,"expected silent video only")
    s=p["streams"][0]
    check((s["codec_type"],s["codec_name"],s["width"],s["height"],s["pix_fmt"],s["avg_frame_rate"],int(s["nb_read_frames"]))==("video","h264",1080,1920,"yuv420p","25/1",n),"video format/frame count")
    check(abs(float(p["format"]["duration"])-n/25)<=.001,"duration")
    check(s.get("sample_aspect_ratio") in ("1:1",None),"sample aspect")
def measure(raw):
    # RGB pixels at 270x480, synthetic red/blue rectangles only.
    check(len(raw)==270*480*3,"sample size")
    boxes=[]
    for color in (0,2):
        xs=[];ys=[]
        for i in range(0,len(raw),3):
            rgb=raw[i:i+3]
            if rgb[color]>100 and rgb[color]>max(rgb[j] for j in range(3) if j!=color)+50:
                xs.append((i//3)%270);ys.append((i//3)//270)
        boxes.append([min(xs),min(ys),max(xs),max(ys)] if xs else None)
    return boxes
def visual_check(effect,a,b):
    red1,blue1=a;red2,blue2=b
    check(red1 is not None and red2 is not None,"missing subject")
    for x,y,r,s in (red1,red2):check(x>=5 and y>=9 and r<=264 and s<=470,"subject clipped")
    w=lambda v:v[2]-v[0]+1
    cx=lambda v:(v[0]+v[2])/2
    cy=lambda v:(v[1]+v[3])/2
    if effect=="zoom_in":check(w(red2)>w(red1)+4,"zoom in")
    elif effect=="zoom_out":check(w(red1)>w(red2)+4,"zoom out")
    elif effect=="pan":check(cx(red1)-cx(red2)>8,"pan direction")
    elif effect=="tilt":check(cy(red1)-cy(red2)>12,"tilt direction")
    elif effect=="hold":check(max(abs(x-y) for x,y in zip(red1,red2))<=2,"hold moved")
    elif effect=="parallax":
        check(blue1 is not None and blue2 is not None,"missing midground")
        check(abs(cx(red2)-cx(red1)-12)<=2 and abs(cx(blue2)-cx(blue1)-6)<=2,"different layer shifts")
    else:raise ValueError("effect")
def sample_args(ff,p,n):
    return [ff,"-nostdin","-v","error","-i",str(p),"-map","0:v:0","-vf",f"select=eq(n\\,0)+eq(n\\,{n//2})+eq(n\\,{n-1}),scale=270:480","-fps_mode","passthrough","-c:v","rawvideo","-threads:v","1","-pix_fmt","rgb24","-f","rawvideo","pipe:1"]
def verify(path,runner=subprocess.run):
    path=path.resolve();folder=path.parent
    d=json.loads(path.read_text(encoding="utf-8"))
    check(d["mode"]=="synthetic_only" and d["render_authorized"] is False and d["status"]=="synthetic_pass_pending_visual_review","report state")
    check(d["encoder"] in ("libx264","h264_qsv","h264_amf") and d["policy"]=={"system_min_gib":3,"production_min_gib":30},"policy")
    rt=d["runtime"];ff=shutil.which("ffmpeg");fp=shutil.which("ffprobe")
    check(ff and fp and sha(Path(ff))==rt["ffmpeg_sha256"] and sha(Path(fp))==rt["ffprobe_sha256"],"runtime binary mismatch")
    check(rt["fingerprint"]==digest([rt["ffmpeg_sha256"],rt["ffprobe_sha256"],sha(Path(__file__).with_name("render_motion.py")),sha(Path(__file__).with_name("motion.py")),sha(Path(__file__)), "synthetic-v2"]),"pipeline fingerprint")
    rows=d["results"];check(len(rows)==6,"coverage")
    system=Path(os.environ.get("SystemDrive","C:")+"/") if os.name=="nt" else Path("/")
    def call(a):
        check(shutil.disk_usage(system).free>=3*1024**3 and shutil.disk_usage(folder).free>=30*1024**3,"disk floor")
        env=dict(os.environ,TEMP=str(folder/"temp"),TMP=str(folder/"temp"),TMPDIR=str(folder/"temp"))
        result=runner(a,capture_output=True,timeout=300,env=env)
        check(result.returncode==0,f"media verification failed (exit {result.returncode}): "+result.stderr.decode("utf-8","replace")[-4000:])
        return result.stdout
    for row,e,n in zip(rows,EFFECTS,FRAMES):
        c=row["config"];check(c["effect"]==e and c["frames"]==n and c["seconds"]==n/25 and row["status"]=="pass","row coverage")
        check(row["key"]==digest([c,d["encoder"],rt["fingerprint"]]),"cache key")
        p=(folder/(e+".mp4")).resolve()
        check(p.parent==folder and row["filename"]==p.name and p.stat().st_size==row["bytes"]>0 and sha(p)==row["sha256"],"media identity")
        probe_ok(row["probe"],n)
        probe_ok(json.loads(call([fp,"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(p)])),n)
        call([ff,"-nostdin","-v","error","-xerror","-i",str(p),"-f","null","-"])
        raw=call(sample_args(ff,p,n))
        size=270*480*3;check(len(raw)==3*size,"sample count")
        a,mid,b=[measure(raw[i*size:(i+1)*size]) for i in range(3)]
        visual_check(e,a,b)
        check(mid[0] is not None,"midpoint subject missing")
        for k in range(4):check(min(a[0][k],b[0][k])-3<=mid[0][k]<=max(a[0][k],b[0][k])+3,"midpoint bounds")
    return {"errors":0,"clips":6,"frames":550,"motion_endpoint_checks":6,"render_authorized":False,"visual_review_required":True}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--report",type=Path,required=True);a=p.parse_args();print(json.dumps(verify(a.report)))
