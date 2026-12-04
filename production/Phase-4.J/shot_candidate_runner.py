"""Gated local shot candidate generation and explicit reference selection. No adapters."""
import argparse,json,os,platform,re
from pathlib import Path
import prepare as p
import qualification_plan as q
import qualification_evidence as ev
import runtime_acquisition as acq
import benchmark_runner as bench
import windows_resource_guard as guard

SHOTS_APPROVAL_SHA256=None
def gate(plan):
    p.require(SHOTS_APPROVAL_SHA256 is not None,"shot qualification approval not committed")
    f=p.HERE/"SHOTS-APPROVAL.json";p.require(f.is_file() and p.sha(f)==SHOTS_APPROVAL_SHA256,"shot approval binding")
    d=p.load(f)
    p.require(d["scope"]=="12_qualification_shots_only" and d["plan_sha256"]==q.digest(plan) and d["qualification_generation_authorized"] is True and d["production_render_authorized"] is False,"shot scope")
    bench.gate()
    bench.require_full_rights_for_film()
    for name,k in (("BENCHMARK-ACCEPTANCE.json","benchmark_acceptance_sha256"),("REFERENCE-ACCEPTANCE.json","reference_acceptance_sha256")):
        a=p.HERE/name;p.require(a.is_file() and p.sha(a)==d[k],"missing or changed acceptance "+name)
    return d
def reference_options(plan):
    return {"scope":"reference_selection_plan_only","jobs":[{"shot_id":j["shot_id"],"references":j["references"],"source_fingerprint":j["source_fingerprint"],"characters":j["prompt"]["characters"],"strategy":"single-init img2img only after explicit reference selection and qualification","limitation":"No identity guarantee; multiple-character shots require owner visual review; adapter and inpainting remain unqualified."} for j in plan["jobs"]],**q.DENIED}
def settings_for(job,settings):
    required={"strategy","seed","steps","width","height","threads","sampler","rng","cfg_scale","reference_ids","reference_hashes","strength"}
    p.require(set(settings)==required,"exact generation settings")
    refs={r["id"]:r for r in job["references"]}
    selected=settings["reference_ids"]
    p.require(type(selected) is list and len(set(selected))==len(selected) and all(x in refs for x in selected),"reference selection")
    p.require(settings["reference_hashes"]=={r:refs[r]["sha256"] for r in selected},"reference hashes")
    p.require(settings["strategy"] in ("cpu_sd15_txt2img","cpu_sd15_img2img") and type(settings["seed"]) is int and 0<=settings["seed"]<2**31 and type(settings["steps"]) is int and 1<=settings["steps"]<=25,"settings")
    p.require((settings["width"],settings["height"]) in ((432,768),(576,1024)) and type(settings["threads"]) is int and settings["threads"] in (4,8) and settings["sampler"]=="euler" and settings["rng"]=="cpu" and ev.number(settings["cfg_scale"],1,12),"resource/sampler settings")
    if settings["strategy"]=="cpu_sd15_img2img":
        p.require(len(selected)==1 and ev.number(settings["strength"],0.01,0.99),"single reference required")
    else:p.require(not selected and settings["strength"] is None,"txt2img settings")
    key=q.digest({"source_fingerprint":job["source_fingerprint"],"settings":settings,"cli_sha256":q.CLI,"model_sha256":q.MODEL,"runtime_archive_sha256":q.RUNTIME})
    return refs,key
def command(job,settings,output):
    refs,key=settings_for(job,settings)
    prompt=job["prompt"]
    p.require(isinstance(prompt["image_prompt"],str) and isinstance(prompt["negative_prompt"],str),"locked prompt text")
    argv=[str(acq.TARGET/"sd-cli.exe"),"--mode","img_gen","--model",str(bench.MODEL),"--prompt",prompt["image_prompt"],"--negative-prompt",prompt["negative_prompt"],"--width",str(settings["width"]),"--height",str(settings["height"]),"--steps",str(settings["steps"]),"--threads",str(settings["threads"]),"--seed",str(settings["seed"]),"--rng","cpu","--sampling-method","euler","--cfg-scale",str(settings["cfg_scale"]),"--output",str(output)]
    if settings["strategy"]=="cpu_sd15_img2img":
        ref=refs[settings["reference_ids"][0]];f=(p.ROOT/ref["path"]).resolve()
        p.require(f.is_relative_to(p.ROOT) and f.is_file() and p.sha(f)==ref["sha256"],"init image integrity")
        argv+=["--init-img",str(f),"--strength",str(settings["strength"])]
    return argv,key
def run(plan,selection,out,offline):
    gate(plan)
    p.require(platform.system()=="Windows" and offline is True,"Windows offline confirmation required")
    p.require(out.is_absolute() and out.drive.upper()=="D:" and out.parent==Path(r"D:\Phase4J-UAT") and out.parent.resolve()==out.parent and re.fullmatch(r"Shot-Qualification-[A-Za-z0-9-]+",out.name),"dedicated D workspace")
    p.require(p.preflight(Path(r"D:\AI-Models"))["preflight_pass"],"fresh preflight")
    p.verify_existing_model(bench.MODEL);q.existing_runtime(acq.ARCHIVE,acq.TARGET)
    jobs={j["shot_id"]:j for j in plan["jobs"]};job=jobs[selection["shot_id"]]
    p.require(selection["source_fingerprint"]==job["source_fingerprint"],"source fingerprint")
    cid=selection["id"];p.require(cid in ("C1","C2","C3"),"candidate identity")
    kind=selection["kind"];parent=selection["corrects"]
    p.require((cid in ("C1","C2") and kind=="initial" and parent is None) or (cid=="C3" and kind=="correction" and parent in ("C1","C2")),"candidate budget")
    out.mkdir(exist_ok=True);p.require(out.resolve()==out and not out.is_symlink(),"workspace path")
    shot=out/job["shot_id"];shot.mkdir(exist_ok=True);p.require(shot.resolve()==shot,"shot path")
    target=shot/cid;image=target/"candidate.png";log=target/"runtime.log"
    argv,key=command(job,selection["settings"],image)
    if parent:
        prev=shot/parent/"candidate.json"
        p.require(prev.is_file(),"correction parent missing")
        d=p.load(prev);p.require(d["id"]==parent and d["kind"]=="initial" and d["source_fingerprint"]==job["source_fingerprint"],"correction parent binding")
        ev.file_bound(out,d["image"])
    if target.exists():
        # Existing incomplete or changed candidates are never overwritten.
        f=target/"candidate.json";p.require(f.is_file(),"partial candidate; inspect before recovery")
        row=p.load(f)
        p.require(row["cache_key"]==key and row["source_fingerprint"]==job["source_fingerprint"] and row["id"]==cid and row["kind"]==kind and row["corrects"]==parent,"cache input mismatch")
        p.require(ev.file_bound(out,row["image"]).resolve()==image.resolve() and ev.file_bound(out,row["log"]).resolve()==log.resolve(),"cache path binding");q.png_dimensions(image,(selection["settings"]["width"],selection["settings"]["height"]))
        return {**row,"cache_hit":True}
    lock=out/".qualification.lock"
    handle=lock.open("x")
    try:
        target.mkdir();p.require(target.resolve()==target,"candidate path")
        env=dict(os.environ);env["PATH"]=str(acq.TARGET)+os.pathsep+str(Path(env["SystemRoot"])/"System32");env["HF_HUB_OFFLINE"]="1";env["TRANSFORMERS_OFFLINE"]="1";env["TEMP"]=env["TMP"]=r"D:\AI-Models\Temp"
        p.require(Path(env["TEMP"]).is_dir(),"existing D temp")
        for k in list(env):
            if k.lower().endswith("_proxy"):env.pop(k)
        b=q.benchmark_plan();stats=guard.guarded_run(argv,acq.TARGET,env,log,b["timeout_seconds"],b["ram_ceiling_bytes"],Path(env["SystemDrive"]+"/"),out,b["system_reserve_bytes"],b["output_reserve_bytes"])
        p.require(stats["exit_code"]==0 and not stats["timed_out"] and not stats["resource_guard_triggered"],"candidate execution failed")
        q.png_dimensions(image,(selection["settings"]["width"],selection["settings"]["height"]))
        row={"shot_id":job["shot_id"],"source_fingerprint":job["source_fingerprint"],"id":cid,"kind":kind,"corrects":parent,"settings":selection["settings"],"cache_key":key,"image":{"path":image.relative_to(out).as_posix(),"sha256":p.sha(image)},"log":{"path":log.relative_to(out).as_posix(),"sha256":p.sha(log)},"resource":stats,"owner_approved":False,"render_authorized":False,"cache_hit":False}
        bench.atomic_report(target/"candidate.json",row);return row
    finally:handle.close();lock.unlink()
def upscale(plan,selection,out,offline):
    approval=gate(plan)
    p.require(platform.system()=="Windows" and offline is True,"Windows offline confirmation required")
    p.require(out.is_absolute() and out.parent==Path(r"D:\Phase4J-UAT") and out.is_dir() and out.resolve()==out and re.fullmatch(r"Shot-Qualification-[A-Za-z0-9-]+",out.name),"dedicated workspace")
    p.require(p.preflight(Path(r"D:\AI-Models"))["preflight_pass"],"fresh preflight")
    job={x["shot_id"]:x for x in plan["jobs"]}[selection["shot_id"]]
    cid=selection["id"];p.require(cid in ("C1","C2","C3"),"candidate id")
    target=out/job["shot_id"]/cid
    p.require(target.is_dir() and target.resolve()==target,"candidate directory")
    row=p.load(target/"candidate.json")
    p.require(row["source_fingerprint"]==job["source_fingerprint"] and row["id"]==cid,"candidate source")
    _,key=settings_for(job,row["settings"]);p.require(row["cache_key"]==key,"candidate cache")
    image=ev.file_bound(out,row["image"]);p.require(image.resolve()==(target/"candidate.png").resolve(),"candidate path")
    q.png_dimensions(image,(row["settings"]["width"],row["settings"]["height"]))
    ffmpeg=Path(approval["ffmpeg_path"])
    p.require(ffmpeg.is_absolute() and ffmpeg.name.lower()=="ffmpeg.exe" and ffmpeg.is_file() and p.sha(ffmpeg)==approval["ffmpeg_sha256"],"approved FFmpeg fingerprint")
    final=target/"final.png";meta=target/"upscale.json";log=target/"upscale.log"
    p.require(not any(x.exists() for x in (final,meta,log)),"no upscale overwrite")
    lock=out/".qualification.lock";handle=lock.open("x")
    try:
        b=q.benchmark_plan();env=dict(os.environ);env["TEMP"]=env["TMP"]=r"D:\AI-Models\Temp"
        argv=[str(ffmpeg),"-hide_banner","-nostdin","-n","-i",str(image),"-vf","scale=1080:1920:flags=lanczos","-frames:v","1","-pix_fmt","rgb24",str(final)]
        stats=guard.guarded_run(argv,target,env,log,120,b["ram_ceiling_bytes"],Path(env["SystemDrive"]+"/"),out,b["system_reserve_bytes"],b["output_reserve_bytes"])
        p.require(stats["exit_code"]==0 and not stats["resource_guard_triggered"] and not stats["timed_out"],"upscale failed")
        q.png_dimensions(final)
        report={"shot_id":job["shot_id"],"id":cid,"source_fingerprint":job["source_fingerprint"],"upscale":"lanczos","upscale_source_sha256":row["image"]["sha256"],"ffmpeg_sha256":approval["ffmpeg_sha256"],"final_image":{"path":final.relative_to(out).as_posix(),"sha256":p.sha(final)},"owner_approved":False,"render_authorized":False}
        bench.atomic_report(meta,report);return report
    finally:handle.close();lock.unlink()
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["reference-plan","run","upscale"]);a.add_argument("--manifest",type=Path,required=True);a.add_argument("--phase4i",type=Path,required=True);a.add_argument("--selection",type=Path);a.add_argument("--out",type=Path);a.add_argument("--offline-confirmed",action="store_true");x=a.parse_args()
    plan=q.plan(p.load(x.manifest),x.phase4i)
    if x.mode=="reference-plan":r=reference_options(plan)
    else:p.require(x.selection is not None and x.out is not None,"selection and workspace required");r=(run if x.mode=="run" else upscale)(plan,p.load(x.selection),x.out,x.offline_confirmed)
    print(json.dumps(r,indent=2,ensure_ascii=True))
if __name__=="__main__":main()
