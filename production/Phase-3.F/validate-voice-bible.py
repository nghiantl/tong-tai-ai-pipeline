"""Verify voice design and dialogue registry without synthesizing audio."""
import importlib.util
from pathlib import Path
from collections import Counter
import hashlib
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("dialogue_builder",HERE/"build-dialogue-registry.py")
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
COUNTS={"CHAR-01":50,"CHAR-02":64,"CHAR-03":13,"CHAR-04":7,"CHAR-05":10,"CHAR-06":11,"CHAR-07":11,"CHAR-08":3}
def main():
    errors=[]
    def check(ok,msg):
        if not ok:errors.append(msg)
    bible=b.load(HERE/"voice-bible.json")
    profiles={p["character_id"]:p for p in bible["profiles"]}
    check(len(bible["profiles"])==len(profiles)==8 and set(profiles)==set(COUNTS),"eight profiles")
    check(len({p["voice_id"] for p in profiles.values()})==8,"unique voices")
    source=(b.ROOT/bible["source"]).read_text(encoding="utf-8")
    counts=Counter();ids=set();paths=set();seconds=0;lip=0;phone=0
    original={}
    for ep in b.EPISODES:
        s=b.load(b.ROOT/"episodes"/ep/"screenplay.json")
        for sc in s["scenes"]:
            for i,l in enumerate(sc["dialogue"]):original[f"{sc['id']}-DL{i+1:02d}"]=l
    for char,p in profiles.items():
        check(p["source_description"] in source,char+": source description")
        check(p["voice_id"]=="VOICE-"+char[-2:],char+": voice ID")
        check(p["language"]=="vi-VN" and p["engine"]=="VieNeu-TTS",char+": language/engine")
        check(p["status"]=="design_only" and p["engine_voice_id"] is None and p["reference_audio"] is None and p["reference_consent"] is None,char+": no premature binding")
        check(all(any(l["speaker"]==char and l["text"]==t for l in original.values()) for t in p["audition_lines"]),char+": audition source")
    for ep in b.EPISODES:
        d=b.load(HERE/ep/"dialogue-registry.json")
        check(d==b.build(ep,profiles),ep+": deterministic output")
        for l in d["lines"]:
            key=l["line_id"];src=original.get(key)
            check(key not in ids,key+": duplicate")
            ids.add(key);counts[l["speaker"]]+=1;seconds+=l["slot_seconds"];lip+=l["lip_sync"]
            check(src is not None and all(l[k]==src[k] for k in ("speaker","text","start","end")),key+": source dialogue")
            check(l["voice_id"]==profiles[l["speaker"]]["voice_id"],key+": voice lock")
            check(l["text_sha256"]==hashlib.sha256(l["text"].encode("utf-8")).hexdigest(),key+": text hash")
            check(l["slot_seconds"]==l["end"]-l["start"]>0,key+": slot")
            check(l["audio_path"] not in paths and l["audio_path"]==f"voices/output/{ep}/{key}.wav",key+": path")
            paths.add(l["audio_path"])
            check(l["audio_status"]=="not_generated" and l["voice_binding_status"]=="pending_phase_3g" and l["requires_wav_check"],key+": deferred audio")
            check(l["delivery_emotion"] in {"neutral","warm","happy","sad","tense","firm","cold","angry","surprised","moved"},key+": emotion")
            if l["channel"]=="telephone":
                phone+=1
                check(l["scene_id"]=="EP07-SC08" and l["speaker"]=="CHAR-01" and not l["lip_sync"],key+": phone")
            else:check(l["channel"]==("onscreen" if l["lip_sync"] else "offscreen_or_mouth_hidden"),key+": channel")
    check(ids==set(original) and len(ids)==169,"coverage")
    check(counts==COUNTS and seconds==1322 and lip==70 and phone==1,"totals")
    print({"voices":len(profiles),"lines":len(ids),"slot_seconds":seconds,"lip_sync_lines":lip,"telephone_lines":phone,"errors":errors})
    return bool(errors)
if __name__=="__main__":raise SystemExit(main())
