"""Phase 4.I: deterministic planning only. Never executes a renderer or downloads."""
import argparse,json,sys,re,subprocess
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"production/Phase-4.G"))
import engine_plan as p
BASE="3a002b76a21f7efda67f00b39c18826fa6b4bb8d"
EXTRA={"motion_2_5d":["approved_shot_image_missing","real_visual_qa_pending"],"image_to_video":["approved_shot_image_missing","real_i2v_not_qualified"],"lip_sync":["approved_shot_image_missing","real_lipsync_not_qualified"],"text_overlay":["locked_heart_glyph_and_typography_pending"]}
PILOT=[("EP01-SC01-SH01",0,5,"lip_sync"),("EP01-SC01-SH02",5,10,"motion_2_5d"),("EP01-SC02-SH01",10,11,"motion_2_5d"),("EP01-SC02-SH02",11,17,"lip_sync"),("EP01-SC02-SH03",17,20,"motion_2_5d"),("EP01-SC03-SH01",20,22,"image_to_video"),("EP01-SC03-SH02",22,26,"image_to_video"),("EP01-SC03-SH03",26,30,"image_to_video")]
POLICY={"scope":"planning_only","render_authorized":False,"download_authorized":False,"paid_services_authorized":False,"media_generation_authorized":False,"technique_change_authorized":False,"pilot_authorized":False,"production_eta_seconds":None,"parallel_tasks":1}
def asset_registry():
    rows=p.load(ROOT/"production/Phase-3.A/asset-registry.json")
    reg={r["id"]:r for r in rows}
    p.require(len(rows)==len(reg)==204,"asset coverage")
    for r in rows:
        path=(ROOT/r["path"]).resolve()
        p.require(path.is_relative_to(ROOT) and p.sha(path)==r["sha256"],"asset identity "+r["id"])
    return reg
def audio_check(rows,mode,audio_root):
    lines=[a for r in rows for a in r["audio"]]
    p.require(len(lines)==len({a["line_id"] for a in lines})==169,"audio count")
    if mode=="measured_local":
        p.require(audio_root is not None and audio_root.name=="final-audio","approved audio root required")
        root=audio_root.resolve()
        # Read-only verification of the owner-approved Phase 3.H audio, not merely a self-consistent manifest.
        subprocess.run([sys.executable,str(ROOT/"production/Phase-3.H/verify-final-audio.py"),"--out",str(root.parent)],check=True)
        for a in lines:
            path=(root/a["path"]).resolve()
            p.require(path.is_relative_to(root) and path.name==a["line_id"]+".wav" and re.fullmatch(r"[0-9a-f]{64}",a["sha256"] or "") and p.sha(path)==a["sha256"],"audio hash "+a["line_id"])
    else:
        p.require(audio_root is None,"fixture may not bind real audio")
        p.require(all(a["sha256"] is None for a in lines),"fixture audio hash")
    return len(lines) if mode=="measured_local" else 0
def build(manifest,queue,reg,audio_root=None):
    locked=p.load(ROOT/"production/Phase-4.B/renderer-registry.json")
    inventory=p.inventory(manifest,queue,locked)
    rows=manifest["shots"];mode=inventory["source_mode"]
    p.require(len(reg)==204,"asset registry coverage")
    checked=audio_check(rows,mode,audio_root)
    images=[];blockers=[]
    for r,t in zip(rows,inventory["tasks"]):
        tech=r["technique"];sid=r["shot_id"];prompt=r["prompt"];refs=r["references"]
        for ref in refs:
            p.require(ref["id"] in reg and all(ref[k]==reg[ref["id"]][k] for k in ("id","path","sha256","owner","role")),"reference binding "+sid)
        p.require((prompt["image_prompt"] is None)==(tech=="text_overlay"),"visual prompt lock")
        b={**t,"blockers":list(dict.fromkeys(t["blockers"]+EXTRA[tech]+["owner_authorization_missing"]))}
        blockers.append(b)
        if tech!="text_overlay":
            p.require(bool(refs),"visual references required")
            images.append({"shot_id":sid,"episode":r["episode"],"scene_id":r["scene_id"],"technique":tech,"input_key":r["input_key"],"prompt_sha256":p.digest(prompt),"references":refs,"characters":prompt["characters"],"prop_ids":prompt["prop_ids"],"previous_shot":r["previous_shot"],"resolution":r["resolution"],"aspect_ratio":r["aspect_ratio"],"image_path":f"shot-images/{r['episode']}/{sid}.png","strategy_candidates":["reference_reuse","cpu_sd15","manual_composite","owner_approved_external"],"selected_strategy":None,"image_sha256":None,"owner_approved":False,"state":"missing_approved_image","render_authorized":False})
    p.require(len(images)==459,"visual count")
    selected=[r for r in rows if r["episode"]=="EP01" and r["start"]<30]
    p.require([(r["shot_id"],r["start"],r["end"],r["technique"]) for r in selected]==PILOT,"pilot source differs; no silent substitution")
    pilot=[]
    for r in selected:
        pilot.append({"shot_id":r["shot_id"],"scene_id":r["scene_id"],"technique":r["technique"],"start":r["start"],"end":r["end"],"start_frame":r["start"]*25,"end_frame":r["end"]*25,"frames":r["duration"]*25,"input_key":r["input_key"],"prompt_sha256":p.digest(r["prompt"]),"references":r["references"],"audio":r["audio"],"state":"blocked","render_authorized":False})
    p.require(sum(r["frames"] for r in pilot)==750,"pilot frames")
    p.require([a["line_id"] for r in pilot for a in r["audio"]]==["EP01-SC01-DL01","EP01-SC02-DL01","EP01-SC03-DL01"],"pilot dialogue")
    title=next(r for r in rows if r["technique"]=="text_overlay")
    p.require(title["shot_id"]=="EP11-SC18-SH02" and (title["start"],title["end"])==(175,180),"title lock")
    expected_title="CÔ VỢ HỢP ĐỒNG CỦA TỔNG TÀI\nHẾT\nHợp đồng có thể hết hạn, nhưng tình yêu chân thành thì không.\nCảm ơn bạn đã đồng hành cùng Minh Phong và An Nhiên suốt 11 tập phim. ❤️"
    p.require(title["prompt"]["overlay"]=={"start":175,"end":180,"text":expected_title,"method":"editor_text","readability_review":True},"exact ending text")
    research=p.load(HERE/"research-registry.json")
    p.require(research["authorization"]==POLICY,"research policy")
    sample=[]
    for tech in ("motion_2_5d","image_to_video","lip_sync"):
        group=[x for x in images if x["technique"]==tech]
        # Prefer pilot inputs; supplement with distinct later shots, including Minh Phong.
        chosen=[x for x in group if x["shot_id"] in {r["shot_id"] for r in pilot}]
        mp=next((x for x in group if x["shot_id"] not in {r["shot_id"] for r in chosen} and any(c["character"]=="CHAR-01" for c in x["characters"])),None)
        if mp and len(chosen)<4:chosen.append(mp)
        for x in group:
            if len(chosen)==4:break
            if x not in chosen:chosen.append(x)
        p.require(len(chosen)==4,"sample coverage")
        sample.extend({"shot_id":x["shot_id"],"technique":tech,"input_key":x["input_key"],"prompt_sha256":x["prompt_sha256"],"image_generation_authorized":False} for x in chosen)
    summary={k:v for k,v in inventory.items() if k!="tasks"}
    summary.update(policy=POLICY,baseline=BASE,assets=204,visual_shots=459,actual_wav_hashes_checked=checked,pilot_frames=750,pilot_shots=8,pilot_authorized=False,production_eta_seconds=None)
    return {"blocker-registry.json":{"tasks":blockers,"blocked":460,"render_ready":0,"render_authorized":False},"shot-image-inventory.json":{"images":images,"approved":0,"required":459,"render_authorized":False},"pilot-manifest.json":{"episode":"EP01","start":0,"end":30,"fps":25,"frames":750,"source_mode":mode,"shots":pilot,"render_authorized":False},"readiness-report.json":summary,"dependency-matrix.json":{"tasks":[{"shot_id":r["task_id"],"technique":r["technique"],"required":r["blockers"],"authorized":False} for r in blockers]},"image-qualification-plan.json":{"samples":sample,"total":12,"render_authorized":False},"hardware-budget.json":research["hardware"],"authorization-policy.json":POLICY,"typography-resolution.json":research["typography"],"title-binding.json":{"shot_id":title["shot_id"],"prompt":title["prompt"],"prompt_sha256":p.digest(title["prompt"]),"start":175,"end":180,"render_authorized":False}}
def safe_out(path):
    out=path.resolve()
    p.require(not path.is_symlink(),"output symlink forbidden")
    p.require(out==ROOT/"phase4i-local" or out==ROOT/"phase4i-ci","use dedicated phase4i-local or phase4i-ci directory")
    return out
def run(manifest,queue,out,audio_root=None):
    out=safe_out(out);docs=build(p.load(manifest),p.load(queue),asset_registry(),audio_root)
    p.require(not out.exists(),"output exists; archive or rename old planning output first")
    out.mkdir()
    for name,d in docs.items():
        with (out/name).open("x",encoding="utf-8") as f:json.dump(d,f,ensure_ascii=False,indent=2);f.write("\n")
    print(json.dumps(docs["readiness-report.json"],ensure_ascii=True))
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--manifest",type=Path,required=True);a.add_argument("--queue",type=Path,required=True);a.add_argument("--out",type=Path,required=True);a.add_argument("--audio",type=Path);x=a.parse_args();run(x.manifest,x.queue,x.out,x.audio)
