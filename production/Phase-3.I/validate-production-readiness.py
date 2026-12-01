"""Independent manifest and queue validation against approved source files."""
import argparse,json,hashlib
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def check(ok,msg):
    if not ok:raise ValueError(msg)
def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def verify(out,audio,fixture=False):
    mode="synthetic_fixture" if fixture else "measured_local"
    reports=audio if fixture else audio/"reports"
    m=load(out/"shot-production-manifest.json");q=load(out/"production-task-queue.json");s=load(out/"summary.json")
    check(m["mode"]==q["mode"]==s["mode"]==mode,"mode")
    check(len(m["shots"])==len(q["tasks"])==460,"coverage")
    check(s["manifest_sha256"]==digest(m),"manifest digest")
    assets={r["id"]:r for r in load(ROOT/"production/Phase-3.A/asset-registry.json")}
    check(len(assets)==204,"asset registry")
    counts=Counter();ids=set();lineids=set();lip=0;previous=None;allrows=[]
    for i in range(1,12):
        ep=f"EP{i:02d}";plan=load(out/ep/"production-plan.json")
        check(plan["mode"]==mode and plan["duration"]==180 and plan["episode"]==ep,"episode plan")
        source=load(ROOT/"production/Phase-3.D"/ep/"shot-list.json")
        prompts=load(ROOT/"production/Phase-3.E"/ep/"prompt-pack.json")["shots"]
        rows=plan["shots"];shots=[(scene,shot) for scene in source["scenes"] for shot in scene["shots"]]
        check(len(source["scenes"])==18 and len(rows)==len(shots)==len(prompts),"source coverage")
        ar=load(reports/ep/"dialogue-timing.json");lr=load(reports/ep/"lipsync-timing.json")
        check(ar["mode"]==lr["mode"]==mode,"audio mode")
        cursor=0
        for r,(scene,shot),p in zip(rows,shots,prompts):
            sid=shot["id"];check(sid not in ids and r["shot_id"]==sid and r["scene_id"]==scene["scene_id"],"shot identity");ids.add(sid)
            check(r["shot"]==shot and r["prompt"]==p,"locked source changed")
            check(r["start"]==cursor==shot["start"] and r["end"]==shot["end"] and r["duration"]==shot["duration"],"timeline")
            cursor=r["end"]
            check(r["previous_shot"]==previous and p["continuity"]["previous_shot"]==previous,"continuity");previous=sid
            check(r["technique"]==shot["technique"] and r["aspect_ratio"]=="9:16" and r["resolution"]==[1080,1920],"technique/format")
            refs=[c[k] for c in p["characters"] for k in ("identity","wardrobe","expression","angle") if c[k] is not None]+[p[k] for k in ("location_reference","location_detail_reference") if p[k] is not None]
            check(r["references"]==refs,"reference coverage")
            for ref in refs:
                check(all(assets[ref["id"]][k]==ref[k] for k in ("id","path","sha256","owner","role")),"reference identity")
                check(hashlib.sha256((ROOT/ref["path"]).read_bytes()).hexdigest()==ref["sha256"],"reference bytes")
            expected=[v for v in ar["records"] if v["shot_id"]==sid];check(len(r["audio"])==len(expected),"audio count")
            for a,v in zip(r["audio"],expected):
                lid=v["line_id"];check(lid not in lineids,"duplicate audio");lineids.add(lid)
                l=next((x for x in lr["records"] if x["line_id"]==lid),None)
                check(a=={"line_id":lid,"voice_id":v["voice_id"],"text":v["text"],"path":v["audio_path"],"sha256":v["audio_sha256"],"start":v["audio_start"],"end":v["audio_end"],"lip_timing":l,"cinematic_beats":v["cinematic_beats"],"pacing":v["pacing"]},"audio linkage")
                if not fixture:check(hashlib.sha256((audio/a["path"]).read_bytes()).hexdigest()==a["sha256"],"audio bytes")
                lip+=int(l is not None)
            check(r["mode"]==mode and r["status"]=="planned_blocked" and bool(r["blockers"]),"render gate")
            check(not fixture or "synthetic_audio_not_production" in r["blockers"],"fixture gate")
            check(r["output"]==f"renders/{ep}/{sid}.mp4" and r["input_key"]==digest({k:v for k,v in r.items() if k!="input_key"}),"output/cache identity")
            counts[r["technique"]]+=1
        check(cursor==180,"episode duration");allrows.extend(rows)
    check(allrows==m["shots"] and len(ids)==460 and len(lineids)==169 and lip==70,"series linkage")
    check(dict(counts)=={"motion_2_5d":295,"image_to_video":94,"lip_sync":70,"text_overlay":1},"technique totals")
    for t,r in zip(q["tasks"],allrows):
        check(t=={"task_id":r["shot_id"],"shot_id":r["shot_id"],"episode":r["episode"],"technique":r["technique"],"input_key":r["input_key"],"output":r["output"],"state":"blocked","blockers":r["blockers"],"dependencies":["approved_inputs","qualified_renderer","shot_visual_qa"],"attempts":0,"max_attempts":3},"queue identity")
    check(all(s[k]==v for k,v in {"assets":204,"episodes":11,"scenes":198,"shots":460,"visual_prompts":459,"audio_lines":169,"lip_sync":70,"duration":1980,"render_ready":0,"blocked":460,"techniques":dict(counts)}.items()),"summary")
    print(json.dumps({"mode":mode,"validated_shots":460,"validated_tasks":460,"audio_lines":169,"lip_sync":70,"errors":0}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--audio",type=Path,required=True);p.add_argument("--fixture",action="store_true");a=p.parse_args();verify(a.out,a.audio,a.fixture)
