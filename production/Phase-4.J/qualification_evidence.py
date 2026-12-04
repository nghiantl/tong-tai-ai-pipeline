"""Independent read-only validation of future owner evidence, never an approval."""
import argparse, json, math, re
from pathlib import Path
import prepare as p
import qualification_plan as q

def file_bound(root, record, max_bytes=32*1024**2):
    rel=record["path"]
    p.require(isinstance(rel,str) and re.fullmatch(r"[A-Za-z0-9_. /-]+",rel) and all(x not in ("",".","..") for x in rel.split("/")),"relative evidence path")
    path=root/rel
    p.require(path.resolve().is_relative_to(root.resolve()) and path.is_file() and not path.is_symlink(),"missing or unsafe evidence file")
    p.require(0<path.stat().st_size<=max_bytes and p.sha(path)==record["sha256"],"evidence byte mismatch")
    return path
def number(n,lo,hi):
    return type(n) in (int,float) and math.isfinite(n) and lo<=n<=hi
def bindings(report):
    p.require(report["mode"]=="measured_local" and report["runtime_archive_sha256"]==q.RUNTIME and report["cli_sha256"]==q.CLI and report["model_sha256"]==q.MODEL,"measured runtime/model binding")
    p.require(report["offline_owner_confirmed"] is True and report["backend"]=="CPU","offline CPU declaration")
    p.require(report["render_authorized"] is False and report["blocked"]==460,"production lock")
def benchmark_png(path,case):
    """Record known runtime rounding in measurements, never waive target dimensions."""
    expected=(case["width"],case["height"])
    try:
        actual=q.png_dimensions(path,expected)
    except ValueError:
        # The uploaded B04 evidence establishes only this particular mismatch.
        p.require(case["id"] in ("B04","B06") and expected==(432,768),"unexpected benchmark PNG mismatch")
        actual=q.png_dimensions(path,(448,768))
    return {"actual_dimensions":list(actual),"dimension_target_met":actual==expected}

def benchmark(report,root,partial=False):
    bindings(report)
    plan=q.benchmark_plan()
    p.require(report["plan_sha256"]==q.digest(plan),"benchmark plan binding")
    expected={(case["id"],i):case for case in plan["cases"] for i in range(1,case["repetitions"]+1)}
    seen=set();results=[];paths=set()
    for run in report["runs"]:
        key=(run["case"],run["repeat"])
        p.require(type(key[1]) is int and key in expected and key not in seen,"benchmark coverage")
        case=expected[key];seen.add(key)
        p.require(all(run[k]==case[k] for k in ("width","height","steps","threads")),"benchmark settings")
        p.require(run["seed"]==plan["seed"] and run["exit_code"]==0 and run["timed_out"] is False and run["resource_guard_triggered"] is False,"benchmark outcome")
        p.require(number(run["elapsed_seconds"],0.001,plan["timeout_seconds"]) and number(run["peak_job_memory_bytes"],1,plan["ram_ceiling_bytes"]),"benchmark resource bounds")
        p.require(number(run["min_system_free_bytes"],plan["system_reserve_bytes"],2**63) and number(run["min_output_free_bytes"],plan["output_reserve_bytes"],2**63),"disk reserve")
        for k in ("log","image"):
            f=file_bound(root,run[k]);p.require(f.resolve() not in paths,"reused benchmark artifact");paths.add(f.resolve())
            if k=="image":
                dimensions=benchmark_png(f,case)
                if "actual_dimensions" in run or "dimension_target_met" in run:
                    p.require(run.get("actual_dimensions")==dimensions["actual_dimensions"] and run.get("dimension_target_met") is dimensions["dimension_target_met"],"benchmark dimension evidence")
                else:
                    p.require(dimensions["dimension_target_met"],"missing explicit dimension deviation")
        target=case["target_seconds"]
        results.append({"case":key[0],"repeat":key[1],"elapsed_seconds":run["elapsed_seconds"],"peak_job_memory_bytes":run["peak_job_memory_bytes"],"target_met":target is None or run["elapsed_seconds"]<=target,**dimensions})
    if partial:
        p.require(list((r["case"],r["repeat"]) for r in report["runs"])==list(expected)[:4],"exact interrupted prefix required")
    else:p.require(seen==set(expected),"missing benchmark runs")
    complete=seen==set(expected)
    time_ok=all(x["target_met"] for x in results)
    dimensions_ok=all(x["dimension_target_met"] for x in results)
    return {"runs_verified":len(seen),"resource_bounds_met":True,"complete":complete,"time_targets_met":time_ok,"dimensions_met":dimensions_ok,"targets_met":complete and time_ok and dimensions_ok,"results":results,"measurement_source":"owner evidence; independent byte and schema checks, not independent instrumentation","owner_approved":False,**q.DENIED}
def shots(plan,report,root):
    bindings(report)
    p.require(plan["scope"]=="measured_plan_only" and report["plan_sha256"]==q.digest(plan),"measured shot plan binding")
    jobs={x["shot_id"]:x for x in plan["jobs"]};seen=set();paths=set();reviews=[]
    for item in report["shots"]:
        sid=item["shot_id"];p.require(sid in jobs and sid not in seen,"shot coverage");seen.add(sid);job=jobs[sid]
        p.require(item["source_fingerprint"]==job["source_fingerprint"],"shot source binding")
        refs={r["id"]:r["sha256"] for r in job["references"]}
        candidates=item["candidates"];p.require(1<=len(candidates)<=3,"candidate budget")
        ids={};correction=0
        for c in candidates:
            cid=c["id"];p.require(isinstance(cid,str) and re.fullmatch(r"C[1-3]",cid) and cid not in ids,"candidate identity")
            p.require(c["kind"] in ("initial","correction"),"candidate kind")
            if c["kind"]=="correction":
                correction+=1;p.require(c["corrects"] in ids,"correction parent")
            else:p.require(c["corrects"] is None,"initial parent")
            settings=c["settings"]
            p.require(settings["strategy"] in ("cpu_sd15_txt2img","cpu_sd15_img2img"),"unqualified strategy")
            p.require(type(settings["seed"]) is int and 0<=settings["seed"]<2**31 and type(settings["steps"]) is int and 1<=settings["steps"]<=25,"generation settings")
            p.require((settings["width"],settings["height"]) in ((432,768),(576,1024)) and settings["threads"] in (4,8),"qualification dimensions or threads")
            p.require(settings["sampler"]=="euler" and settings["rng"]=="cpu" and number(settings["cfg_scale"],1,12),"sampler settings")
            selected=settings["reference_ids"];p.require(type(selected) is list and len(set(selected))==len(selected) and all(x in refs for x in selected),"reference selection")
            p.require(settings["reference_hashes"]=={r:refs[r] for r in selected},"reference hash binding")
            if settings["strategy"]=="cpu_sd15_img2img":p.require(len(selected)==1 and number(settings["strength"],0.01,0.99),"img2img settings")
            else:p.require(not selected and settings["strength"] is None,"txt2img conditioning")
            expected_key=q.digest({"source_fingerprint":job["source_fingerprint"],"settings":settings,"cli_sha256":q.CLI,"model_sha256":q.MODEL,"runtime_archive_sha256":q.RUNTIME})
            p.require(c["cache_key"]==expected_key,"candidate cache binding")
            f=file_bound(root,c["image"]);p.require(f.resolve() not in paths,"reused image path");paths.add(f.resolve())
            q.png_dimensions(f,(settings["width"],settings["height"]))
            ids[cid]=c
        p.require(correction<=1 and len(candidates)-correction<=2,"variant/correction budget")
        selected=item["selected_candidate"];p.require(selected in ids,"selected candidate")
        final=file_bound(root,item["final_image"]);p.require(final.resolve() not in paths,"reused final image path");paths.add(final.resolve())
        q.png_dimensions(final)
        p.require(item["upscale"]=="lanczos" and item["upscale_source_sha256"]==ids[selected]["image"]["sha256"],"upscale source binding")
        score=q.review_score(item["qa"],item["critical_defects"])
        p.require(item["owner_review"]["approved_sha256"]==item["final_image"]["sha256"] and item["owner_review"]["approved"] is True,"owner review binding")
        reviews.append({"shot_id":sid,"sha256":item["final_image"]["sha256"],"score":score["score"],"identity":score["identity"],"visual_threshold_met":score["visual_threshold_met"]})
    p.require(seen==set(jobs) and len(seen)==12,"missing shots")
    return {"shots_verified":12,"reported_owner_reviews":12,"visual_thresholds_met":all(x["visual_threshold_met"] for x in reviews),"reviews":reviews,"limitations":"Owner-reported visual scores and approval; no automatic identity or consent verification. Actual reference conditioning and runtime qualification require separate evidence.","approved_production_images":0,**q.DENIED}
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["benchmark","shots"]);a.add_argument("--report",type=Path,required=True);a.add_argument("--root",type=Path,required=True);a.add_argument("--manifest",type=Path);a.add_argument("--phase4i",type=Path);x=a.parse_args()
    p.require(x.root.is_dir(),"evidence directory")
    if x.mode=="benchmark":r=benchmark(p.load(x.report),x.root)
    else:
        p.require(x.manifest is not None and x.phase4i is not None,"measured source paths required")
        r=shots(q.plan(p.load(x.manifest),x.phase4i),p.load(x.report),x.root)
    print(json.dumps(r,indent=2))
if __name__=="__main__":main()
