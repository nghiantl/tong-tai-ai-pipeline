"""Fail-closed structural validator; not a license or runtime certification."""
import json
from pathlib import Path
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parent
COUNTS={"motion_2_5d":295,"text_overlay":1,"image_to_video":94,"lip_sync":70}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def validate(d):
    need(d["schema"]==1 and d["scope"]=="research_and_configuration_only","scope")
    need(d["baseline"]=="14b688e10a06ac4bb4b3f6023e3e52427d537266","baseline")
    need(d["policy"]=={"system_min_gib":3,"system_recommended_gib":5,"production_min_gib":30,"parallel_tasks":1,"offline_first":True,"paid_services_authorized":False,"downloads_authorized":False,"render_authorized":False},"policy")
    h=d["hardware"]
    need(h["encoder_baseline"]=="libx264" and h["acceleration_candidate"]=="h264_qsv" and h["alternative"]=="h264_amf" and h["cuda_available"] is False,"hardware profile")
    rows=d["candidates"]; ids={r["id"]:r for r in rows}
    need(len(ids)==len(rows)==10,"candidate coverage")
    need(set(ids)=={"ffmpeg-motion","opencv-motion","blender-motion","ffmpeg-text","pillow-text","wan-i2v","ltx-i2v","wav2lip","sadtalker","musetalk"},"candidate identities")
    for r in rows:
        need(r["technique"] in COUNTS and r["decision"] in {"candidate_primary","candidate_fallback","deferred","blocked_hardware","rejected"},"decision")
        need(r["commercial_status"] in {"conditional","unresolved","prohibited"},"rights status")
        need(r["runtime_qualified"] is False and r["render_authorized"] is False and r["pinned_revision"] is None,"no unauthorized qualification")
        need(all(r[k] for k in ("version","code_license","weights_license","compatibility","resources","blockers","sources")),"missing evidence")
        need(all(urlparse(s).scheme=="https" and urlparse(s).hostname in {"ffmpeg.org","opencv.org","www.blender.org","github.com","huggingface.co"} for s in r["sources"]),"unapproved source host")
        need(r["estimated_service_cost"]=="no purchase authorized","cost")
    need(ids["wav2lip"]["commercial_status"]=="prohibited" and ids["wav2lip"]["decision"]=="rejected","noncommercial model")
    need(ids["musetalk"]["commercial_status"]=="unresolved" and ids["sadtalker"]["commercial_status"]=="unresolved","unresolved rights")
    need(ids["ltx-i2v"]["commercial_status"]=="prohibited" and ids["ltx-i2v"]["decision"]=="rejected","LTX v0.9 research-only")
    need(ids["wan-i2v"]["decision"]=="blocked_hardware" and ids["musetalk"]["decision"]=="blocked_hardware","hardware gate")
    routes=d["routes"];need(len(routes)==4 and {r["technique"]:r["shots"] for r in routes}==COUNTS,"route coverage")
    for r in routes:
        t=r["technique"]
        if t in ("image_to_video","lip_sync"):
            need(r["primary"] is None and r["fallback"] is None and r["state"]=="blocked_no_qualified_renderer","no silent downgrade")
        else:
            expected=("ffmpeg-motion","opencv-motion") if t=="motion_2_5d" else ("ffmpeg-text","pillow-text")
            need((r["primary"],r["fallback"])==expected and r["state"]=="planning_candidate","route choice")
            for field,decision in (("primary","candidate_primary"),("fallback","candidate_fallback")):
                c=ids[r[field]];need(c["technique"]==t and c["decision"]==decision and c["commercial_status"]=="conditional","route eligibility")
    need(d["total_shots"]==460 and d["blocked"]==460 and d["render_ready"]==0,"production gate")
    return {"candidates":len(rows),"techniques":len(routes),"shots":460,"render_ready":0,"blocked":460,"errors":0}
def validate_qa(rows):
    need([r["id"] for r in rows]==[f"QA-{i:03d}" for i in range(1,101)],"QA ids")
    need(len({r["criterion"] for r in rows})==100,"duplicate criteria")
    need(all(r["evidence_required"] for r in rows),"QA evidence")
    states=[r["status"] for r in rows]
    need(states==["pending_evidence"]*100 or states==["accepted"]*97+["pending_final_ci"]*2+["accepted"],"QA state transition")
    if states[0]=="accepted":need(all(r.get("evidence") and r.get("scope_note") for r in rows),"missing acceptance evidence")
if __name__=="__main__":
    validate_qa(json.loads((ROOT/"qa-checklist.json").read_text(encoding="utf-8")))
    print(json.dumps(validate(json.loads((ROOT/"renderer-registry.json").read_text(encoding="utf-8")))))
