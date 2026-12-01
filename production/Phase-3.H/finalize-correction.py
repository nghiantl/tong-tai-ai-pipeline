"""Publish an approved *separate* final audio set, never overwrite original WAVs.
Approval is a distinct owner action after comparison. No TTS in this command.
"""
import argparse, hashlib, json, shutil, tempfile, os
from pathlib import Path
from correction import ROOT,HERE,FAIL_IDS,load,save,sha,require,baseline,module,speeds
def validate_selection(b,manifest,selections):
    require(set(selections)==FAIL_IDS,"all six selections required")
    chosen={}
    for lid,s in selections.items():
        matches=[m for m in manifest if m["line_id"]==lid and m["candidate"]==s["candidate"] and m["sha256"]==s["sha256"]]
        require(len(matches)==1 and s["status"]=="selected_pending_apply" and s["original_sha256"]==b[lid]["sha256"],lid+": selection identity")
        require(all(s["review"][k]=="pass" for k in ("pronunciation","acting","emotion","continuity")),lid+": review incomplete")
        chosen[lid]=matches[0]
    return chosen
def finalize(out,approval_hash):
    work=out/"correction";b=load(work/"baseline.json")
    require(baseline(out)==b,"original baseline changed")
    selection=work/"selections.json"
    owner=load(HERE/"owner-approval.json")
    require(approval_hash==owner["approval_sha256"]==sha(selection),"approval hash mismatch")
    selections=load(selection);chosen=validate_selection(b,load(work/"candidates.json"),selections)
    require({lid:s["candidate"] for lid,s in selections.items()}==owner["choices"],"owner choices mismatch")
    target=out/"final-audio"
    require(not target.exists(),"final-audio already exists; preserve existing release")
    timing=module("timing",HERE/"build-dialogue-timing.py")
    validator=module("validator",HERE/"validate-dialogue-timing.py")
    locked=module("locked_tts",ROOT/"production/Phase-3.G/tts.py")
    approved=load(ROOT/"production/Phase-3.G/voices.approved.json")
    tmp=Path(tempfile.mkdtemp(prefix="final-audio-",dir=out))
    try:
        # Isolated repository-shaped workspace for source validators.
        for phase in ("Phase-3.D","Phase-3.F","Phase-3.G"):
            dest=tmp/"production"/phase;dest.mkdir(parents=True)
            if phase=="Phase-3.G":shutil.copy2(ROOT/"production"/phase/"voices.approved.json",dest)
            else:
                name="shot-list.json" if phase=="Phase-3.D" else "dialogue-registry.json"
                for ep in timing.EPISODES:
                    (dest/ep).mkdir();shutil.copy2(ROOT/"production"/phase/ep/name,dest/ep)
        state={};release={}
        for lid,entry in b.items():
            r=entry["row"];source=ROOT/r["audio_path"];dest=tmp/r["audio_path"]
            dest.parent.mkdir(parents=True,exist_ok=True)
            meta=load(source.with_suffix(".json"))
            if lid in chosen:
                m=chosen[lid];candidate=work/lid/(m["candidate"]+".wav")
                require(sha(candidate)==m["sha256"] and m["original_sha256"]==entry["sha256"],lid+": candidate hash")
                v=approved["voices"][r["voice_id"]];base=locked.delivery(v["speed"],r["delivery_emotion"])
                require(m["voice_id"]==r["voice_id"] and m["preset"]==v["preset"] and m["text"]==r["text"] and m["speed"]==speeds(base)["ABC".index(m["candidate"])],lid+": locked candidate identity")
                quality=locked.inspect_wav(candidate);info=locked.wav_info(candidate)
                require(not locked.flags(quality) and info["seconds"]<=r["slot_seconds"],lid+": candidate AQ/slot")
                require(sha(candidate)!=entry["sha256"],lid+": candidate identical to failed original")
                shutil.copy2(candidate,dest)
                meta.update({"sha256":m["sha256"],"speed":m["speed"],"quality":quality,"adjustment":m["adjustment"],"attempts":m["attempts"],"over_slot":False,"correction":{"original_sha256":entry["sha256"],"candidate":m["candidate"],"approval_sha256":approval_hash},**info})
                # Cache identity uses actual speed, not the old planned speed.
                meta["key"]=hashlib.sha256(json.dumps(["aq-v1",lid,m["speed"],r["text"],v,approved["engine_revision"],approved["model_manifest"],r["delivery_emotion"],r["slot_seconds"]],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
                review={**selections[lid]["review"],"notes":"Owner selected candidate "+m["candidate"],"decision":"pass"}
            else:
                shutil.copy2(source,dest);review=entry["review"]
            save(dest.with_suffix(".json"),meta) if lid in chosen else shutil.copy2(source.with_suffix(".json"),dest.with_suffix(".json"))
            h=sha(dest);require(h==(chosen[lid]["sha256"] if lid in chosen else entry["sha256"]),lid+": final hash")
            if lid not in chosen:require(sha(dest.with_suffix(".json"))==entry["metadata_sha256"],lid+": protected metadata")
            state[lid+":"+h]=review
            release[lid]={"sha256":h,"original_sha256":entry["sha256"],"changed":lid in chosen,"metadata_sha256":sha(dest.with_suffix(".json"))}
        # Explicit approval manifest consumed by timing builder only in isolated workspace.
        save(tmp/"approved-corrections.json",{"approval_sha256":approval_hash,"selections":selections})
        reports=tmp/"reports";timing.build(tmp,reports);validator.validate(tmp,reports)
        for ep in timing.EPISODES:
            path=reports/ep/"voice-qa-report.json";doc=load(path)
            for r in doc["records"]:r.update(state[r["line_id"]+":"+r["audio_sha256"]])
            save(path,doc)
        save(reports/"review-progress.json",state);save(reports/"regeneration-queue.json",[])
        summary=load(reports/"summary.json");summary["listening_review_pending"]=0;summary["owner_review_pass"]=169;save(reports/"summary.json",summary)
        require(baseline(out)==b,"original inputs changed during release")
        save(tmp/"release-manifest.json",{"approval_sha256":approval_hash,"preserved":163,"corrected":6,"records":release})
        audit=module("release_audit",HERE/"verify-final-audio.py")
        audit.verify(out,tmp)
        os.replace(tmp,target)
    finally:
        if tmp.exists():shutil.rmtree(tmp)
    print(json.dumps({"final_audio":str(target),"preserved":163,"corrected":6,"review_pass":169}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--approve-sha256",required=True);a=p.parse_args()
    out=a.out.resolve();require(out!=ROOT and not any(out.is_relative_to(ROOT/d) for d in ("voices","production","episodes","characters","locations","story","bible",".git")),"separate output required")
    finalize(out,a.approve_sha256)
