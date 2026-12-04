"""Reference conditioning trial, distinct from approved shot candidates."""
import argparse,json,os,platform,re
from pathlib import Path
import prepare as p
import qualification_plan as q
import shot_candidate_runner as shots
import runtime_acquisition as acq
import benchmark_runner as bench
import windows_resource_guard as guard

REFERENCE_APPROVAL_SHA256=None
def trial_plan(plan):
    return {"scope":"reference_trial_plan_only","source_plan_sha256":q.digest(plan),"available_jobs":[{"shot_id":j["shot_id"],"source_fingerprint":j["source_fingerprint"],"refs":[{k:r[k] for k in ("id","owner","role","sha256")} for r in j["references"]],"characters":j["prompt"]["characters"]} for j in plan["jobs"]],"per_trial":{"strategy":"cpu_sd15_img2img","strength_candidates":[0.25,0.45],"maximum_trials":2,"third_trial_requires_correction_review":True},"adapter_deferred":True,"inpainting_unqualified":True,"multi_character_identity_not_guaranteed":True,**q.DENIED}
def gate(plan,selection):
    p.require(REFERENCE_APPROVAL_SHA256 is not None,"reference trial approval not committed")
    f=p.HERE/"REFERENCE-APPROVAL.json";p.require(f.is_file() and p.sha(f)==REFERENCE_APPROVAL_SHA256,"reference approval binding")
    d=p.load(f)
    p.require(d["scope"]=="reference_trials_only" and d["plan_sha256"]==q.digest(plan) and d["reference_inference_authorized"] is True and d["production_render_authorized"] is False,"reference scope")
    p.require(q.digest(selection) in d["approved_selection_sha256"],"unapproved trial settings")
    p.require(len(d["approved_selection_sha256"])<=3*12 and len(set(d["approved_selection_sha256"]))==len(d["approved_selection_sha256"]),"approved trial budget")
    bench.gate()
    bench.require_full_rights_for_film()
    a=p.HERE/"BENCHMARK-ACCEPTANCE.json";p.require(a.is_file() and p.sha(a)==d["benchmark_acceptance_sha256"],"benchmark acceptance")
def run(plan,selection,out,offline):
    gate(plan,selection)
    p.require(platform.system()=="Windows" and offline is True,"Windows offline confirmation")
    p.require(out.is_absolute() and out.drive.upper()=="D:" and out.parent==Path(r"D:\Phase4J-UAT") and out.parent.resolve()==out.parent and re.fullmatch(r"Reference-Trials-[A-Za-z0-9-]+",out.name),"dedicated reference workspace")
    p.require(p.preflight(Path(r"D:\AI-Models"))["preflight_pass"],"fresh preflight")
    p.verify_existing_model(bench.MODEL);q.existing_runtime(acq.ARCHIVE,acq.TARGET)
    j={x["shot_id"]:x for x in plan["jobs"]}[selection["shot_id"]]
    p.require(selection["source_fingerprint"]==j["source_fingerprint"],"reference source")
    settings=selection["settings"]
    p.require(settings["strategy"]=="cpu_sd15_img2img","single-init trial only")
    trial=selection["trial_id"];p.require(trial in ("T1","T2","T3"),"trial id")
    if trial in ("T1","T2"):p.require(settings["strength"]=={"T1":0.25,"T2":0.45}[trial],"initial trial strengths")
    out.mkdir(exist_ok=True);p.require(out.resolve()==out,"workspace path")
    shot=out/j["shot_id"];shot.mkdir(exist_ok=True);p.require(shot.resolve()==shot,"shot path")
    if trial=="T3":
        p.require((shot/"T1"/"trial.json").is_file() and (shot/"T2"/"trial.json").is_file() and selection.get("correction_reason"),"explicit correction evidence")
    target=shot/trial;image=target/"trial.png";log=target/"trial.log"
    argv,key=shots.command(j,settings,image)
    lock=out/".reference.lock";handle=lock.open("x")
    try:
        target.mkdir();p.require(target.resolve()==target,"trial path")
        env=dict(os.environ);env["PATH"]=str(acq.TARGET)+os.pathsep+str(Path(env["SystemRoot"])/"System32");env["HF_HUB_OFFLINE"]="1";env["TRANSFORMERS_OFFLINE"]="1";env["TEMP"]=env["TMP"]=r"D:\AI-Models\Temp"
        p.require(Path(env["TEMP"]).is_dir(),"existing D temp")
        b=q.benchmark_plan();stats=guard.guarded_run(argv,acq.TARGET,env,log,b["timeout_seconds"],b["ram_ceiling_bytes"],Path(env["SystemDrive"]+"/"),out,b["system_reserve_bytes"],b["output_reserve_bytes"])
        p.require(stats["exit_code"]==0 and not stats["timed_out"] and not stats["resource_guard_triggered"],"trial execution failed")
        q.png_dimensions(image,(settings["width"],settings["height"]))
        result={"scope":"reference_trial_only","shot_id":j["shot_id"],"trial_id":trial,"selection_sha256":q.digest(selection),"source_fingerprint":j["source_fingerprint"],"settings":settings,"cache_key":key,"image":{"path":image.relative_to(out).as_posix(),"sha256":p.sha(image)},"log":{"path":log.relative_to(out).as_posix(),"sha256":p.sha(log)},"resource":stats,"identity_approved":False,"owner_approved":False,"render_authorized":False}
        bench.atomic_report(target/"trial.json",result);return result
    finally:handle.close();lock.unlink()
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["plan","run"]);a.add_argument("--manifest",type=Path,required=True);a.add_argument("--phase4i",type=Path,required=True);a.add_argument("--selection",type=Path);a.add_argument("--out",type=Path);a.add_argument("--offline-confirmed",action="store_true");x=a.parse_args()
    plan=q.plan(p.load(x.manifest),x.phase4i)
    if x.mode=="plan":r=trial_plan(plan)
    else:p.require(x.selection is not None and x.out is not None,"selection and output");r=run(plan,p.load(x.selection),x.out,x.offline_confirmed)
    print(json.dumps(r,ensure_ascii=True,indent=2))
if __name__=="__main__":main()
