"""Generate provider-neutral prompts from approved shot lists and asset registry."""
import json
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
BASELINE="46bcd8f3908e1299d21e2563ff7960f4001fe4b1"
EPISODES=[f"EP{i:02d}" for i in range(1,12)]
NAMES=dict(zip([f"CHAR-{i:02d}" for i in range(1,9)],["Lục Minh Phong","Hạ An Nhiên","Tống Nhã Kỳ","Trần Gia Huy","Lục Chính Nam","Bà Hạ Thu","Vũ Khánh","Tống Đức Thành"]))
NEGATIVE="identity drift, face swap, age drift, wrong wardrobe, duplicate character, extra person, extra fingers, distorted hands, inconsistent architecture, flicker, warped props, logos, watermark, generated subtitles, unrequested text"
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def registry():return load(ROOT/"production/Phase-3.A/asset-registry.json")
def pick(rows,owner,role,needle=None):
    options=[r for r in rows if r["owner"]==owner and r["role"].lower()==role.lower() and (needle is None or needle.lower() in r["path"].split("/")[-1].lower())]
    if len(options)!=1:raise ValueError(f"Expected unique reference: {owner}/{role}/{needle}: {len(options)}")
    r=options[0]
    return {k:r[k] for k in ("id","path","sha256","owner","role")}
# Exact normalized emotion labels; no substring matches or opposite-emotion fallback.
EXPRESSION_GROUPS = (
    (("hạnh phúc","vui vẻ","viên mãn","vỡ òa"),("happy","hanh-phuc","vui-ve")),
    (("ghen tuông","ghen nhẹ","ghen tức","đố kỵ"),("jealous","do-ky")),
    (("lo lắng","lo âu","lo ngại","bất an","hồi hộp"),("worried","lo-lang")),
    (("đau lòng","đau buồn","tổn thương","nghẹn ngào","buồn"),("heartbroken","dau-long","buon")),
    (("kinh ngạc","bất ngờ","sững sờ","hoảng hốt","bàng hoàng"),("surprised","bat-ngo","hoang-hot")),
    (("xúc động","biết ơn"),("moved","xuc-dong")),
    (("kiên định","kiên quyết","quyết tâm","quyết đoán","dứt khoát"),("determined","quyet-doan","kien-cuong")),
    (("lạnh lùng","lạnh lùng"),("cold","lanh-lung")),
    (("nghiêm túc","nghiêm nghị","tập trung","thận trọng"),("serious","nghiem-tuc","nghiem-khac","tap-trung")),
    (("dịu dàng","ấm áp","yêu thương","ân cần","bao dung"),("gentle","diu-dang","hien-hau","nhan-hau")),
    (("tức giận","phẫn nộ","nén giận"),("tuc-gian",)),
    (("mỉa mai","khinh miệt"),("mia-mai","kieu-ngao")),
    (("toan tính","đắc ý"),("muu-mo","dac-y")),
    (("thất vọng","hụt hẫng"),("that-vong","that-bai")),
    (("suy tư","trầm ngâm"),("suy-tu",)),
)
def emotion_ref(rows,owner,emotion):
    import unicodedata
    label=" ".join(unicodedata.normalize("NFC",emotion).casefold().split())
    tokens=next((tokens for labels,tokens in EXPRESSION_GROUPS if label in labels),())
    for token in tokens:
        matches=[]
        for r in rows:
            if r["owner"]!=owner or r["role"].casefold()!="expressions":continue
            stem=Path(r["path"]).stem.casefold()
            if "candidate" in stem or "candidate" in str(r.get("warning") or "").casefold():continue
            if stem.endswith("-"+token):matches.append(r)
        if len(matches)>1:return None
        if len(matches)==1:
            return {k:matches[0][k] for k in ("id","path","sha256","owner","role")}
    return None
def build(ep,rows):
    d=load(ROOT/"production/Phase-3.D"/ep/"shot-list.json")
    src=load(ROOT/"production/Phase-3.C"/ep/"scene-breakdown.json")
    result=[]; previous=None
    if ep!="EP01":
        prior=load(ROOT/"production/Phase-3.D"/f"EP{int(ep[2:])-1:02d}"/"shot-list.json")
        previous=prior["scenes"][-1]["shots"][-1]["id"]
    if len(d["scenes"])!=len(src["scenes"]):raise ValueError("Scene count mismatch")
    for scene,s in zip(d["scenes"],src["scenes"]):
        if scene["scene_id"]!=s["id"]:raise ValueError("Scene ID mismatch")
        wardrobe={c["character"]:c["wardrobe"] for c in s["visual_cast"]}
        for q in scene["shots"]:
            title=q["technique"]=="text_overlay"
            refs=[]; flags=[]
            for char in q["visible_cast"]:
                master=pick(rows,char,"MASTER")
                costume=pick(rows,char,"wardrobe",wardrobe[char])
                expression=emotion_ref(rows,char,q["emotion"])
                angle=pick(rows,char,"angles","full-body") if q["size"]=="WS" else (pick(rows,char,"angles","45") if q["size"] in {"MS","CU"} else None)
                refs.append({"character":char,"name":NAMES[char],"wardrobe_code":wardrobe[char],"identity":master,"wardrobe":costume,"expression":expression,"angle":angle})
                if expression is None:flags.append(char+": expression text only; MASTER identity prevails")
                if wardrobe[char] in {"GH-03","VK-02","VK-03"}:flags.append(wardrobe[char]+": approved wardrobe image prevails over textual discrepancy (WARN-02/03/04)")
            location=None if title else pick(rows,s["location"],"MASTER")
            location_detail=None
            if not title:
                action=s["action"].lower()
                rules={"LOC-01":[("hợp đồng","Contract-detail"),("cửa","Entrance")],"LOC-02":[("vườn","Garden-fountain"),("cổng","Entrance")],"LOC-03":[("bàn trà","Coffee-table")],"LOC-04":[("giường","Front-bed"),("ngưỡng","Entrance")],"LOC-05":[("hành lang","Corridor"),("giường","Left-bed")],"LOC-06":[("bàn gỗ","Dining")],"LOC-07":[("sảnh","Reception")],"LOC-08":[("khiêu vũ","Between-tables")],"LOC-09":[("bàn","Table-for-two")],"LOC-10":[("bàn","Side-view")],"LOC-11":[("cổng hoa","Arch-closeup"),("lối đi","Aisle-to-altar")],"LOC-12":[("bản vẽ","Worktable")]}
                for key,needle in rules.get(s["location"],[]):
                    if key in action:
                        location_detail=pick(rows,s["location"],"angles",needle);break
                if s["location"]=="LOC-02" and "hoàng hôn" in action:location_detail=pick(rows,s["location"],"variants","Sunset")
            constraints=[s["continuity"]["note"],"Preserve source timeline, wardrobe, layout and shot axis. No additional visible cast."]
            if s["location"]=="LOC-11":constraints.append("WARN-06: indoor wedding MASTER; no outdoor ceremony.")
            if s["location"]=="LOC-04":constraints.append("WARN-05: preserve separate bedrooms; do not merge layouts.")
            if s["location"]=="LOC-12":constraints.append("WARN-07: preserve MASTER; avoid unsuitable fashion-studio details.")
            if s["id"].startswith("EP01-SC") and 5<=int(s["id"][-2:])<=9:constraints.append("Coffee stain must remain in the same position on MP-01; clean costume reference is identity/wardrobe only.")
            if s["id"] in {"EP04-SC18","EP05-SC01"}:constraints.append("Match hand contact, withdrawal, positions and wardrobe across episode cut.")
            if s["id"] in {"EP10-SC18","EP11-SC01"}:constraints.append("Match kneeling pose, ring box and eyeline across episode cut; no early acceptance.")
            if s["id"]=="EP07-SC08":constraints.append("Minh Phong voice through phone only; no visible Minh Phong.")
            if s["id"]=="EP08-SC18":constraints.append("Lawyer absent; quote added in editor, not rendered by image model.")
            if s["props"]:flags.append("WARN-08: prop IDs only; dedicated reference images not verified. Do not invent paths.")
            lines=[s["dialogue"][i] for i in q["dialogue_indices"]]
            people="; ".join(f"{r['name']} ({r['character']}, {r['wardrobe_code']})" for r in refs) or "No visible people"
            visual=None if title else f"Cinematic realistic Vietnamese romantic drama, vertical 9:16, 1080x1920. {people}. Location {s['location']}; preserve MASTER architecture. {q['size']}, {q['angle']}. {q['framing']} Lighting: {q['lighting']}. Emotion: {q['emotion']}. Shot action: {q['description']} Only depict approved visible cast; treat names of offscreen characters in action as audio/context, not image subjects. Prop codes are continuity metadata, not instructions to show every prop. Blocking: {json.dumps(q['blocking'],ensure_ascii=False)}. Mouth: {q['mouth_visibility']}. " + " ".join(constraints)
            technique=q["technique"]
            motion=None
            if technique=="image_to_video":motion=f"Duration {q['duration']}s. {q['description']} Camera {q['camera_movement']}. Natural physically plausible movement; preserve identity, hands, clothes, background and final pose. No new speech or people."
            elif technique=="motion_2_5d":motion=f"Duration {q['duration']}s. {q['camera_movement']}; subtle depth parallax, stable masks and no facial deformation. Do not synthesize mouth movement."
            elif technique=="lip_sync":motion="Use only approved speaker WAV when available; animate visible speaker mouth naturally, keep other facial features stable. No voice generation yet."
            overlay=None
            if title:overlay={"start":175,"end":180,"text":"CÔ VỢ HỢP ĐỒNG CỦA TỔNG TÀI\nHẾT\nHợp đồng có thể hết hạn, nhưng tình yêu chân thành thì không.\nCảm ơn bạn đã đồng hành cùng Minh Phong và An Nhiên suốt 11 tập phim. ❤️","method":"editor_text","readability_review":True}
            elif s["id"]=="EP08-SC18":overlay={"start":q["start"],"end":q["end"],"text":"Cô Hạ, những tài sản này vốn thuộc về gia đình cô.","method":"editor_text","readability_review":True}
            result.append({"shot_id":q["id"],"scene_id":s["id"],"start":q["start"],"end":q["end"],"technique":technique,"aspect_ratio":"9:16","resolution":[1080,1920],"characters":refs,"location_reference":location,"location_detail_reference":location_detail,"prop_ids":s["props"],"image_prompt":visual,"negative_prompt":None if title else NEGATIVE,"motion_instruction":motion,"dialogue":lines,"lip_sync":q["lip_sync"],"overlay":overlay,"continuity":{"previous_shot":previous,"previous_scene":s["continuity"]["previous"],"next_scene":s["continuity"]["next"],"constraints":constraints},"review_flags":flags,"status":"planned"})
            previous=q["id"]
    return {"episode":ep,"title":d["title"],"baseline":BASELINE,"shots":result}
def main():
    rows=registry();counts=Counter()
    for ep in EPISODES:
        d=build(ep,rows)
        out=HERE/ep/"prompt-pack.json";out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        counts.update(q["technique"] for q in d["shots"])
    print(dict(counts))
if __name__=="__main__":main()
