"""Read-only production inventory and isolated synthetic task definitions."""
import hashlib,json,re
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]
COUNTS={"motion_2_5d":295,"image_to_video":94,"lip_sync":70,"text_overlay":1}
DEPS=["approved_inputs","qualified_renderer","shot_visual_qa"]
def require(ok,msg):
    if not ok:raise ValueError(msg)
def load(path):return json.loads(Path(path).read_text(encoding="utf-8"))
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def inventory(manifest,queue,registry):
    mode=manifest["mode"];require(mode in ("synthetic_fixture","measured_local") and queue["mode"]==mode,"mode")
    rows=manifest["shots"];tasks=queue["tasks"]
    require(len(rows)==len(tasks)==460 and len({r["shot_id"] for r in rows})==460,"coverage")
    require(Counter(r["technique"] for r in rows)==COUNTS,"technique lock")
    require(registry["policy"]["render_authorized"] is False and registry["render_ready"]==0 and registry["blocked"]==460,"registry authorization")
    require(all(c["render_authorized"] is False and c["runtime_qualified"] is False for c in registry["candidates"]),"candidate authorization")
    routes={r["technique"]:r for r in registry["routes"]}
    require(len(routes)==len(registry["routes"])==4 and {k:v["shots"] for k,v in routes.items()}==COUNTS,"route coverage")
    require(all(routes[k]["primary"] is None for k in ("image_to_video","lip_sync")),"real AI route blocked")
    eps={f"EP{i:02d}":0 for i in range(1,12)};seen_lines=set();scenes=set();out=[];previous=None
    for r,t in zip(rows,tasks):
        sid=r["shot_id"];ep=r["episode"];scene=r["scene_id"]
        require(re.fullmatch(r"EP\d{2}-SC\d{2}-SH\d{2}",sid) and sid.startswith(scene+"-") and scene.startswith(ep+"-"),"shot identity")
        require(r["mode"]==mode and r["status"]=="planned_blocked" and r["blockers"],"source block")
        require(r["input_key"]==digest({k:v for k,v in r.items() if k!="input_key"}),"input integrity")
        require(r["previous_shot"]==previous,"continuity")
        require(ep in eps and eps[ep]==r["start"] and r["end"]>r["start"] and r["duration"]==r["end"]-r["start"],"timeline")
        eps[ep]=r["end"];scenes.add(scene);previous=sid
        require(r["resolution"]==[1080,1920] and r["aspect_ratio"]=="9:16","format")
        require(r["output"]==f"renders/{ep}/{sid}.mp4","output identity")
        require(t=={"task_id":sid,"shot_id":sid,"episode":ep,"technique":r["technique"],"input_key":r["input_key"],"output":r["output"],"state":"blocked","blockers":r["blockers"],"dependencies":DEPS,"attempts":0,"max_attempts":3},"queue lock")
        for a in r["audio"]:
            require(a["line_id"] not in seen_lines,"duplicate audio");seen_lines.add(a["line_id"])
        route=routes[r["technique"]]
        out.append({"task_id":sid,"episode":ep,"scene_id":scene,"technique":r["technique"],"duration":r["duration"],"input_key":r["input_key"],"planned_renderer":route["primary"],"route_state":route["state"],"state":"blocked","dependencies":list(DEPS),"blockers":list(r["blockers"])+["phase4g_production_execution_forbidden"],"attempts":0,"render_authorized":False})
    require(len(seen_lines)==169 and len(scenes)==198 and all(v==180 for v in eps.values()),"series totals")
    return {"mode":"production_planning_only","source_mode":mode,"manifest_sha256":digest(manifest),"queue_sha256":digest(queue),"registry_sha256":digest(registry),"tasks":out,"episodes":11,"scenes":198,"audio_lines":169,"duration":1980,"blocked":460,"render_ready":0,"render_authorized":False}
def select(tasks,episode=None,scene=None,shot=None,technique=None):
    require(episode is None or re.fullmatch(r"EP(?:0[1-9]|1[01])",episode),"episode filter")
    require(scene is None or re.fullmatch(r"EP\d{2}-SC\d{2}",scene),"scene filter")
    require(shot is None or re.fullmatch(r"EP\d{2}-SC\d{2}-SH\d{2}",shot),"shot filter")
    require(technique is None or technique in COUNTS,"technique filter")
    return [t for t in tasks if all(v is None or t[k]==v for k,v in (("episode",episode),("scene_id",scene),("task_id",shot),("technique",technique)))]
def fixtures():
    # Independent tiny fixed media fixtures, not actual renderer qualification.
    rows=[("SYN-MOTION","motion_2_5d",25,[],None),("SYN-I2V","image_to_video",50,["SYN-MOTION"],None),("SYN-LIP","lip_sync",50,["SYN-I2V"],None),("SYN-TEXT","text_overlay",25,["SYN-MOTION"],None),("SYN-RETRY","motion_2_5d",25,[],"fail_once"),("SYN-FAIL","image_to_video",25,[],"always_fail"),("SYN-DEPENDENT","lip_sync",25,["SYN-FAIL"],None),("SYN-TAIL","text_overlay",25,["SYN-TEXT"],None)]
    return [{"task_id":i,"technique":t,"frames":n,"dependencies":d,"fault":f,"mode":"synthetic_only","max_attempts":3} for i,t,n,d,f in rows]
def authorize(task):
    require(task in fixtures(),"only exact synthetic fixtures authorized")
    return "mock-"+task["technique"]
def fingerprint(ff,fp):
    return digest([sha(ff),sha(fp),*[sha(Path(__file__).with_name(n)) for n in ("engine_plan.py","engine.py","verify_engine.py","mock_routes.py")],sha(ROOT/"production/Phase-4.A/qualify.py"),sha(ROOT/"production/Phase-3.I/hardware-preflight.py")])
