"""Independent read-only audit of Phase4I planning outputs; no planner invocation."""
import argparse,json,re,sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"production/Phase-4.G"))
import engine_plan as p
NAMES={"blocker-registry.json","shot-image-inventory.json","pilot-manifest.json","readiness-report.json","dependency-matrix.json","title-binding.json","image-qualification-plan.json","hardware-budget.json","authorization-policy.json","typography-resolution.json"}
def check_research(d):
    policy=d["authorization"]
    p.require(policy=={"scope":"planning_only","render_authorized":False,"download_authorized":False,"paid_services_authorized":False,"media_generation_authorized":False,"technique_change_authorized":False,"pilot_authorized":False,"production_eta_seconds":None,"parallel_tasks":1},"policy")
    candidates=d["candidates"];ids={x["id"]:x for x in candidates}
    p.require(len(ids)==len(candidates)==13 and Counter(x["route"] for x in candidates)=={"image":3,"i2v":5,"lip":4,"text":1},"candidate coverage")
    for x in candidates:
        p.require(all(x[k] is False for k in ("commercial_clearance","runtime_qualified","download_authorized","render_authorized")),"candidate authorization")
        p.require(all(x[k] is None for k in ("pinned_revision","download_bytes","peak_ram_bytes","peak_vram_bytes","benchmark_seconds")),"unmeasured model evidence")
        p.require(x["source"].startswith("https://") and x["weights_source"].startswith("https://") and bool(x["license_review"]) and bool(x["compatibility"]),"candidate provenance")
    p.require(all(ids[k]["decision"]=="rejected" for k in ("ltx09","wav2lip")),"restricted models")
    p.require(all(ids[k]["decision"]=="priority_research" for k in ("sd15-cpp","ltx098","sadtalker","noto-emoji")),"research priority")
    h=d["hardware"];p.require(h["cuda"] is False and h["vram_gib"]==[1,2] and h["backend"]=="CPU" and h["batch_size"]==h["parallel_tasks"]==1,"hardware")
    p.require(h["new_service_cost_vnd"]==0 and h["system_min_gib"]==3 and h["output_min_gib"]==30 and h["proposed_ram_ceiling_gib"]<h["ram_gib"],"budget")
    p.require(abs(sum(h["disk_budget_gib"].values())-h["observed_d_free_gib"])<.001 and h["disk_budget_gib"]["reserved_free"]>=30,"disk allocation")
    t=d["typography"];p.require(t["required"]=="❤️" and t["codepoints"]==["U+2764","U+FE0F"] and t["asset_sha256"] is None and t["selected_revision"] is None and t["visual_qualified"] is False and t["render_authorized"] is False,"emoji gate")
    p.require((t["shot_id"],t["start"],t["end"],t["frames"])==("EP11-SC18-SH02",175,180,125),"title timing")
def verify(manifest,queue,docs,research,reg,audio=None):
    check_research(research)
    inv=p.inventory(manifest,queue,p.load(ROOT/"production/Phase-4.B/renderer-registry.json"))
    p.require(set(docs)==NAMES,"report coverage")
    rows=manifest["shots"];by={r["shot_id"]:r for r in rows};mode=manifest["mode"]
    p.require(len(reg)==204,"assets")
    blockers=docs["blocker-registry.json"];images=docs["shot-image-inventory.json"];pilot=docs["pilot-manifest.json"];dep=docs["dependency-matrix.json"];summary=docs["readiness-report.json"]
    p.require((blockers["blocked"],blockers["render_ready"],blockers["render_authorized"])==(460,0,False) and blockers["render_authorized"] is False,"blocker gate")
    p.require(len(blockers["tasks"])==len(dep["tasks"])==460,"dependency coverage")
    extra={"motion_2_5d":["approved_shot_image_missing","real_visual_qa_pending"],"image_to_video":["approved_shot_image_missing","real_i2v_not_qualified"],"lip_sync":["approved_shot_image_missing","real_lipsync_not_qualified"],"text_overlay":["locked_heart_glyph_and_typography_pending"]}
    for r,t,b,z in zip(rows,inv["tasks"],blockers["tasks"],dep["tasks"]):
        expected=list(dict.fromkeys(t["blockers"]+extra[r["technique"]]+["owner_authorization_missing"]))
        p.require(b=={**t,"blockers":expected},"blocker binding")
        p.require(z=={"shot_id":r["shot_id"],"technique":r["technique"],"required":expected,"authorized":False},"dependency binding")
        for ref in r["references"]:
            p.require(ref["id"] in reg and all(ref[k]==reg[ref["id"]][k] for k in ("id","path","sha256","owner","role")),"reference binding")
    visual=[r for r in rows if r["technique"]!="text_overlay"]
    p.require(len(visual)==len(images["images"])==images["required"]==459 and images["approved"]==0 and images["render_authorized"] is False,"image coverage")
    for r,x in zip(visual,images["images"]):
        p.require(r["prompt"]["image_prompt"] is not None and bool(r["references"]),"visual source")
        expected={"shot_id":r["shot_id"],"episode":r["episode"],"scene_id":r["scene_id"],"technique":r["technique"],"input_key":r["input_key"],"prompt_sha256":p.digest(r["prompt"]),"references":r["references"],"characters":r["prompt"]["characters"],"prop_ids":r["prompt"]["prop_ids"],"previous_shot":r["previous_shot"],"resolution":r["resolution"],"aspect_ratio":r["aspect_ratio"],"image_path":f"shot-images/{r['episode']}/{r['shot_id']}.png","strategy_candidates":["reference_reuse","cpu_sd15","manual_composite","owner_approved_external"],"selected_strategy":None,"image_sha256":None,"owner_approved":False,"state":"missing_approved_image","render_authorized":False}
        p.require(x==expected,"image binding")
    selection=[r for r in rows if r["episode"]=="EP01" and r["start"]<30]
    p.require(len(selection)==len(pilot["shots"])==8 and (pilot["episode"],pilot["start"],pilot["end"],pilot["fps"],pilot["frames"],pilot["source_mode"])==("EP01",0,30,25,750,mode) and pilot["render_authorized"] is False,"pilot metadata")
    p.require(Counter(r["technique"] for r in selection)=={"motion_2_5d":3,"image_to_video":3,"lip_sync":2},"pilot routes")
    for r,x in zip(selection,pilot["shots"]):
        p.require(x=={"shot_id":r["shot_id"],"scene_id":r["scene_id"],"technique":r["technique"],"start":r["start"],"end":r["end"],"start_frame":r["start"]*25,"end_frame":r["end"]*25,"frames":r["duration"]*25,"input_key":r["input_key"],"prompt_sha256":p.digest(r["prompt"]),"references":r["references"],"audio":r["audio"],"state":"blocked","render_authorized":False},"pilot binding")
    p.require(sum(x["frames"] for x in pilot["shots"])==750 and [a["line_id"] for x in pilot["shots"] for a in x["audio"]]==["EP01-SC01-DL01","EP01-SC02-DL01","EP01-SC03-DL01"],"pilot timing/audio")
    title=by["EP11-SC18-SH02"];t=docs["title-binding.json"]
    p.require(t=={"shot_id":title["shot_id"],"prompt":title["prompt"],"prompt_sha256":p.digest(title["prompt"]),"start":175,"end":180,"render_authorized":False},"title binding")
    p.require(title["prompt"]["overlay"]["text"]=="CÔ VỢ HỢP ĐỒNG CỦA TỔNG TÀI\nHẾT\nHợp đồng có thể hết hạn, nhưng tình yêu chân thành thì không.\nCảm ơn bạn đã đồng hành cùng Minh Phong và An Nhiên suốt 11 tập phim. ❤️","title exact text")
    sample=docs["image-qualification-plan.json"];ss=sample["samples"]
    p.require(sample["total"]==len(ss)==len({x["shot_id"] for x in ss})==12 and sample["render_authorized"] is False,"sample count")
    p.require(Counter(x["technique"] for x in ss)=={"motion_2_5d":4,"image_to_video":4,"lip_sync":4},"sample routes")
    p.require({x["shot_id"] for x in pilot["shots"]}<={x["shot_id"] for x in ss},"pilot sample coverage")
    for x in ss:
        r=by[x["shot_id"]];p.require(x=={"shot_id":r["shot_id"],"technique":r["technique"],"input_key":r["input_key"],"prompt_sha256":p.digest(r["prompt"]),"image_generation_authorized":False},"sample binding")
    p.require(docs["hardware-budget.json"]==research["hardware"] and docs["authorization-policy.json"]==research["authorization"] and docs["typography-resolution.json"]==research["typography"],"research binding")
    lines=[a for r in rows for a in r["audio"]];p.require(len(lines)==len({a["line_id"] for a in lines})==169,"audio coverage")
    checked=0
    if mode=="measured_local":
        p.require(audio is not None and audio.name=="final-audio","audio root")
        root=audio.resolve()
        for a in lines:
            x=(root/a["path"]).resolve();p.require(x.is_relative_to(root) and x.name==a["line_id"]+".wav" and p.sha(x)==a["sha256"],"audio hash")
            checked+=1
    else:p.require(audio is None and all(a["sha256"] is None for a in lines),"fixture isolation")
    expected={k:v for k,v in inv.items() if k!="tasks"}
    expected.update(policy=research["authorization"],baseline="3a002b76a21f7efda67f00b39c18826fa6b4bb8d",assets=204,visual_shots=459,actual_wav_hashes_checked=checked,pilot_frames=750,pilot_shots=8,pilot_authorized=False,production_eta_seconds=None)
    p.require(summary==expected,"summary binding")
    return {"errors":0,"reports":10,"assets":204,"shots":460,"visual_shots":459,"audio_links":169,"actual_wav_hashes_checked":checked,"pilot_frames":750,"sample_shots":12,"blocked":460,"render_ready":0,"render_authorized":False}
def main():
    a=argparse.ArgumentParser();a.add_argument("--manifest",type=Path,required=True);a.add_argument("--queue",type=Path,required=True);a.add_argument("--out",type=Path,required=True);a.add_argument("--audio",type=Path);x=a.parse_args()
    reg={r["id"]:r for r in p.load(ROOT/"production/Phase-3.A/asset-registry.json")}
    for r in reg.values():
        path=(ROOT/r["path"]).resolve();p.require(path.is_relative_to(ROOT) and p.sha(path)==r["sha256"],"asset bytes")
    docs={n:p.load(x.out/n) for n in NAMES}
    p.require({f.name for f in x.out.iterdir()}==NAMES,"unexpected output files")
    print(json.dumps(verify(p.load(x.manifest),p.load(x.queue),docs,p.load(HERE/"research-registry.json"),reg,x.audio)))
if __name__=="__main__":main()
