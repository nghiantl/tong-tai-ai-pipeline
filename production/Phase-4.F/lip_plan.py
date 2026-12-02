"""Read-only lip-sync planner and fixed synthetic audio/visual fixtures."""
import argparse,hashlib,json,math,struct,wave,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
COUNTS={"motion_2_5d":295,"image_to_video":94,"lip_sync":70,"text_overlay":1}
RATE=24000
FPS=25
def check(ok,msg):
    if not ok:raise ValueError(msg)
def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding="utf-8"))
def plan(doc,registry,voices,root=ROOT,audio=None):
    root=Path(root).resolve();rows=doc["shots"];reg={r["id"]:r for r in registry}
    mode=doc["mode"];check(mode in ("synthetic_fixture","measured_local"),"mode")
    check((audio is None)==(mode=="synthetic_fixture"),"audio mode")
    check(len(registry)==len(reg)==204,"registry")
    check(len(rows)==len({r["shot_id"] for r in rows})==460,"shot coverage")
    check({k:sum(r["technique"]==k for r in rows) for k in COUNTS}==COUNTS,"technique counts")
    check(set(voices)=={f"VOICE-{i:02d}" for i in range(1,9)} and all(v["approved"] and v["rights_confirmed"] for v in voices.values()),"voice lock")
    seen=set();paths=set();refs=set();plans=[]
    for r in rows:
        check(r["mode"]==mode and r["status"]=="planned_blocked" and r["blockers"] and r["input_key"]==digest({k:v for k,v in r.items() if k!="input_key"}),"source lock")
        for a in r["audio"]:
            lid=a["line_id"];relative=f"voices/output/{r['episode']}/{lid}.wav"
            check(lid not in seen and a["path"]==relative and a["voice_id"] in voices,"audio identity")
            seen.add(lid);paths.add(relative)
            check(r["start"]<=a["start"]<a["end"]<=r["end"]+1e-8,"audio bounds")
            if audio is None:check(a["sha256"] is None,"synthetic hash must be null")
            else:
                file=(audio/relative).resolve()
                check(file.is_relative_to(audio) and sha(file)==a["sha256"],"WAV hash")
                with wave.open(str(file),"rb") as w:
                    check((w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getcomptype())==(1,2,RATE,"NONE"),"WAV format")
                    check(abs(w.getnframes()/RATE-(a["end"]-a["start"]))<1/RATE,"WAV duration")
        if r["technique"]!="lip_sync":
            check(all(a["lip_timing"] is None for a in r["audio"]),"unexpected lip timing")
            continue
        check(len(r["audio"])==1 and r["shot"]["lip_sync"],"single lip line")
        a=r["audio"][0];l=a["lip_timing"];p=r["prompt"]
        check(p["shot_id"]==r["shot_id"] and p["lip_sync"],"prompt identity")
        check(all(l[k]==v for k,v in {"line_id":a["line_id"],"shot_id":r["shot_id"],"voice_id":a["voice_id"],"audio_path":a["path"],"audio_sha256":a["sha256"],"audio_start":a["start"],"audio_end":a["end"]}.items()),"lip linkage")
        speaker="CHAR-"+a["voice_id"].split("-")[1]
        check(speaker in r["shot"]["visible_cast"] and speaker in [c["character"] for c in p["characters"]],"visible voice binding")
        check(l["alignment_method"]=="energy_10ms_estimate" and l["review_required"] is True,"activity method")
        s,e=l["activity_start_timeline"],l["activity_end_timeline"]
        check(a["start"]<=s<e<=a["end"]+1e-8,"activity bounds")
        beats=a["cinematic_beats"];check(bool(beats),"beats")
        check(all(b["start"]<b["end"] for b in beats) and all(abs(x["end"]-y["start"])<1e-8 for x,y in zip(beats,beats[1:])),"beat continuity")
        dialogue=[b for b in beats if b["kind"]=="dialogue"]
        check(len(dialogue)==1 and abs(dialogue[0]["start"]-a["start"])<1e-8 and abs(dialogue[0]["end"]-a["end"])<1e-8,"dialogue beat")
        check(r["start"]<=beats[0]["start"] and beats[-1]["end"]<=r["end"]+1e-8,"beat bounds")
        check(r["resolution"]==[1080,1920] and r["aspect_ratio"]=="9:16" and r["end"]-r["start"]==r["duration"],"format")
        n=round(r["duration"]*FPS);check(n>0 and abs(n-r["duration"]*FPS)<1e-8,"frame duration")
        check(bool(r["references"]),"reference coverage")
        for v in r["references"]:
            b=reg[v["id"]];check(all(b[k]==v[k] for k in ("id","path","owner","role","sha256")),"reference identity")
            if v["id"] not in refs:
                f=(root/v["path"]).resolve();check(f.is_relative_to(root) and sha(f)==v["sha256"],"reference bytes");refs.add(v["id"])
        plans.append({"shot_id":r["shot_id"],"input_key":r["input_key"],"line_id":a["line_id"],"voice_id":a["voice_id"],"speaker":speaker,"audio_sha256":a["sha256"],"frames":n,"audio_start_relative":a["start"]-r["start"],"audio_end_relative":a["end"]-r["start"],"activity_start_relative":s-r["start"],"activity_end_relative":e-r["start"],"pre_roll":a["start"]-beats[0]["start"],"post_roll":beats[-1]["end"]-a["end"],"alignment_method":l["alignment_method"],"prompt_sha256":digest(p),"reference_sha256":digest(r["references"]),"blockers":r["blockers"]+["real_lipsync_not_qualified","phoneme_and_identity_review_pending"],"state":"blocked"})
    check(len(seen)==len(paths)==169 and len(plans)==70,"coverage")
    return {"mode":mode,"manifest_sha256":digest(doc),"plans":plans,"audio_lines":169,"actual_wav_hashes_checked":169 if audio else 0,"references_checked":len(refs),"render_ready":0,"render_authorized":False}
def suite():
    return [{"id":name,"frames":n,"active":windows,"fps":FPS,"rate":RATE,"resolution":[1080,1920],"mode":"synthetic_lipsync_only"} for name,n,windows in [("short",25,[[5,20]]),("preroll",75,[[20,55]]),("postroll",100,[[5,35]]),("pause",100,[[10,30],[50,80]]),("edge",50,[[0,50]]),("silence",50,[])]]
def validate(c):check(c in suite(),"exact fixture required")
def active(c,i):return any(a<=i<b for a,b in c["active"])
def pcm(c):
    validate(c)
    # 400 Hz tone, integer cycles per 40ms frame, not speech.
    one=b"".join(struct.pack("<h",round(6000*math.sin(2*math.pi*400*i/RATE))) for i in range(RATE//FPS))
    return b"".join(one if active(c,i) else bytes(len(one)) for i in range(c["frames"]))
def write_wav(c,path):
    with Path(path).open("xb") as f:
        with wave.open(f,"wb") as w:w.setparams((1,2,RATE,0,"NONE","not compressed"));w.writeframes(pcm(c))
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--manifest",type=Path,required=True);a.add_argument("--final-audio",type=Path);x=a.parse_args()
    audio=x.final_audio.resolve() if x.final_audio else None
    if audio:
        check(audio.name=="final-audio","approved final audio required")
        subprocess.run([sys.executable,str(ROOT/"production/Phase-3.H/verify-final-audio.py"),"--out",str(audio.parent)],check=True)
    d=plan(load(x.manifest),load(ROOT/"production/Phase-3.A/asset-registry.json"),load(ROOT/"production/Phase-3.G/voices.approved.json")["voices"],audio=audio)
    print(json.dumps({k:len(v) if k=="plans" else v for k,v in d.items()}))
