"""Generate deterministic shot plans from approved Phase 3.C JSON.
No media generation; timing remains provisional until WAV review."""
import json
from pathlib import Path
from collections import Counter
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BASELINE = "0b60aa6d3eb12c57d9fc291deacf7ee8a5b52c5d"
EPISODES = [f"EP{i:02d}" for i in range(1,12)]
INSERT_WORDS = ("hồ sơ","hợp đồng","điện thoại","vòng cổ","nhẫn","bản vẽ","tài liệu","chiếc hộp","ảnh")
MOVEMENT = ("bước","chạy","ngất","ôm","quỳ","xé","đeo","dắt","khiêu vũ","va ","đứng dậy","bật dậy","trao","rút tay","đặt tay","nắm tay","kéo ghế")
def load(path):
    return json.loads(path.read_text(encoding="utf-8"))
def plan(scene):
    s=scene
    cast=[c["character"] for c in s["visual_cast"]]
    a=s["action"].lower()
    moving=any(w in a for w in MOVEMENT)
    insert=any(w in a for w in INSERT_WORDS)
    axis=s["location"]+": maintain established side; re-establish after location/time change"
    shots=[]
    def add(start,end,kind,visible,focus,indices=(),lip=False,description=""):
        if end<=start: return
        visible=list(dict.fromkeys(visible))
        size={"dialogue":"CU","reaction":"CU","action":"MS","establish":"WS","insert":"ECU","title":"FULL_FRAME"}[kind]
        movement="static" if kind in ("dialogue","insert","title") else ("gentle_follow" if kind=="action" and moving else "slow_push_in")
        technique="lip_sync" if lip else ("image_to_video" if kind=="action" and moving else "motion_2_5d")
        if kind=="title": technique="text_overlay"
        if kind=="dialogue" and not lip: technique="motion_2_5d"
        shots.append({"id":f"{s['id']}-SH{len(shots)+1:02d}","start":start,"end":end,"duration":end-start,"kind":kind,"size":size,"angle":"eye_level" if kind not in ("insert","title") else ("object_level" if kind=="insert" else "straight_on"),"camera_movement":movement,"aspect_ratio":"9:16","resolution":[1080,1920],"visible_cast":visible,"focus":focus,"framing":"Center subject safely; preserve headroom and lower subtitle safe zone." if kind!="title" else "Centered text with safe margins.","axis":axis,"eyeline":"Maintain established opposing eyelines; do not cross axis." if len(cast)>1 else "Keep gaze consistent with action.","dialogue_indices":list(indices),"lip_sync":lip,"technique":technique,"mouth_visibility":"visible" if lip else ("hidden_or_not_speaking" if indices else "not_applicable"),"blocking":[{"character":v,"position":("center" if len(visible)==1 else ("left" if j==0 else "right" if j==1 else "background"))} for j,v in enumerate(visible)],"description":description,"lighting":s["lighting"],"emotion":s["emotion"],"transition":"cut"})
    def silent(start,end,tail=False):
        if end<=start:return
        if tail and moving:
            add(start,end,"action",cast,"action",description="Complete physical action and preserve final pose: "+s["action"])
        elif tail and cast:
            listener=next((c for c in cast if not s["dialogue"] or c!=s["dialogue"][-1]["speaker"]),cast[0])
            add(start,end,"reaction",[listener],listener,description="Hold reaction and final state: "+s["action"])
        elif moving:
            add(start,end,"action",cast,"action",description=s["action"])
        elif insert and s["props"]:
            add(start,end,"insert",[],"registered_props",description="Detail of relevant registered prop; "+s["action"])
        else:
            add(start,end,"establish",cast,"environment",description=s["action"])
    if s["id"]=="EP11-SC18":
        add(170,175,"action",cast,"couple",description="Ôm nhau dưới hoàng hôn; giữ hình kết.")
        add(175,180,"title",[],"tribute",description=s["action"].split("175–180s",1)[-1].strip())
    elif s["dialogue"]:
        cursor=s["start"]
        for i,line in enumerate(s["dialogue"]):
            silent(cursor,line["start"])
            speaker=line["speaker"]
            if s["render_mode"]=="lip_sync" and speaker in cast:
                add(line["start"],line["end"],"dialogue",[speaker],speaker,[i],True,"Visible speaker; "+s["action"])
            else:
                listeners=[c for c in cast if c!=speaker]
                if moving and listeners:
                    add(line["start"],line["end"],"action",listeners,"reaction",[i],False,"Speaker offscreen; show listener and compatible movement only. "+s["action"])
                elif listeners:
                    add(line["start"],line["end"],"reaction",[listeners[0]],listeners[0],[i],False,"Speaker offscreen; hold listener reaction. "+s["action"])
                elif insert and s["props"]:
                    add(line["start"],line["end"],"insert",[],"registered_props",[i],False,"Voice offscreen; show relevant prop. "+s["action"])
                else:
                    add(line["start"],line["end"],"action",cast,"action",[i],False,"Frame from behind or crop mouth; retain voice. "+s["action"])
            cursor=line["end"]
        silent(cursor,s["end"],True)
    elif s["id"]=="EP08-SC18":
        add(s["start"],s["start"]+6,"insert",[],"registered_props",description="Hiện nguyên văn: Cô Hạ, những tài sản này vốn thuộc về gia đình cô.")
        add(s["start"]+6,s["end"],"reaction",cast,"reaction",description="An Nhiên sững sờ; giữ lời trích dẫn trên hình.")
    else:
        mid=s["start"]+5
        if moving:
            add(s["start"],mid,"establish",cast,"environment",description="Establish spatial relation: "+s["action"])
            add(mid,s["end"],"action",cast,"action",description="Complete action and hold final state: "+s["action"])
        elif insert and s["props"]:
            add(s["start"],mid,"insert",[],"registered_props",description=s["action"])
            add(mid,s["end"],"reaction",cast[:1],cast[0] if cast else "environment",description="Hold response: "+s["action"])
        else:
            add(s["start"],mid,"establish",cast,"environment",description=s["action"])
            add(mid,s["end"],"reaction",cast[:1],cast[0] if cast else "environment",description="Hold emotional beat: "+s["action"])
    shots[-1]["transition"]=s["transition"]
    notes=[s["continuity"]["note"]]
    if s["dialogue"]:notes.append("Measure actual WAV before locking cuts; no forced speed-up.")
    if moving and s["dialogue"] and s["render_mode"]!="lip_sync":notes.append("Verify action remains legible when speaking face is hidden; revise shot technique at production gate if needed.")
    if any(q["duration"]<2 for q in shots):notes.append("Short timing slot: check readability and render minimum; combine in edit if necessary without altering approved scene duration.")
    if s["location"]=="LOC-11":notes.append("WARN-06: indoor approved MASTER overrides outdoor wedding description for staging.")
    return {"scene_id":s["id"],"location":s["location"],"visual_cast":s["visual_cast"],"props":s["props"],"start":s["start"],"end":s["end"],"scene_render_mode":s["render_mode"],"dialogue":s["dialogue"],"continuity":s["continuity"],"production_notes":notes,"shots":shots,"status":"planned"}
def build(ep):
    d=load(ROOT/"production"/"Phase-3.C"/ep/"scene-breakdown.json")
    return {"episode":ep,"title":d["title"],"baseline":BASELINE,"aspect_ratio":"9:16","scenes":[plan(s) for s in d["scenes"]]}
def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--write",action="store_true")
    args=p.parse_args()
    totals=Counter()
    for ep in EPISODES:
        d=build(ep)
        totals.update(q["technique"] for s in d["scenes"] for q in s["shots"])
        if args.write:
            out=HERE/ep/"shot-list.json"
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(dict(totals))
if __name__=="__main__":main()
