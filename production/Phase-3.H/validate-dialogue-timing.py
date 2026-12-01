"""Independent report checks against locked source and original audio."""
import argparse, json, hashlib, math, wave
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]
def load(p): return json.loads(p.read_text(encoding="utf-8"))
def check(ok,msg):
    if not ok: raise ValueError(msg)
def close(a,b): return math.isclose(a,b,abs_tol=1e-8,rel_tol=0)
def validate(root,out,fixture=False):
    mode="synthetic_fixture" if fixture else "measured_local"
    counts=Counter();ids=set();lip=shots=scenes=0
    for i in range(1,12):
        ep=f"EP{i:02d}"
        def report(name):
            d=load(out/ep/(name+".json"))
            check(d["episode"]==ep and d["mode"]==mode,ep+": report mode")
            return d
        source=load(root/"production/Phase-3.F"/ep/"dialogue-registry.json")["lines"]
        plan=load(root/"production/Phase-3.D"/ep/"shot-list.json")["scenes"]
        original=[q for s in plan for q in s["shots"]];scenes+=len(plan)
        rows=report("dialogue-timing")["records"]
        ls=report("lipsync-timing")["records"]
        qa=report("voice-qa-report")["records"]
        timeline=report("audio-timeline")
        check(len(rows)==len(source)==len(qa),ep+": line coverage")
        check(timeline["duration"]==180 and len(timeline["shots"])==len(original),ep+": timeline length")
        check(original[0]["start"]==0 and original[-1]["end"]==180 and all(a["end"]==b["start"] for a,b in zip(original,original[1:])),ep+": shot bounds")
        for q,t in zip(original,timeline["shots"]):
            check(all(q[k]==t[k] for k in ("id","start","end")),ep+": shot changed")
            check(t["dialogue_ids"]==[r["line_id"] for r in rows if r["shot_id"]==q["id"]],ep+": shot references")
        shots+=len(original);lookup={q["id"]:q for q in original}
        for n,(r,s,v) in enumerate(zip(rows,source,qa)):
            lid=s["line_id"]
            check(lid not in ids,lid+": duplicate");ids.add(lid);counts[s["voice_id"]]+=1
            check(all(r[k]==value for k,value in s.items() if k not in ("audio_status","voice_binding_status")),lid+": source changed")
            check(all(v[k]==r[k] for k in ("line_id","audio_path","audio_sha256","voice_id","text")) and v["requested_emotion"]==s["delivery_emotion"],lid+": review identity")
            q=lookup[r["shot_id"]];a=r["measurement"]
            check(q["start"]<=r["start"]<=r["audio_start"]<=r["audio_end"]<=r["end"]+1e-8<=q["end"]+1e-8 and q["lip_sync"]==r["lip_sync"],lid+": slot")
            check(close(a["duration"],a["frames"]/24000) and close(r["audio_end"]-r["audio_start"],a["duration"]),lid+": duration")
            check(0<=a["activity_start"]<a["activity_end"]<=a["duration"] and close(r["activity_start_timeline"],r["audio_start"]+a["activity_start"]) and close(r["activity_end_timeline"],r["audio_start"]+a["activity_end"]),lid+": activity")
            check(close(r["pre_roll"],r["audio_start"]-r["start"]) and close(r["post_roll"],r["end"]-r["audio_end"]),lid+": roll")
            b=r["cinematic_beats"]
            check(b and close(b[0]["start"],r["start"]) and close(b[-1]["end"],r["end"]) and all(x["end"]>x["start"] for x in b) and all(close(x["end"],y["start"]) for x,y in zip(b,b[1:])),lid+": beats")
            d=[x for x in b if x["kind"]=="dialogue"]
            check(len(d)==1 and close(d[0]["start"],r["audio_start"]) and close(d[0]["end"],r["audio_end"]),lid+": dialogue beat")
            check(r["pacing"]["long_post_roll"]==(r["post_roll"]>=3) and r["pacing"]["priority_review"]==(r["post_roll"]>=5),lid+": pacing flags")
            check(r["previous_line_id"]==(rows[n-1]["line_id"] if n else None) and r["next_line_id"]==(rows[n+1]["line_id"] if n+1<len(rows) else None),lid+": continuity")
            if n: check(rows[n-1]["audio_end"]<=r["audio_start"]+1e-8,lid+": overlap")
            if not fixture:
                p=root/r["audio_path"]
                check(hashlib.sha256(p.read_bytes()).hexdigest()==r["audio_sha256"]==load(p.with_suffix(".json"))["sha256"],lid+": audio hash")
                with wave.open(str(p),"rb") as w:
                    check((w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())==(1,2,24000,a["frames"]),lid+": PCM")
        expected=[r for r in rows if r["lip_sync"]]
        check(len(ls)==len(expected),ep+": lip coverage")
        for l,r in zip(ls,expected):check(all(k in r and r[k]==v for k,v in l.items()) and l["line_id"]==r["line_id"],ep+": lip identity")
        lip+=len(ls)
    check((len(ids),lip,scenes,shots)==(169,70,198,460),"series coverage")
    check(dict(counts)==dict(zip([f"VOICE-{i:02d}" for i in range(1,9)],[50,64,13,7,10,11,11,3])),"voice coverage")
    summary=load(out/"summary.json")
    check(all(summary[k]==v for k,v in {"mode":mode,"lines":169,"lip_sync":70,"scenes":198,"shots":460,"episodes":11,"duration":1980}.items()),"summary mismatch")
    print(json.dumps({"mode":mode,"validated_lines":169,"validated_lip_sync":70,"validated_shots":460,"errors":0}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--fixture",action="store_true");a=p.parse_args();validate(ROOT,a.out,a.fixture)
