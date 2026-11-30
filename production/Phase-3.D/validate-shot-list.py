"""Validate generated shot plans against the locked scene breakdown."""
import importlib.util
import json
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("builder",HERE/"build-shot-list.py")
builder=importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
def validate_scene(s,p):
    errors=[]
    def check(ok,msg):
        if not ok: errors.append(s["id"]+": "+msg)
    for k in ("location","visual_cast","props","start","end","dialogue","continuity"):
        check(p[k]==s[k],"source "+k)
    check(p["scene_id"]==s["id"] and p["scene_render_mode"]==s["render_mode"],"identity/mode")
    cursor=s["start"]; seen=[]; cast={c["character"] for c in s["visual_cast"]}
    for i,q in enumerate(p["shots"],1):
        check(q["id"]==f"{s['id']}-SH{i:02d}","shot id")
        check(q["start"]==cursor and q["end"]>cursor and q["duration"]==q["end"]-q["start"],"timeline")
        cursor=q["end"]
        check(q["aspect_ratio"]=="9:16" and q["resolution"]==[1080,1920],"format")
        check(set(q["visible_cast"])<=cast,"visible cast")
        check([b["character"] for b in q["blocking"]]==q["visible_cast"],"blocking")
        check(q["size"] in {"WS","MS","CU","ECU","FULL_FRAME"},"size")
        check(all(q[k] for k in ("angle","camera_movement","framing","axis","eyeline","description","mouth_visibility")),"camera fields")
        check(q["technique"] in {"lip_sync","image_to_video","motion_2_5d","text_overlay"},"technique")
        check(q["lip_sync"]==(q["technique"]=="lip_sync"),"lip flag")
        for index in q["dialogue_indices"]:
            seen.append(index)
            check(0<=index<len(s["dialogue"]),"dialogue index")
            if 0<=index<len(s["dialogue"]):
                l=s["dialogue"][index]
                check((q["start"],q["end"])==(l["start"],l["end"]),"dialogue timing")
                if q["lip_sync"]:
                    check(l["speaker"] in q["visible_cast"] and q["focus"]==l["speaker"] and q["mouth_visibility"]=="visible","lip speaker")
                else:
                    check(q["mouth_visibility"]=="hidden_or_not_speaking","offscreen mouth")
        check(not q["lip_sync"] or bool(q["dialogue_indices"]),"silent lip")
        check(q["transition"]==(s["transition"] if i==len(p["shots"]) else "cut"),"transition")
    check(cursor==s["end"],"coverage")
    check(seen==list(range(len(s["dialogue"]))),"dialogue coverage")
    if s["id"]=="EP11-SC18":
        check(p["shots"][-1]["kind"]=="title" and p["shots"][-1]["start"]==175 and p["shots"][-1]["end"]==180,"tribute")
    if s["id"]=="EP07-SC08":
        check(all("CHAR-01" not in q["visible_cast"] and not q["lip_sync"] for q in p["shots"]),"telephone voice")
    return errors
def main():
    errors=[]; totals=Counter(); ids=set(); scenes=0; duration=0
    for ep in builder.EPISODES:
        source=builder.load(builder.ROOT/"production"/"Phase-3.C"/ep/"scene-breakdown.json")
        actual=builder.load(HERE/ep/"shot-list.json")
        expected=builder.build(ep)
        if actual!=expected: errors.append(ep+": generated output mismatch")
        if len(actual["scenes"])!=18: errors.append(ep+": scene count")
        for s,p in zip(source["scenes"],actual["scenes"]):
            errors.extend(validate_scene(s,p)); scenes+=1
            for q in p["shots"]:
                if q["id"] in ids: errors.append(q["id"]+": duplicate")
                ids.add(q["id"]); duration+=q["duration"]; totals[q["technique"]]+=1
    if scenes!=198 or duration!=1980: errors.append("series coverage")
    print(json.dumps({"scenes":scenes,"shots":len(ids),"duration":duration,"techniques":dict(totals),"errors":errors},ensure_ascii=True))
    return bool(errors)
if __name__=="__main__":raise SystemExit(main())
