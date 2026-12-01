"""Deterministic synthetic camera configuration. No production media input."""
import math,json,hashlib
FPS=25
W,H=1080,1920
EFFECTS=("zoom_in","zoom_out","pan","tilt","parallax","hold")
ENCODERS=("libx264","h264_qsv","h264_amf")
def check(ok,msg):
    if not ok:raise ValueError(msg)
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def frames(seconds):
    n=seconds*FPS
    check(type(seconds) in (int,float) and math.isfinite(n) and 1<=seconds<=180 and abs(n-round(n))<1e-7,"duration must align to 25fps")
    return round(n)
def config(effect,seconds=3):
    check(effect in EFFECTS,"effect")
    poses={"zoom_in":((1,0.5,0.5),(1.12,.5,.5)),"zoom_out":((1.12,.5,.5),(1,.5,.5)),"pan":((1.15,.25,.5),(1.15,.75,.5)),"tilt":((1.15,.5,.25),(1.15,.5,.75)),"parallax":((1,.5,.5),(1,.5,.5)),"hold":((1,.5,.5),(1,.5,.5))}
    return {"effect":effect,"seconds":seconds,"frames":frames(seconds),"resolution":[W,H],"fps":FPS,"easing":"smoothstep","keyframes":[{"frame":i,"zoom":p[0],"x":p[1],"y":p[2]} for i,p in zip((0,frames(seconds)-1),poses[effect])],"subject_box":[.35,.30,.65,.70],"layers":[{"id":"background","depth":0,"shift":0},{"id":"midground","depth":.5,"shift":24},{"id":"foreground","depth":1,"shift":48}] if effect=="parallax" else []}
def pose(c,i):
    a,b=c["keyframes"];t=i/(c["frames"]-1);t=t*t*(3-2*t) if c["easing"]=="smoothstep" else t
    return tuple(a[k]+(b[k]-a[k])*t for k in ("zoom","x","y"))
def validate(c):
    check(c["effect"] in EFFECTS and c["fps"]==FPS and c["resolution"]==[W,H] and c["frames"]==frames(c["seconds"]),"format")
    check(c["easing"] in ("linear","smoothstep") and len(c["keyframes"])==2,"keyframes")
    check([k["frame"] for k in c["keyframes"]]==[0,c["frames"]-1],"keyframe bounds")
    l,t,r,b=c["subject_box"];check(0<=l<r<=1 and 0<=t<b<=1,"subject box")
    for k in c["keyframes"]:check(1<=k["zoom"]<=1.25 and 0<=k["x"]<=1 and 0<=k["y"]<=1,"camera bounds")
    for i in range(c["frames"]):
        z,x,y=pose(c,i);left=(1-1/z)*x;top=(1-1/z)*y
        check(left+.02<=l and top+.02<=t and r<=left+1/z-.02 and b<=top+1/z-.02,"subject crop")
    if c["effect"]=="parallax":
        check(c["layers"]==config("parallax",c["seconds"])["layers"],"required synthetic depth layers")
        check(l>=.02 and r+48/W<=.98,"foreground safe zone")
    else:check(not c["layers"],"unexpected layers")
    return c
def suite():return [config(e,1 if e=="pan" else 9 if e=="hold" else 3) for e in EFFECTS]
def plan(manifest):
    rows=manifest["shots"];check(len(rows)==460 and len({r["shot_id"] for r in rows})==460,"coverage")
    counts={k:sum(r["technique"]==k for r in rows) for k in ("motion_2_5d","image_to_video","lip_sync","text_overlay")}
    check(counts=={"motion_2_5d":295,"image_to_video":94,"lip_sync":70,"text_overlay":1},"techniques")
    out=[]
    for r in rows:
        check(r["status"]=="planned_blocked" and r["blockers"] and r["input_key"]==digest({k:v for k,v in r.items() if k!="input_key"}),"source identity/gate")
        if r["technique"]=="motion_2_5d":
            check(r["resolution"]==[W,H] and r["aspect_ratio"]=="9:16" and r["end"]-r["start"]==r["duration"],"source format")
            out.append({"shot_id":r["shot_id"],"input_key":r["input_key"],"duration":r["duration"],"frames":frames(r["duration"]),"state":"blocked","blockers":r["blockers"]+["approved_shot_image_missing","motion_direction_review_required","subject_box_review_required","visual_qa_required"],"effect":None})
    return {"mode":"planning_only","manifest_sha256":digest(manifest),"plans":out,"render_authorized":False,"render_ready":0}

if __name__=="__main__":
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser();p.add_argument("--manifest",type=Path,required=True);a=p.parse_args()
    report=plan(json.loads(a.manifest.read_text(encoding="utf-8")))
    print(json.dumps({"plans":len(report["plans"]),"render_authorized":False,"render_ready":0,"manifest_sha256":report["manifest_sha256"]}))
