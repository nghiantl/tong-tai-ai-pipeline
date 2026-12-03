"""Fixed synthetic integration contract; production remains blocked."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
G=ROOT/"production/Phase-4.G"
sys.path.insert(0,str(G))
import engine_plan as p
COUNTS=p.COUNTS
FPS=25
RATE=24000
ROUTES=[
 ("motion","4.C","render_motion.py","verify_motion.py","motion-report.json","synthetic_pass_pending_visual_review"),
 ("text","4.D","render_text.py","verify_text.py","text-report.json","synthetic_pass_pending_visual_review"),
 ("i2v","4.E","render_mock.py","verify_mock.py","mock-report.json","mock_pass_pending_visual_review"),
 ("lip","4.F","render_lip.py","verify_lip.py","lip-report.json","lip_mock_pass_pending_visual_review")]
# Preserve exact existing fixtures; 10+6+9+5 seconds.
SHOTS=[("motion","hold",225),("motion","pan",25),("i2v","baseline",75),("i2v","reverse",75),("lip","preroll",75),("lip","postroll",100),("lip","edge",50),("text","static",125)]
WINDOWS={"preroll":[(20,55)],"postroll":[(5,35)],"edge":[(0,50)]}
def timeline():
    cursor=0;rows=[]
    for route,fixture,n in SHOTS:
        rows.append({"route":route,"fixture":fixture,"frames":n,"start_frame":cursor,"end_frame":cursor+n,"start_sample":cursor*960,"end_sample":(cursor+n)*960,"active_windows":[[cursor+a,cursor+b] for a,b in WINDOWS.get(fixture,[]) ] if route=="lip" else []})
        cursor+=n
    p.require(cursor==750,"timeline length")
    return rows
def scenes():
    rows=timeline();out=[]
    for name,start,end in (("SYN-SC01",0,2),("SYN-SC02",2,4),("SYN-SC03",4,7),("SYN-SC04",7,8)):
        shots=rows[start:end]
        out.append({"scene_id":name,"route":shots[0]["route"],"first_shot":start,"end_shot":end,"start_frame":shots[0]["start_frame"],"end_frame":shots[-1]["end_frame"],"frames":sum(x["frames"] for x in shots)})
    return out
def readiness(manifest,queue):
    d=p.inventory(p.load(manifest),p.load(queue),p.load(ROOT/"production/Phase-4.B/renderer-registry.json"))
    extra={"motion_2_5d":["approved_shot_image_missing","real_visual_qa_pending"],"text_overlay":["locked_heart_glyph_and_typography_pending"],"image_to_video":["real_i2v_not_qualified"],"lip_sync":["real_lipsync_not_qualified"]}
    for r in d["tasks"]:r["blockers"]+=extra[r["technique"]]
    d.update(synthetic_scenes=scenes(),qualification_scope="synthetic_only",production_eta_seconds=None,real_model_download_authorized=False,paid_services_authorized=False,synthetic_sequence_frames=750)
    return d
def fingerprint(ff,fp,font,license_file,source):
    files=[Path(__file__).with_name(n) for n in ("qualification.py","run_qualification.py","verify_final.py","media_assembly.py")]
    for phase in ("4.A","4.C","4.D","4.E","4.F","4.G"):
        files.extend(sorted((ROOT/("production/Phase-"+phase)).glob("*.py")))
    files.append(ROOT/"production/Phase-3.I/hardware-preflight.py")
    return p.digest([p.sha(ff),p.sha(fp),p.sha(font),p.sha(license_file),source,[(str(f.relative_to(ROOT)),p.sha(f)) for f in files]])
def route_args(route,root,font,license_file,source,cache=None):
    name,phase,runner,validator,report,status=route
    p.require(route in ROUTES,"unknown route")
    args=[sys.executable,str(ROOT/("production/Phase-"+phase)/runner),"--out",str(root),"--encoder","libx264"]
    if name=="text":args+=["--font",str(font),"--license",str(license_file),"--source",source]
    if cache:args+=["--cache-from",str(cache)]
    return args
if __name__=="__main__":
    import argparse
    a=argparse.ArgumentParser();a.add_argument("--manifest",type=Path,required=True);a.add_argument("--queue",type=Path,required=True);x=a.parse_args()
    d=readiness(x.manifest,x.queue);d.pop("tasks");print(json.dumps(d))
