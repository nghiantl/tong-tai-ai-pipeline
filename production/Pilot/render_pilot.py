"""Isolated, reference-only 40s pilot. No production queue or model calls."""
import argparse,array,hashlib,json,math,os,shutil,subprocess,sys,textwrap,wave
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
FPS=25
RATE=24000
def require(ok,msg):
    if not ok:raise ValueError(msg)
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def blob(path):
    b=path.read_bytes().replace(b"\r\n",b"\n")
    return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
def source_plan():
    d=load(HERE/"ep01-pilot-v1.json")
    require(d["scope"]=="owner_approved_EP01_pilot_v1_only" and d["pilot_render_authorized"] is True and d["duration"]==40 and d["resolution"]==[1080,1920] and d["fps"]==25 and d["source_interval"]==[50,90],"pilot scope")
    for k in ("production_render_authorized","new_image_generation_authorized","model_download_authorized","paid_services_authorized"):require(d[k] is False,"scope escalation")
    require(d["production_blocked"]==460,"production lock")
    source=ROOT/d["source"];reg=ROOT/"production/Phase-3.A/asset-registry.json"
    require(blob(source)==d["source_git_blob"] and blob(reg)==d["registry_git_blob"],"locked source changed")
    assets={r["id"]:r for r in load(reg)}
    require(len(assets)==204,"asset registry count")
    selected={}
    for a in d["assets"]:
        r=assets[a["id"]];require(all(r[k]==v for k,v in a.items()),"asset binding")
        path=ROOT/a["path"];require(path.resolve().is_relative_to(ROOT) and path.is_file() and sha(path)==a["sha256"],"reference checksum "+a["id"])
        selected[a["id"]]=path
    scenes=load(source)["scenes"][5:9]
    for i,(a,b) in enumerate(zip(d["scenes"],scenes)):
        require(a["id"]==b["id"] and a["start"]==b["start"]-50==10*i and a["end"]==b["end"]-50==10*(i+1) and a["location"]==b["location"] and a["cast"]==b["cast"],"scene binding")
        line=b["dialogue"][0];require(a["dialogue"]=={**line,"line_id":b["id"]+"-DL01","start":line["start"]-50,"end":line["end"]-50},"dialogue changed")
        require(len(a["images"])==2 and all(x in selected for x in a["images"]),"visual selection")
    require(len(d["scenes"])==4,"scene count")
    return d,selected
def read_voice(plan):
    # Reuse the existing locked AQ cache, never synthesize or download here.
    sys.path.insert(0,str(ROOT/"production/Phase-3.G"))
    import tts
    approved=load(ROOT/"production/Phase-3.G/voices.approved.json")
    registry=load(ROOT/"production/Phase-3.F/EP01/dialogue-registry.json")["lines"]
    by_id={x["line_id"]:x for x in registry}
    result=[]
    for scene in plan["scenes"]:
        d=scene["dialogue"];r=by_id[d["line_id"]]
        require(r["text"]==d["text"] and r["speaker"]==d["speaker"] and r["start"]==d["start"]+50 and r["end"]==d["end"]+50,"voice registry mismatch")
        binding=tts.binding(approved,r["voice_id"])
        speed=tts.delivery(binding.get("speed",1.0),r["delivery_emotion"])
        key=hashlib.sha256(json.dumps([tts.POLICY,r["line_id"],speed,r["text"],binding,approved["engine_revision"],approved["model_manifest"],r["delivery_emotion"],r["slot_seconds"]],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        path=ROOT/r["audio_path"];meta=path.with_suffix(".json")
        require(tts.qualified_cache(path,meta,key) is not None,"Missing or stale approved WAV: "+r["line_id"]+"; regenerate with Phase 3.G locked TTS")
        m=load(meta);require(m["line_id"]==r["line_id"] and m["voice_id"]==r["voice_id"],"voice identity")
        with wave.open(str(path),"rb") as w:
            require(w.getframerate()==RATE and w.getnchannels()==1 and w.getsampwidth()==2,"WAV format")
            samples=array.array("h",w.readframes(w.getnframes()))
        if sys.byteorder!="little":samples.byteswap()
        require(0<len(samples)<=(d["end"]-d["start"])*RATE,"voice exceeds screenplay slot: "+r["line_id"])
        result.append({"line_id":r["line_id"],"voice_id":r["voice_id"],"start":d["start"],"end":d["start"]+len(samples)/RATE,"sha256":sha(path),"samples":samples})
    return result
def mix(voices,path):
    # Original simple four-chord score; no sampled music or licensed track.
    total=40*RATE;v=array.array("h",[0])*total;active=bytearray(total)
    for line in voices:
        start=round(line["start"]*RATE)
        for j,x in enumerate(line["samples"]):
            v[start+j]=round(x*0.84);active[start+j]=1
    chords=[(146.83,174.61,220.0),(130.81,164.81,196.0),(116.54,146.83,174.61),(110.0,130.81,164.81)]
    out=array.array("h");duck=1.0
    for i,x in enumerate(v):
        t=i/RATE;k=min(3,int(t//10));u=t%10
        duck+=((0.25 if active[i] else 1.0)-duck)*0.002
        env=min(1,u/1.5,(10-u)/1.5)
        tone=sum(math.sin(2*math.pi*f*t)+0.16*math.sin(4*math.pi*f*t) for f in chords[k])/3
        bed=round(750*env*duck*tone)
        out.append(max(-32767,min(32767,x+bed)))
    peak=max(abs(x) for x in out)
    if sys.byteorder!="little":out.byteswap()
    with wave.open(str(path),"wb") as w:w.setparams((1,2,RATE,0,"NONE","not compressed"));w.writeframes(out.tobytes())
    return peak
def call(args,cwd,log):
    with log.open("ab") as f:
        subprocess.run(args,cwd=cwd,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=900)
def render(plan,assets,voices,out,font,license_file):
    sys.path.insert(0,str(ROOT/"production/Phase-4.D"))
    import font_gate
    font_report=font_gate.inspect(font,license_file,"https://github.com/notofonts/latin-greek-cyrillic/releases")
    chars={ord(c) for s in plan["scenes"] for c in s["dialogue"]["text"] if c!="\n"}
    title="CÔ VỢ HỢP ĐỒNG CỦA TỔNG TÀI"
    chars|={ord(c) for c in title+"EP01 • PILOT V1"}
    require(chars<=font_gate.cmap_glyphs(font,chars),"missing pilot subtitle glyph")
    ff=shutil.which("ffmpeg");probe=shutil.which("ffprobe")
    require(ff and probe,"existing FFmpeg and FFprobe required")
    require(not out.exists() and out.parent.is_dir(),"new pilot output folder required")
    require(shutil.disk_usage(out.parent).free>=2*1024**3,"2 GiB output free required")
    out.mkdir();work=out/"work";work.mkdir()
    shutil.copyfile(font,work/"font.ttf")
    (work/"title.txt").write_text(title,encoding="utf-8")
    (work/"label.txt").write_text("EP01 • PILOT V1",encoding="utf-8")
    audio=out/"pilot-mix.wav";peak=mix(voices,audio)
    clips=[]
    for n,scene in enumerate(plan["scenes"]):
        dialogue=scene["dialogue"];voice=voices[n]
        (work/f"sub{n}.txt").write_text("\n".join(textwrap.wrap(dialogue["text"],36)),encoding="utf-8")
        for j,asset in enumerate(scene["images"]):
            idx=2*n+j;start=scene["start"]+5*j;name=f"clip{idx:02}.mp4"
            z="1.025+0.065*on/124" if idx%2==0 else "1.09-0.065*on/124"
            filters=f"scale=1440:2560:force_original_aspect_ratio=increase,crop=1440:2560,zoompan=z='{z}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=125:s=1080x1920:fps=25,setsar=1"
            filters+=",drawtext=fontfile=font.ttf:textfile=label.txt:fontsize=30:fontcolor=white@0.9:x=48:y=70:box=1:boxcolor=black@0.5:boxborderw=10"
            if idx==0:filters+=",drawtext=fontfile=font.ttf:textfile=title.txt:fontsize=40:fontcolor=white:x=(w-tw)/2:y=160:box=1:boxcolor=black@0.55:boxborderw=15:enable='lt(t,3)'"
            lo=max(0,voice["start"]-start);hi=min(5,voice["end"]-start+0.3)
            if hi>lo:filters+=f",drawtext=fontfile=font.ttf:textfile=sub{n}.txt:fontsize=45:fontcolor=white:line_spacing=12:x=(w-tw)/2:y=1510:box=1:boxcolor=black@0.72:boxborderw=18:enable='between(t,{lo:.4f},{hi:.4f})'"
            print(f"Pilot clip {idx+1}/8",flush=True)
            call([ff,"-nostdin","-n","-v","error","-filter_threads","2","-i",str(assets[asset]),"-vf",filters,"-frames:v","125","-an","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-threads","4",name],work,out/"render.log")
            clips.append(name)
    (work/"concat.txt").write_text("".join("file '"+x+"'\n" for x in clips),encoding="ascii")
    final=out/"EP01-Pilot-V1.mp4"
    call([ff,"-nostdin","-n","-v","error","-f","concat","-safe","1","-i","concat.txt","-i",str(audio),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","128k","-ar","48000","-movflags","+faststart","-t","40",str(final)],work,out/"render.log")
    info=json.loads(subprocess.check_output([probe,"-v","error","-show_streams","-show_format","-of","json",str(final)],timeout=60))
    video,=[x for x in info["streams"] if x["codec_type"]=="video"];aud,=[x for x in info["streams"] if x["codec_type"]=="audio"]
    require((video["width"],video["height"],video["codec_name"],video["pix_fmt"],video["r_frame_rate"],int(video["nb_frames"]))==(1080,1920,"h264","yuv420p","25/1",1000),"final video format")
    require(aud["codec_name"]=="aac" and abs(float(info["format"]["duration"])-40)<=0.08,"final audio/duration")
    report={"scope":"pilot_only_pending_owner_visual_review","video":final.name,"sha256":sha(final),"duration":40,"frames":1000,"resolution":[1080,1920],"voice_lines":[{k:v for k,v in x.items() if k!="samples"} for x in voices],"assets":plan["assets"],"font":font_report,"mix_peak_pcm":peak,"visual_method":plan["visual_method"],"music":plan["music"],"production_blocked":460,"production_render_authorized":False,"new_image_generation_authorized":False,"owner_approved":False}
    (out/"pilot-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (work/"font.ttf").unlink()
    print(str(final),flush=True)
def main():
    a=argparse.ArgumentParser();a.add_argument("--out",type=Path,required=True);a.add_argument("--font",type=Path,required=True);a.add_argument("--license",type=Path,required=True);x=a.parse_args()
    plan,assets=source_plan();voices=read_voice(plan);render(plan,assets,voices,x.out.resolve(),x.font.resolve(),x.license.resolve())
if __name__=="__main__":main()
