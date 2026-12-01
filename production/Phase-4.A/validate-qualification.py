"""Independent, read-only qualification report and actual MP4 verifier."""
import argparse, hashlib, json, math, subprocess
from pathlib import Path
EXPECTED=[(e,w,h) for e in ("libx264","h264_qsv","h264_amf") for w,h in ((720,1280),(1080,1920))]
GIB=1024**3
def check(ok,msg):
    if not ok:raise ValueError(msg)
def probe_ok(p,w,h):
    streams=p["streams"]
    check(len(streams)==2,"unexpected stream count")
    v=[s for s in streams if s["codec_type"]=="video"];a=[s for s in streams if s["codec_type"]=="audio"]
    check(len(v)==len(a)==1,"stream type")
    v,a=v[0],a[0]
    check((v["codec_name"],v["width"],v["height"],v["avg_frame_rate"],int(v["nb_read_frames"]))==("h264",w,h,"25/1",75),"video mismatch")
    check((a["codec_name"],int(a["sample_rate"]),a["channels"])==("aac",48000,2),"audio mismatch")
    check(abs(float(p["format"]["duration"])-3)<=.08,"duration mismatch")
def validate(report,folder,media=False,runner=subprocess.run):
    check(report["render_authorized"] is False,"render must remain blocked")
    check(report["mode"] in ("inventory_only","synthetic_runtime"),"mode")
    inv=report["inventory"]
    check(inv["disk_policy"]=={"system_min_gib":3,"production_min_gib":30,"system_recommended_gib":5},"disk policy")
    expected=[]
    for name,n in (("system",3),("production",30)):
        d=inv[name+"_disk"]
        if not d["available"] or d["free_bytes"] is None or d["free_bytes"]<n*GIB:expected.append(name+"_disk_low_or_unknown")
    if not inv["ffmpeg"]["available"] or not inv["ffprobe"]["available"]:expected.append("ffmpeg_or_ffprobe_unavailable")
    if "libx264" not in inv["ffmpeg"]["encoders"]:expected.append("cpu_h264_encoder_unconfirmed")
    check(sorted(expected)==sorted(x["code"] for x in inv["findings"]),"incorrect blockers")
    rows=report["results"]
    keys=[(r["encoder"],r["width"],r["height"]) for r in rows]
    check(keys==(EXPECTED if report["mode"]=="synthetic_runtime" and not expected else []),"result coverage/order")
    passed=0;cpu=0;disk_stopped=False
    for r in rows:
        status=r["status"]
        check(status in ("pass","not_advertised","encode_failed","validation_failed","timeout","disk_blocked"),"unknown result status")
        if disk_stopped:check(status=="disk_blocked","execution after disk stop")
        if status=="disk_blocked":disk_stopped=True
        if status=="not_advertised":check(r["encoder"] not in inv["ffmpeg"]["encoders"],"advertised encoder skipped")
        if status!="pass":continue
        check(r["encoder"] in inv["ffmpeg"]["encoders"] and r["returncode"]==0,"invalid successful encode")
        check(math.isfinite(r["elapsed_seconds"]) and r["elapsed_seconds"]>0,"invalid elapsed")
        check(abs(r["encoding_fps"]-75/max(r["elapsed_seconds"],.001))<.00001,"fps mismatch")
        name=f'{r["encoder"]}-{r["width"]}.mp4'
        check(r["filename"]==name,"invalid filename")
        p=(folder/name).resolve()
        check(p.parent==folder.resolve() and p.is_file(),"missing or escaped media")
        check(p.stat().st_size==r["bytes"]>0,"byte count")
        check(hashlib.sha256(p.read_bytes()).hexdigest()==r["sha256"],"media SHA256 mismatch")
        probe_ok(r["probe"],r["width"],r["height"])
        if media:
            result=runner([inv["ffprobe"]["path"],"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(p)],capture_output=True,text=True,timeout=180)
            check(result.returncode==0,"fresh ffprobe failed")
            probe_ok(json.loads(result.stdout),r["width"],r["height"])
            result=runner([inv["ffmpeg"]["path"],"-nostdin","-v","error","-xerror","-i",str(p),"-f","null","-"],capture_output=True,text=True,timeout=180)
            check(result.returncode==0,"fresh decode failed")
        passed+=1;cpu+=r["encoder"]=="libx264"
    final_low=any(not report["final_disks"][k]["available"] or report["final_disks"][k]["free_bytes"] is None or report["final_disks"][k]["free_bytes"]<n*GIB for k,n in (("system",3),("production",30)))
    check(not (disk_stopped or final_low) or report["disk_stop"],"disk stop missing")
    qualified=cpu==2 and not report["disk_stop"] and not expected
    expected_profile={"encoder":"libx264","fps":25,"audio":"aac","status":"pending_owner_approval"} if qualified else None
    check(report["recommended_profile"]==expected_profile,"incorrect profile")
    check(report["status"]==("qualified_pending_review" if qualified else "blocked_or_not_qualified"),"incorrect final status")
    return {"errors":0,"results":len(rows),"passed":passed,"cpu_passed":cpu,"fresh_media_probe":media,"qualified_pending_review":qualified,"render_authorized":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--report",required=True,type=Path);p.add_argument("--media",action="store_true");a=p.parse_args()
    print(json.dumps(validate(json.loads(a.report.read_text(encoding="utf-8")),a.report.resolve().parent,a.media)))
