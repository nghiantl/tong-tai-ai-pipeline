"""Build deterministic preproduction records; no media generation or provider calls."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]
EPS=[f"EP{i:02d}" for i in range(1,12)]
COUNTS={"motion_2_5d":295,"image_to_video":94,"lip_sync":70,"text_overlay":1}
BASELINE="f072e95c4bcf9880247909d8fdfec1dbae064b1d"
def require(ok,msg):
    if not ok:raise ValueError(msg)
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def save(p,d):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def safe_output(out):
    out=out.resolve()
    require(out!=ROOT and not any(out.is_relative_to(ROOT/d) for d in ("production","characters","locations","episodes","story","bible","voices",".git","phase3h-local")),"separate output directory required")
    return out
def references(p,registry):
    refs=[]
    for c in p["characters"]:
        for field in ("identity","wardrobe","expression","angle"):
            r=c[field]
            if r is None:
                require(field in ("expression","angle"),"mandatory character reference missing");continue
            require(r["owner"]==c["character"],"character reference owner")
            refs.append(r)
    for field in ("location_reference","location_detail_reference"):
        if p[field] is not None:refs.append(p[field])
    for r in refs:
        require(r["id"] in registry,"unknown reference")
        require(all(registry[r["id"]][k]==r[k] for k in ("id","path","sha256","owner","role")),"reference identity")
    return refs
def build(out,audio,fixture=False):
    out=safe_output(out)
    registry_rows=load(ROOT/"production/Phase-3.A/asset-registry.json")
    registry={r["id"]:r for r in registry_rows}
    require(len(registry_rows)==len(registry)==204,"asset count")
    for r in registry.values():
        path=(ROOT/r["path"]).resolve()
        require(path.is_relative_to(ROOT) and sha(path)==r["sha256"],"asset hash "+r["id"])
    if fixture:
        reports=audio
        require(load(reports/"summary.json")["mode"]=="synthetic_fixture","fixture mode required")
    else:
        audio=audio.resolve()
        require(audio.name=="final-audio","use approved final-audio workspace")
        subprocess.run([sys.executable,str(ROOT/"production/Phase-3.H/verify-final-audio.py"),"--out",str(audio.parent)],check=True)
        reports=audio/"reports"
        require(load(reports/"summary.json")["owner_review_pass"]==169,"owner review")
    mode="synthetic_fixture" if fixture else "measured_local"
    allrows=[];tasks=[];seen=set();lines=set();counts=Counter();scene_count=0;previous=None
    for ep in EPS:
        shotdoc=load(ROOT/"production/Phase-3.D"/ep/"shot-list.json")
        promptdoc=load(ROOT/"production/Phase-3.E"/ep/"prompt-pack.json")
        registrydoc=load(ROOT/"production/Phase-3.F"/ep/"dialogue-registry.json")
        timing=load(reports/ep/"dialogue-timing.json")
        lips=load(reports/ep/"lipsync-timing.json")
        require(timing["mode"]==lips["mode"]==mode,"timing mode")
        src={r["line_id"]:r for r in registrydoc["lines"]}
        tr={r["line_id"]:r for r in timing["records"]}
        lr={r["line_id"]:r for r in lips["records"]}
        require(len(src)==len(tr)==len(timing["records"]) and set(src)==set(tr),"dialogue coverage")
        require(set(lr)=={k for k,v in src.items() if v["lip_sync"]} and len(lr)==len(lips["records"]),"lip coverage")
        require(len(shotdoc["scenes"])==18,"scene coverage");scene_count+=18
        prompts={p["shot_id"]:p for p in promptdoc["shots"]}
        shot_ids=[q["id"] for s in shotdoc["scenes"] for q in s["shots"]]
        require(len(prompts)==len(promptdoc["shots"])==len(shot_ids) and set(prompts)==set(shot_ids),"prompt coverage")
        cursor=0;episode=[]
        for s in shotdoc["scenes"]:
            wardrobe={c["character"]:c["wardrobe"] for c in s["visual_cast"]}
            for q in s["shots"]:
                sid=q["id"];p=prompts[sid];tech=q["technique"]
                require(sid not in seen and q["start"]==cursor and q["end"]>cursor,"shot identity/coverage");seen.add(sid);cursor=q["end"]
                require(all(p[k]==q[k] for k in ("start","end","technique","aspect_ratio","resolution","lip_sync")) and p["scene_id"]==s["scene_id"],"prompt/shot mismatch")
                require(p["continuity"]["previous_shot"]==previous,"previous shot mismatch")
                require([c["character"] for c in p["characters"]]==q["visible_cast"],"cast mismatch")
                require(all(c["wardrobe_code"]==wardrobe[c["character"]] for c in p["characters"]),"wardrobe mismatch")
                require(p["prop_ids"]==s["props"],"prop mismatch")
                require((p["image_prompt"] is None)==(tech=="text_overlay"),"visual prompt coverage")
                require((p["location_reference"] is None)==(tech=="text_overlay"),"location coverage")
                if p["location_reference"]:require(p["location_reference"]["owner"]==s["location"],"location mismatch")
                if p["location_detail_reference"]:require(p["location_detail_reference"]["owner"]==s["location"],"location detail mismatch")
                refs=references(p,registry);audio_rows=[]
                selected=[r for r in registrydoc["lines"] if r["shot_id"]==sid]
                require([r["dialogue_index"] for r in selected]==q["dialogue_indices"],"dialogue index mismatch")
                for r in selected:
                    lid=r["line_id"];v=tr[lid]
                    require(lid not in lines and all(v[k]==r[k] for k in ("shot_id","voice_id","text","text_sha256","start","end","lip_sync")),"audio source mismatch")
                    require(q["start"]<=v["audio_start"]<=v["audio_end"]<=q["end"]+1e-8,"audio bounds")
                    require(v["lip_sync"]==q["lip_sync"],"lip flag")
                    if lid in lr:require(all(lr[lid][k]==v[k] for k in ("shot_id","voice_id","audio_sha256","audio_start","audio_end","activity_start_timeline","activity_end_timeline")),"lip identity")
                    if not fixture:require(sha(audio/v["audio_path"])==v["audio_sha256"],"final audio hash")
                    lines.add(lid)
                    audio_rows.append({"line_id":lid,"voice_id":v["voice_id"],"text":v["text"],"path":v["audio_path"],"sha256":v["audio_sha256"],"start":v["audio_start"],"end":v["audio_end"],"lip_timing":lr.get(lid),"cinematic_beats":v["cinematic_beats"],"pacing":v["pacing"]})
                require(not q["lip_sync"] or len(audio_rows)==1,"lip audio coverage")
                flags=list(p["review_flags"])+list(s["production_notes"])
                if any(a["pacing"]["priority_review"] for a in audio_rows):flags.append("Long post-roll: visual pacing review")
                if q["duration"]<2:flags.append("Short shot: renderer minimum duration review")
                blockers=["renderer_not_qualified"] if tech!="text_overlay" else ["editor_overlay_not_tested"]
                if fixture:blockers.append("synthetic_audio_not_production")
                row={"shot_id":sid,"episode":ep,"scene_id":s["scene_id"],"start":q["start"],"end":q["end"],"duration":q["duration"],"technique":tech,"resolution":q["resolution"],"aspect_ratio":q["aspect_ratio"],"shot":q,"prompt":p,"references":refs,"audio":audio_rows,"review_flags":flags,"blockers":blockers,"previous_shot":previous,"output":f"renders/{ep}/{sid}.mp4","mode":mode,"status":"planned_blocked"}
                row["input_key"]=digest(row)
                episode.append(row);allrows.append(row);counts[tech]+=1
                tasks.append({"task_id":sid,"shot_id":sid,"episode":ep,"technique":tech,"input_key":row["input_key"],"output":row["output"],"state":"blocked","blockers":blockers,"dependencies":["approved_inputs","qualified_renderer","shot_visual_qa"],"attempts":0,"max_attempts":3})
                previous=sid
        require(cursor==180,"episode duration")
        save(out/ep/"production-plan.json",{"episode":ep,"duration":180,"mode":mode,"shots":episode})
    require(len(allrows)==len(seen)==460 and len(lines)==169 and scene_count==198 and dict(counts)==COUNTS,"series totals")
    manifest={"baseline":BASELINE,"mode":mode,"shots":allrows}
    save(out/"shot-production-manifest.json",manifest)
    save(out/"production-task-queue.json",{"mode":mode,"tasks":tasks})
    summary={"mode":mode,"assets":204,"episodes":11,"scenes":198,"shots":460,"visual_prompts":459,"audio_lines":169,"lip_sync":70,"duration":1980,"techniques":dict(counts),"render_ready":0,"blocked":460,"manifest_sha256":digest(manifest)}
    save(out/"summary.json",summary);print(json.dumps(summary))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--audio",type=Path,required=True);p.add_argument("--fixture",action="store_true");a=p.parse_args();build(a.out,a.audio,a.fixture)
