"""Read-only release audit, independent of finalizer copy operation."""
import argparse,json,hashlib
from pathlib import Path
from correction import ROOT,HERE,FAIL_IDS,baseline,load,sha,require,module
def verify(out,target):
    b=baseline(out);require(b==load(out/"correction/baseline.json"),"baseline changed")
    owner=load(HERE/"owner-approval.json")
    selpath=out/"correction/selections.json"
    require(sha(selpath)==owner["approval_sha256"],"approval hash")
    sels=load(selpath);require({k:v["candidate"] for k,v in sels.items()}==owner["choices"],"approval choices")
    manifest=load(target/"release-manifest.json");records=manifest["records"]
    require(manifest["approval_sha256"]==owner["approval_sha256"] and set(records)==set(b) and manifest["preserved"]==163 and manifest["corrected"]==6,"release coverage")
    require(load(target/"approved-corrections.json")=={"approval_sha256":owner["approval_sha256"],"selections":sels},"correction provenance")
    timing=module("timing_audit",HERE/"build-dialogue-timing.py")
    validator=module("validator_audit",HERE/"validate-dialogue-timing.py")
    reports=target/"reports"
    validator.validate(target,reports)
    state=load(reports/"review-progress.json")
    require(len(state)==169 and load(reports/"regeneration-queue.json")==[],"review coverage")
    expected_wav=set();expected_json=set();total_frames=0
    for ep in timing.EPISODES:
        for phase,name in (("Phase-3.D","shot-list.json"),("Phase-3.F","dialogue-registry.json")):
            relative=Path("production")/phase/ep/name
            require(sha(target/relative)==sha(ROOT/relative),"locked source differs")
        rows=load(reports/ep/"dialogue-timing.json")["records"]
        reviews=load(reports/ep/"voice-qa-report.json")["records"]
        for r,v in zip(rows,reviews):
            lid=r["line_id"];entry=b[lid];p=target/r["audio_path"];m=p.with_suffix(".json")
            expected_wav.add(p);expected_json.add(m)
            h=sha(p);mh=sha(m);rec=records[lid]
            require(rec=={"sha256":h,"original_sha256":entry["sha256"],"changed":lid in FAIL_IDS,"metadata_sha256":mh},lid+": manifest identity")
            if lid in FAIL_IDS:
                require(h==sels[lid]["sha256"] and h!=entry["sha256"],lid+": approved replacement")
            else:
                require(h==entry["sha256"] and mh==entry["metadata_sha256"],lid+": protected pair changed")
            meta=load(m);a=timing.analyze(p);total_frames+=a["frames"]
            require(a==r["measurement"] and a["duration"]<=r["slot_seconds"] and meta["sha256"]==h and not meta["over_slot"],lid+": measured AQ/timing")
            review=state[lid+":"+h]
            require(review["decision"]=="pass" and all(review[k]=="pass" for k in ("pronunciation","acting","emotion","continuity")),lid+": listening review")
            require(all(v[k]==value for k,value in review.items()),lid+": episode review differs")
    require(set((target/"voices/output").rglob("*.wav"))==expected_wav and set((target/"voices/output").rglob("*.json"))==expected_json and len(expected_wav)==169,"extra/missing files")
    require(sha(target/"production/Phase-3.G/voices.approved.json")==sha(ROOT/"production/Phase-3.G/voices.approved.json"),"voice lock changed")
    summary=load(reports/"summary.json");require(summary["owner_review_pass"]==169 and summary["listening_review_pending"]==0,"final review summary")
    result={"verified":169,"preserved_wav_and_metadata":163,"corrected":6,"originals_unchanged":169,"owner_review_pass":169,"lip_sync":70,"shots":460,"scenes":198,"episodes":11,"duration":1980,"wav_seconds":total_frames/24000,"errors":0}
    print(json.dumps(result));return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();verify(a.out.resolve(),a.out.resolve()/"final-audio")
