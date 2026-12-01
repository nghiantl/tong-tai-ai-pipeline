"""Read-only timing analysis; no TTS, no media mutation, stdlib only."""
import argparse, hashlib, json, math, struct, wave
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]
EPISODES=[f"EP{i:02d}" for i in range(1,12)]
RATE=24000
def load(p): return json.loads(p.read_text(encoding="utf-8"))
def save(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok: raise ValueError(msg)
def analyze(path):
    with wave.open(str(path),"rb") as w:
        n=w.getnframes()
        require((w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getcomptype())==(1,2,RATE,"NONE"),"PCM format")
        raw=w.readframes(n)
    require(n>0 and len(raw)==2*n,"empty or truncated PCM")
    a=[v[0]/32768 for v in struct.iter_unpack("<h",raw)]
    peak=max(map(abs,a));rms=math.sqrt(sum(v*v for v in a)/n)
    quiet=run=0
    for v in a:
        run=run+1 if abs(v)<.001 else 0
        quiet=max(quiet,run)
    require(peak<=10**(-3/20)+1/32768 and all(-1<v<32767/32768 for v in a),"AQ peak/clipping")
    require(-40<=20*math.log10(max(rms,1e-12))<=-6 and quiet/RATE<=1.5,"AQ RMS/silence")
    # 10 ms RMS activity estimate, not phoneme alignment or verified speech recognition.
    step=240
    active=[i for i in range(0,n,step) if math.sqrt(sum(v*v for v in a[i:i+step])/len(a[i:i+step]))>=.01]
    require(active,"no detected activity")
    return {"frames":n,"duration":n/RATE,"activity_start":active[0]/RATE,"activity_end":min(n,active[-1]+step)/RATE,"peak":peak,"rms_dbfs":20*math.log10(rms),"longest_quiet_seconds":quiet/RATE}
def cinematic(line,shot,a):
    free=max(0,line["slot_seconds"]-a["duration"])
    emotion=line.get("delivery_emotion","neutral")
    target={"neutral":.5,"warm":.8,"happy":.7,"sad":1.2,"tense":1.,"firm":.4,"cold":.8,"angry":.3,"surprised":.6,"moved":1.2}[emotion]
    pre=min(target,free*.35)
    start=line["start"]+pre
    end=start+a["duration"]
    post=max(0,line["end"]-end)
    reaction=min(2.5,post)
    hold=min(1.,max(0,post-reaction))
    boundaries=[line["start"],start,end,end+reaction,line["end"]-hold,line["end"]]
    labels=["anticipation","dialogue","reaction","source_action_or_expression","final_hold"]
    beats=[{"kind":k,"start":x,"end":y} for k,x,y in zip(labels,boundaries,boundaries[1:]) if y-x>1e-9]
    return pre,beats,{"long_post_roll":post>=3,"priority_review":post>=5,"source_description":shot.get("description",""),"constraint":"Same locked shot, visible cast, framing and action; no new plot, cuts or visible speaking outside speech; provisional visual beats."}
def timing(line,shot,a):
    require(line["shot_id"]==shot["id"] and line["lip_sync"]==shot["lip_sync"],"shot identity")
    require(shot["start"]<=line["start"]<line["end"]<=shot["end"],"slot outside shot")
    require(abs(line["end"]-line["start"]-line["slot_seconds"])<1e-9,"slot duration mismatch")
    free=line["slot_seconds"]-a["duration"]
    require(free>=-1e-9,"WAV exceeds slot")
    pre,beats,pacing=cinematic(line,shot,a)
    start=line["start"]+pre
    end=start+a["duration"]
    return {**line,"audio_status":"verified","voice_binding_status":"locked","audio_start":start,"audio_end":end,"pre_roll":pre,"post_roll":line["end"]-end,"activity_start_timeline":start+a["activity_start"],"activity_end_timeline":start+a["activity_end"],"measurement":a,"cinematic_beats":beats,"pacing":pacing,"leading_quiet_estimate":a["activity_start"],"trailing_quiet_estimate":a["duration"]-a["activity_end"],"alignment_method":"energy_10ms_estimate","review_required":True}
def build(root,out,fixture=False):
    approved=load(root/"production/Phase-3.G/voices.approved.json")
    corrections=load(root/"approved-corrections.json") if not fixture and (root/"approved-corrections.json").exists() else None
    counts=Counter();total=lip=shots_n=scenes_n=0
    for ep in EPISODES:
        reg=load(root/"production/Phase-3.F"/ep/"dialogue-registry.json")
        plan=load(root/"production/Phase-3.D"/ep/"shot-list.json")
        scenes=plan["scenes"]; scenes_n+=len(scenes)
        shots=[q for s in scenes for q in s["shots"]];shots_n+=len(shots)
        require(len(scenes)==18 and shots[0]["start"]==0 and shots[-1]["end"]==180,ep+": episode bounds")
        require(all(q["end"]>q["start"] for q in shots) and all(a["end"]==b["start"] for a,b in zip(shots,shots[1:])),ep+": shot coverage")
        lookup={q["id"]:q for q in shots}
        records=[];review=[]
        expected=set()
        for l in reg["lines"]:
            p=root/l["audio_path"];m=p.with_suffix(".json")
            expected.add(p.name)
            require(hashlib.sha256(l["text"].encode()).hexdigest()==l["text_sha256"],"text hash")
            if fixture:
                a={"frames":RATE,"duration":1.0,"activity_start":.1,"activity_end":.9}
                digest=None
            else:
                meta=load(m);digest=sha(p);a=analyze(p)
                require(meta["sha256"]==digest and meta["line_id"]==l["line_id"] and meta["voice_id"]==l["voice_id"],"metadata identity/hash")
                require(meta["quality_policy"]=="aq-v1" and meta["requested_emotion"]==l["delivery_emotion"] and meta["slot_seconds"]==l["slot_seconds"] and abs(meta["seconds"]-a["duration"])<1/RATE,"metadata policy/timing")
                # Reproduce approved Phase 3.G cache identity.
                factors={"neutral":1.,"warm":.98,"happy":1.03,"sad":.95,"tense":1.02,"firm":1.,"cold":.98,"angry":1.03,"surprised":1.02,"moved":.95}
                b=approved["voices"][l["voice_id"]];speed=round(max(.85,min(1.15,b["speed"]*factors[l["delivery_emotion"]])),3)
                if corrections and l["line_id"] in corrections["selections"]:
                    s=corrections["selections"][l["line_id"]]
                    require(meta["sha256"]==s["sha256"] and meta["correction"]["approval_sha256"]==corrections["approval_sha256"] and meta["correction"]["original_sha256"]==s["original_sha256"] and meta["correction"]["candidate"]==s["candidate"],"approved correction provenance")
                    require(all(s["review"][k]=="pass" for k in ("pronunciation","acting","emotion","continuity")),"correction review")
                    speed=round(max(.85,speed*{"A":1,"B":.97,"C":.94}[s["candidate"]]),3)
                key=hashlib.sha256(json.dumps(["aq-v1",l["line_id"],speed,l["text"],b,approved["engine_revision"],approved["model_manifest"],l["delivery_emotion"],l["slot_seconds"]],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
                require(meta["key"]==key and meta["speed"]==speed,"locked cache identity")
            r=timing(l,lookup[l["shot_id"]],a);r["audio_sha256"]=digest
            if fixture:r["audio_status"]="synthetic_fixture"
            records.append(r);counts[l["voice_id"]]+=1
            review.append({"line_id":l["line_id"],"audio_path":l["audio_path"],"audio_sha256":digest,"text":l["text"],"voice_id":l["voice_id"],"requested_emotion":l["delivery_emotion"],"pronunciation":"pending","acting":"pending","emotion":"pending","continuity":"pending","decision":"pending","notes":""})
        if not fixture:
            folder=root/"voices/output"/ep
            require({p.name for p in folder.glob("*.wav")}==expected,ep+": WAV coverage")
            require({p.stem for p in folder.glob("*.json")}=={Path(n).stem for n in expected},ep+": metadata coverage")
        require(len({r["line_id"] for r in records})==len(records),ep+": duplicate line ID")
        for i,r in enumerate(records):
            r["previous_line_id"]=records[i-1]["line_id"] if i else None
            r["next_line_id"]=records[i+1]["line_id"] if i+1<len(records) else None
        require(all(a["audio_end"]<=b["audio_start"]+1e-9 for a,b in zip(records,records[1:])),ep+": overlapping dialogue")
        ls=[{k:r[k] for k in ("line_id","shot_id","voice_id","audio_path","audio_sha256","audio_start","audio_end","activity_start_timeline","activity_end_timeline","alignment_method","review_required")} for r in records if r["lip_sync"]]
        total+=len(records);lip+=len(ls)
        mode="synthetic_fixture" if fixture else "measured_local"
        for name,data in [("dialogue-timing",{"records":records}),("lipsync-timing",{"records":ls}),("audio-timeline",{"duration":180,"shots":[{"id":q["id"],"start":q["start"],"end":q["end"],"dialogue_ids":[r["line_id"] for r in records if r["shot_id"]==q["id"]]} for q in shots]}),("voice-qa-report",{"records":review})]:
            save(out/ep/(name+".json"),{"episode":ep,"mode":mode,**data})
    require((total,lip,scenes_n,shots_n)==(169,70,198,460),"series coverage")
    require(dict(counts)==dict(zip([f"VOICE-{i:02d}" for i in range(1,9)],[50,64,13,7,10,11,11,3])),"voice coverage")
    summary={"mode":"synthetic_fixture" if fixture else "measured_local","lines":total,"lip_sync":lip,"scenes":scenes_n,"shots":shots_n,"episodes":11,"duration":1980,"listening_review_pending":169}
    save(out/"summary.json",summary);print(json.dumps(summary))
def main():
    p=argparse.ArgumentParser();p.add_argument("--fixture",action="store_true");p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    target=a.out.resolve()
    require(target!=ROOT and not any(target.is_relative_to(ROOT/d) for d in ("voices","production","episodes","characters","locations","story","bible",".git")),"use a separate output directory")
    build(ROOT,a.out,a.fixture)
if __name__=="__main__":main()
