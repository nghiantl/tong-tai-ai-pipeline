"""Derive reproducible risk and qualification plans without modifying the manifest."""
import argparse,importlib.util,json
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
def module(name,file):
    s=importlib.util.spec_from_file_location(name,HERE/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
b=module("manifest","build-production-manifest.py")
h=module("hardware","hardware-preflight.py")
def classify(r):
    p=r["prompt"];q=r["shot"];risks=[]
    def add(code,severity,action):risks.append({"code":code,"severity":severity,"action":action})
    if p["prop_ids"]:add("prop_reference_unverified","review","Verify required props against locked source; no invented references")
    if any(c["expression"] is None for c in p["characters"]):add("expression_text_only","review","Preserve MASTER identity; review expression after render")
    if r["duration"]<2:add("short_shot","compatibility","Test renderer minimum duration; trim to locked interval without changing story")
    if any(a["pacing"]["priority_review"] for a in r["audio"]):add("long_post_roll","review","Review cinematic beats and visual pacing")
    if any("Verify action remains legible" in x for x in r["review_flags"]):add("movement_mouth_hidden","review","Check action and offscreen mouth constraints")
    if any("WARN-" in x for x in p["review_flags"]+p["continuity"]["constraints"]):add("locked_warning","review","Retain all source warnings and continuity constraints")
    if p["overlay"]:add("overlay_readability","review","Use editor text and verify readability")
    if q["lip_sync"]:add("lip_sync_qualification","qualification","Measure actual audiovisual sync; RMS is not phoneme alignment")
    return risks
def reports(manifest,registry):
    rows=manifest["shots"];ids=[r["shot_id"] for r in rows]
    b.require(len(rows)==len(set(ids))==460,"shot coverage")
    assets={r["id"]:r for r in registry}
    b.require(len(assets)==len(registry)==204,"asset coverage")
    counts=Counter();usage=Counter();riskrows=[];short=[];selected={}
    for r in rows:
        b.require(r["input_key"]==b.digest({k:v for k,v in r.items() if k!="input_key"}),"input key")
        b.require(r["status"]=="planned_blocked" and r["blockers"],"render gate")
        risks=classify(r);counts.update(x["code"] for x in risks)
        riskrows.append({"shot_id":r["shot_id"],"technique":r["technique"],"risks":risks,"source_flags":r["review_flags"],"blockers":r["blockers"]})
        for ref in r["references"]:
            b.require(ref["id"] in assets and all(assets[ref["id"]][k]==ref[k] for k in ("id","path","owner","role","sha256")),"reference mismatch")
            usage[ref["id"]]+=1
        if r["duration"]<2:short.append({"shot_id":r["shot_id"],"technique":r["technique"],"duration":r["duration"],"policy":"qualify minimum duration then trim; preserve locked interval"})
        tech=r["technique"]
        if tech not in selected:selected[tech]=[]
        selected[tech].append((r,risks))
    plan=[]
    for tech,items in sorted(selected.items()):
        candidates={}
        def choose(reason,eligible):
            if eligible:
                r=min(eligible,key=lambda x:(x["duration"],x["shot_id"]))
                candidates.setdefault(r["shot_id"],{"shot_id":r["shot_id"],"technique":tech,"duration":r["duration"],"input_key":r["input_key"],"reasons":[]})["reasons"].append(reason)
        choose("baseline",[r for r,_ in items if r["duration"]>=2] or [r for r,_ in items])
        choose("short_duration",[r for r,_ in items if r["duration"]<2])
        for code in ("prop_reference_unverified","expression_text_only","long_post_roll","movement_mouth_hidden"):
            choose(code,[r for r,rr in items if any(x["code"]==code for x in rr)])
        plan.extend(candidates.values())
    base={"mode":manifest["mode"],"manifest_sha256":b.digest(manifest)}
    return {"production-risk-report":{**base,"shots":riskrows,"counts":dict(counts),"render_authorized":False},"reference-utilization":{**base,"registered":204,"used":len(usage),"unused":204-len(usage),"links":sum(usage.values()),"assets":[{"id":k,"path":v["path"],"references":usage[k]} for k,v in sorted(assets.items())]},"short-shot-report":{**base,"threshold_seconds":2,"count":len(short),"by_technique":dict(Counter(r["technique"] for r in short)),"shots":short},"renderer-test-plan":{**base,"status":"proposed_not_authorized","shots":plan,"required_checks":["rights and hardware compatibility","wall-clock time","peak RAM/VRAM","disk usage","identity and wardrobe","motion and mouth constraints","exact duration and format","visual QA"],"no_renderer_selected":True}}
def run(out,fixture=False,verify=False):
    out=b.safe_output(out)
    manifest=b.load(out/"shot-production-manifest.json");summary=b.load(out/"summary.json");queue=b.load(out/"production-task-queue.json")
    mode="synthetic_fixture" if fixture else "measured_local"
    b.require(manifest["mode"]==summary["mode"]==queue["mode"]==mode,"mode")
    b.require(summary["manifest_sha256"]==b.digest(manifest),"manifest hash")
    b.require(len(queue["tasks"])==460 and all(t["shot_id"]==r["shot_id"] and t["input_key"]==r["input_key"] and t["state"]=="blocked" and t["blockers"]==r["blockers"] for t,r in zip(queue["tasks"],manifest["shots"])),"queue integrity")
    docs=reports(manifest,b.load(b.ROOT/"production/Phase-3.A/asset-registry.json"))
    if verify:
        for name,doc in docs.items():b.require(b.load(out/(name+".json"))==doc,name+" differs")
        hw=b.load(out/"hardware-preflight.json")
        b.require(hw["mode"]==("synthetic_fixture" if fixture else "local_inventory") and hw["render_authorized"] is False,"hardware mode")
        b.require(hw["findings"]==h.gates(hw["system_disk"],hw["production_disk"],hw["ffmpeg"],hw["ffprobe"]),"hardware gates")
    else:
        for name,doc in docs.items():b.save(out/(name+".json"),doc)
        if fixture:
            d={"available":True,"free_bytes":100*h.GIB};f={"available":True,"encoders":["libx264"]}
            hw={"mode":"synthetic_fixture","system_disk":d,"production_disk":d,"ffmpeg":f,"ffprobe":f,"findings":h.gates(d,d,f,f),"render_authorized":False}
        else:hw=h.inventory(out)
        b.save(out/"hardware-preflight.json",hw)
    print(json.dumps({"mode":mode,"shots":460,"risk_counts":docs["production-risk-report"]["counts"],"references_used":docs["reference-utilization"]["used"],"short_shots":docs["short-shot-report"]["count"],"test_shots":len(docs["renderer-test-plan"]["shots"]),"hardware_findings":hw["findings"],"render_authorized":False,"errors":0}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--fixture",action="store_true");p.add_argument("--verify",action="store_true");a=p.parse_args();run(a.out,a.fixture,a.verify)
