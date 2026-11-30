"""Build a lossless dialogue registry from locked screenplay/shot data."""
import json
from pathlib import Path
from collections import Counter
import hashlib
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
EPISODES=[f"EP{i:02d}" for i in range(1,12)]
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def emotion(label):
    groups={
      "warm":("dịu dàng","ấm áp","yêu thương","ân cần","bao dung","chân thành","trấn an","quan tâm"),
      "happy":("hạnh phúc","vui vẻ","viên mãn","vỡ òa","tự hào","hào hứng"),
      "sad":("đau lòng","đau buồn","tổn thương","nghẹn ngào","hụt hẫng","ân hận","hối lỗi","tuyệt vọng"),
      "tense":("lo lắng","lo âu","lo ngại","bất an","hồi hộp","căng thẳng","run rẩy","hoảng hốt"),
      "firm":("kiên định","kiên quyết","quyết tâm","quyết đoán","dứt khoát","nghiêm túc","nghiêm nghị","bảo vệ"),
      "cold":("lạnh lùng","mỉa mai","khinh miệt","đe dọa","đắc ý","toan tính"),
      "angry":("tức giận","phẫn nộ","nén giận","ghen tuông","ghen tức","mất kiên nhẫn"),
      "surprised":("kinh ngạc","bất ngờ","sững sờ","bàng hoàng","bối rối"),
      "moved":("xúc động","biết ơn","nghẹn ngào")}
    return next((key for key,labels in groups.items() if label in labels),"neutral")
# Explicit speaker-specific exceptions to scene-level emotion.
OVERRIDES={
 ("EP01-SC01",0):"firm",("EP01-SC02",0):"tense",
 ("EP04-SC01",0):"warm",("EP05-SC01",0):"firm",
 ("EP07-SC08",0):"warm",("EP08-SC06",0):"moved",
 ("EP08-SC07",0):"warm",("EP09-SC10",0):"firm",
 ("EP10-SC17",0):"warm",("EP11-SC01",0):"happy",
 ("EP11-SC16",0):"happy",("EP11-SC16",1):"neutral",("EP11-SC16",2):"warm",
 ("EP11-SC17",0):"happy",("EP11-SC17",1):"neutral",("EP11-SC17",2):"warm"}
def build(ep,profiles):
    screenplay=load(ROOT/"episodes"/ep/"screenplay.json")
    breakdown=load(ROOT/"production/Phase-3.C"/ep/"scene-breakdown.json")
    shots=load(ROOT/"production/Phase-3.D"/ep/"shot-list.json")
    packs=load(ROOT/"production/Phase-3.E"/ep/"prompt-pack.json")
    prompts={q["shot_id"]:q for q in packs["shots"]}
    if not len(screenplay["scenes"])==len(breakdown["scenes"])==len(shots["scenes"])==18:raise ValueError(ep+": scene count")
    result=[]
    for s,c,d in zip(screenplay["scenes"],breakdown["scenes"],shots["scenes"]):
        if not s["id"]==c["id"]==d["scene_id"]:raise ValueError("scene identity")
        for i,line in enumerate(s["dialogue"]):
            q,= [q for q in d["shots"] if i in q["dialogue_indices"]]
            p=prompts[q["id"]]
            profile=profiles[line["speaker"]]
            seconds=line["end"]-line["start"]
            units=len(line["text"].split())
            rate=units/seconds
            delivery=OVERRIDES.get((s["id"],i),emotion(c["emotion"]))
            channel="telephone" if s["id"]=="EP07-SC08" else ("onscreen" if q["lip_sync"] else "offscreen_or_mouth_hidden")
            result.append({"line_id":f"{s['id']}-DL{i+1:02d}","episode":ep,"scene_id":s["id"],"dialogue_index":i,"shot_id":q["id"],"speaker":line["speaker"],"voice_id":profile["voice_id"],"text":line["text"],"text_sha256":hashlib.sha256(line["text"].encode("utf-8")).hexdigest(),"start":line["start"],"end":line["end"],"slot_seconds":seconds,"word_units":units,"units_per_second":round(rate,3),"scene_emotion":c["emotion"],"delivery_emotion":delivery,"emotion_source":"speaker_override" if (s["id"],i) in OVERRIDES else "scene_hint_review_required","channel":channel,"lip_sync":q["lip_sync"],"timing_risk":rate>3.0,"requires_wav_check":True,"audio_path":f"voices/output/{ep}/{s['id']}-DL{i+1:02d}.wav","audio_status":"not_generated","voice_binding_status":"pending_phase_3g"})
            if p["dialogue"]!=[s["dialogue"][j] for j in q["dialogue_indices"]]:raise ValueError(q["id"]+": prompt dialogue mismatch")
    return {"episode":ep,"title":screenplay["title"],"lines":result}
def main():
    profiles={p["character_id"]:p for p in load(HERE/"voice-bible.json")["profiles"]}
    counts=Counter();seconds=0;lip=0;risk=0
    for ep in EPISODES:
        d=build(ep,profiles)
        out=HERE/ep/"dialogue-registry.json";out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        for l in d["lines"]:
            counts[l["speaker"]]+=1;seconds+=l["slot_seconds"];lip+=l["lip_sync"];risk+=l["timing_risk"]
    print({"lines":sum(counts.values()),"counts":dict(counts),"slot_seconds":seconds,"lip_sync_lines":lip,"timing_risk":risk})
if __name__=="__main__":main()
