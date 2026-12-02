"""Read-only I2V plans; no real-media rendering entry point."""
import argparse,hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
COUNTS={"motion_2_5d":295,"image_to_video":94,"lip_sync":70,"text_overlay":1}
def check(ok,msg):
    if not ok:raise ValueError(msg)
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding="utf-8"))
def frames(seconds):
    check(isinstance(seconds,(int,float)) and not isinstance(seconds,bool) and math.isfinite(seconds) and 1<=seconds<=180 and abs(seconds*25-round(seconds*25))<1e-8,"frame aligned duration")
    return round(seconds*25)
def plan(doc,registry,root=ROOT):
    root=Path(root).resolve();rows=doc["shots"];reg={r["id"]:r for r in registry}
    check(len(registry)==len(reg)==204,"asset registry")
    check(len(rows)==len({r["shot_id"] for r in rows})==460,"shot coverage")
    check({k:sum(r["technique"]==k for r in rows) for k in COUNTS}==COUNTS,"technique counts")
    checked=set();plans=[]
    for r in rows:
        check(r["status"]=="planned_blocked" and r["blockers"] and r["input_key"]==digest({k:v for k,v in r.items() if k!="input_key"}),"source gate/key")
        if r["technique"]!="image_to_video":continue
        p=r["prompt"];q=r["shot"];sid=r["shot_id"];n=frames(r["duration"])
        check(r["resolution"]==[1080,1920] and r["aspect_ratio"]=="9:16" and r["end"]-r["start"]==r["duration"],"format/timeline")
        check(p["shot_id"]==sid and p["technique"]==r["technique"] and all(isinstance(p[k],str) and p[k].strip() for k in ("image_prompt","negative_prompt","motion_instruction")),"prompt identity")
        refs=r["references"];check(bool(refs),"references required")
        for a in refs:
            b=reg[a["id"]];check(all(a[k]==b[k] for k in ("id","path","sha256","owner","role")),"reference metadata")
            if a["id"] not in checked:
                path=(root/a["path"]).resolve();check(path.is_relative_to(root) and path.is_file() and sha(path)==a["sha256"],"reference bytes")
                checked.add(a["id"])
        plans.append({"shot_id":sid,"input_key":r["input_key"],"technique":"image_to_video","frames":n,"fps":25,"resolution":[1080,1920],"prompt_sha256":digest(p),"reference_ids":[a["id"] for a in refs],"reference_sha256":digest(refs),"camera_motion":q["camera_movement"],"motion_instruction":p["motion_instruction"],"previous_shot":r["previous_shot"],"short_shot":n<50,"long_shot":n>=125,"review_flags":r["review_flags"],"blockers":list(r["blockers"])+["approved_shot_image_missing","real_i2v_model_not_qualified","identity_and_temporal_qa_pending"],"state":"blocked","adapter":None})
    check(len(plans)==94,"I2V count")
    return {"mode":"planning_only","manifest_sha256":digest(doc),"plans":plans,"references_checked":len(checked),"short_shots":sum(r["short_shot"] for r in plans),"long_shots":sum(r["long_shot"] for r in plans),"render_ready":0,"render_authorized":False}
def suite():
    return [{"id":i,"frames":frames(s),"direction":d,"seed":seed,"fps":25,"resolution":[1080,1920],"mode":"synthetic_mock_only"} for i,s,d,seed in (("short",1,"right",11),("baseline",3,"right",22),("reverse",3,"left",33),("vertical",3,"down",44),("long",7,"right",55),("hold",3,"hold",66))]
def validate(c):check(c in suite(),"exact synthetic fixture required");return c
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--manifest",type=Path,required=True);a=p.parse_args()
    d=plan(load(a.manifest),load(ROOT/"production/Phase-3.A/asset-registry.json"))
    print(json.dumps({k:(len(v) if k=="plans" else v) for k,v in d.items()}))
