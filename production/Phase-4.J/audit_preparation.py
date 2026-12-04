"""Cross-check acquisition documents and locked Phase4I sample IDs without executing AI."""
import argparse,json,sys
from pathlib import Path
import prepare as p
SAMPLES=["EP01-SC01-SH02","EP01-SC02-SH01","EP01-SC02-SH03","EP01-SC05-SH01","EP01-SC03-SH01","EP01-SC03-SH02","EP01-SC03-SH03","EP01-SC05-SH02","EP01-SC01-SH01","EP01-SC02-SH02","EP01-SC07-SH02","EP01-SC06-SH02"]
def audit(reg,policy,rights,lock):
    p.validate_registry(reg)
    for d in (policy,lock):
        for k in ("download_authorized","inference_authorized","render_authorized"):
            p.require(d[k] is False,k)
        p.require(d["owner_approval"] is None,"approval")
    p.require(policy["paid_services_authorized"] is False and policy["network_actions_implemented"] is False,"network gate")
    p.require(rights["commercial_clearance"] is False and rights["owner_approval"] is None,"rights")
    p.require(len(rights["components"])==3 and all(x["cleared"] is False for x in rights["components"]) and [x["license_sha256"] for x in rights["components"]]==[reg["model"]["license_sha256"],reg["runtime"]["license_sha256"],None],"component rights")
    m=reg["model"];a,b=policy["allowlist_candidates"]
    p.require((a["filename"],a["url"],a["bytes"],a["sha256"])==(m["filename"],m["candidate_url"],m["size_bytes"],m["sha256"]),"model allowlist")
    p.require(b["filename"]=="sd-master-95bb623-bin-win-cpu-x64.zip" and b["url"]=="https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1173-95bb623/"+b["filename"] and b["bytes"]==reg["runtime"]["archive_bytes"] and b["sha256"]==reg["runtime"]["archive_sha256"],"runtime candidate")
    p.require(lock["state"]=="incomplete" and lock["rights_confirmed"] is False,"lock state")
    p.require(all(lock["model"][k]==m[k] for k in ("revision","filename","sha256")) and lock["model"]["bytes"]==m["size_bytes"] and lock["model"]["actual_verified"] is False and lock["model"]["license_sha256"]==m["license_sha256"],"model lock")
    r=lock["runtime"];p.require(r["tag"]==reg["runtime"]["candidate_tag"] and r["actual_verified"] is False and all(r[k]==reg["runtime"][k] for k in ("commit","archive_sha256","archive_bytes","license_sha256")) and all(r[k] is None for k in ("executable_sha256","dependency_manifest")),"runtime lock")
    return {"errors":0,"stage":"A_preparation","candidate_files":2,"download_authorized":False,"inference_authorized":False,"render_authorized":False,"blocked":460,"runtime_lock_complete":False}
def sample_audit(folder):
    s=p.load(folder/"image-qualification-plan.json");i=p.load(folder/"shot-image-inventory.json");b=p.load(folder/"blocker-registry.json");pilot=p.load(folder/"pilot-manifest.json")
    from collections import Counter
    rows=s["samples"];images={x["shot_id"]:x for x in i["images"]}
    p.require([x["shot_id"] for x in rows]==SAMPLES and len(set(SAMPLES))==12,"sample order")
    p.require(len(images)==459 and i["approved"]==0 and b["blocked"]==460 and b["render_ready"]==0,"inventory")
    p.require(Counter(x["technique"] for x in rows)=={"motion_2_5d":4,"image_to_video":4,"lip_sync":4},"routes")
    p.require(len(pilot["shots"])==8 and pilot["frames"]==750 and {x["shot_id"] for x in pilot["shots"]}<=set(SAMPLES),"pilot")
    for x in rows:
        y=images[x["shot_id"]]
        p.require(all(x[k]==y[k] for k in ("technique","input_key","prompt_sha256")) and x["image_generation_authorized"] is False and y["owner_approved"] is False,"sample binding")
    p.require(all(d["render_authorized"] is False for d in (s,i,b,pilot)),"production lock")
    return {"samples":12,"pilot_coverage":8,"visual_requirements":459,"blocked":460,"render_authorized":False}
def main():
    a=argparse.ArgumentParser();a.add_argument("--phase4i",type=Path);x=a.parse_args()
    d=audit(*(p.load(p.HERE/n) for n in ("model-registry.json","download-policy.json","license-review.json","model-runtime.lock.json")))
    if x.phase4i:d.update(sample_audit(x.phase4i))
    print(json.dumps(d))
if __name__=="__main__":main()
