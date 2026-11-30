"""Offline synthesis runner. No implicit model downloads or voice substitutions."""
import argparse, hashlib, json, os, wave, tempfile, time, sys
sys.path.insert(0,str(__import__("pathlib").Path(__file__).resolve().parent))
from audio_quality import POLICY, MAX_ATTEMPTS, inspect_wav, flags, prepare_float, write_pcm, delivery
from importlib.metadata import version
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
def load(p): return json.loads(p.read_text(encoding="utf-8"))
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def wav_info(p):
    with wave.open(str(p),"rb") as w:
        if w.getnframes()==0 or w.getsampwidth()!=2 or w.getnchannels()!=1 or w.getframerate()!=24000: raise ValueError("Expected nonempty mono PCM16 24kHz WAV")
        return {"seconds":w.getnframes()/w.getframerate(),"sample_rate":w.getframerate(),"channels":1}
def binding(config,voice):
    b=config["voices"][voice]
    if not b.get("preset") or b.get("approved") is not True or b.get("rights_confirmed") is not True or not 0.85<=b.get("speed",1.0)<=1.15: raise ValueError("Unapproved voice: "+voice)
    return b
def model_manifest(folder):
    folder=Path(folder).resolve()
    if not folder.is_dir(): raise ValueError("Model folder missing")
    files={p.relative_to(folder).as_posix():digest(p) for p in sorted(folder.rglob("*")) if p.is_file() and p.suffix.lower() in {".onnx",".bin",".safetensors",".json",".model",".txt",".data",".npz"}}
    if not any(k.endswith(".onnx") for k in files): raise ValueError("No ONNX model found")
    return files
def cache_valid(out,meta,key):
    try:
        m=load(meta)
        return m.get("key")==key and m.get("sha256")==digest(out) and wav_info(out)["seconds"]>0
    except (OSError,ValueError,EOFError,wave.Error): return False
def qualified_cache(out,meta,key):
    if not cache_valid(out,meta,key): return None
    try:
        quality=inspect_wav(out)
        return None if flags(quality) else quality
    except (OSError,ValueError,EOFError,wave.Error): return None

def synthesize_checked(tts,text,preset,speed,tmp,line_id):
    for attempt in range(1,MAX_ATTEMPTS+1):
        audio=tts.infer(text,voice=preset,speed=speed)
        a,adjustment=prepare_float(audio)
        write_pcm(tmp,a)
        quality=inspect_wav(tmp)
        issues=flags(quality)
        if not issues: return quality,adjustment,attempt
    raise ValueError(line_id+": AQ failed after "+str(MAX_ATTEMPTS)+" attempts: "+str(issues))

def run(args):
    config=load(args.config)
    profiles=load(ROOT/"production/Phase-3.F/voice-bible.json")["profiles"]
    if set(config["voices"])!={p["voice_id"] for p in profiles}: raise ValueError("Voice coverage")
    lines=[]
    for ep in range(1,12):
        if args.episode and args.episode!=f"EP{ep:02d}": continue
        lines.extend(load(ROOT/f"production/Phase-3.F/EP{ep:02d}/dialogue-registry.json")["lines"])
    if args.line: lines=[l for l in lines if l["line_id"]==args.line]
    if not lines: raise ValueError("No matching lines")
    if args.dry_run:
        print(json.dumps({"lines":len(lines),"voices":sorted({l["voice_id"] for l in lines}),"mode":"dry-run"},ensure_ascii=False));return
    approved=load(HERE/"voices.approved.json")
    for field in ("voices","engine_revision","model_repo","model_revision","model_manifest"):
        if config.get(field)!=approved[field]: raise ValueError("Voice Lock mismatch: "+field)
    for v in config["voices"]: binding(config,v)
    if not config.get("model_folder") or not config.get("model_manifest"): raise ValueError("Run lock-model.py first")
    if Path(config["model_folder"]).name!=config["model_revision"]: raise ValueError("Model snapshot revision mismatch")
    if model_manifest(config["model_folder"])!=config["model_manifest"]: raise ValueError("Model checksum mismatch")
    os.environ["HF_HUB_OFFLINE"]="1"
    os.environ["TRANSFORMERS_OFFLINE"]="1"
    if config["engine_revision"] != version("vieneu"): raise ValueError("Installed SDK differs from approved revision")
    if len({b["preset"] for b in config["voices"].values()}) != 8: raise ValueError("Eight distinct presets required")
    from vieneu import Vieneu
    # Verify the four ONNX sessions actually open the locked local files.
    import onnxruntime as ort
    from unittest.mock import patch
    opened=[]
    original=ort.InferenceSession.__init__
    def audited(session,path_or_bytes,*a,**kw):
        if not isinstance(path_or_bytes,(str,os.PathLike)): raise ValueError("Unverifiable ONNX input")
        p=Path(path_or_bytes).absolute()
        expected=Path(config["model_folder"])/p.name
        if p.resolve()!=expected.resolve() or p.name not in config["model_manifest"] or digest(p)!=config["model_manifest"][p.name]: raise ValueError("Unapproved ONNX session: "+str(p))
        original(session,path_or_bytes,*a,**kw)
        if "CPUExecutionProvider" not in session.get_providers(): raise ValueError("CPU provider missing")
        opened.append(p.name)
    with patch.object(ort.InferenceSession,"__init__",audited):
        tts=Vieneu(mode="v3nano")
    if set(opened)!={k for k in config["model_manifest"] if k.endswith(".onnx")}: raise ValueError("Model session audit incomplete: "+str(opened))
    print(json.dumps({"verified_onnx_sessions":sorted(set(opened))}))
    if args.verify_model: return
    generated=0;cached=0;report=[]
    for l in lines:
        b=binding(config,l["voice_id"])
        out=ROOT/l["audio_path"];out.parent.mkdir(parents=True,exist_ok=True)
        meta=out.with_suffix(".json")
        speed=delivery(b.get("speed",1.0),l["delivery_emotion"])
        key=hashlib.sha256(json.dumps([POLICY,l["line_id"],speed,l["text"],b,config["engine_revision"],config["model_manifest"],l["delivery_emotion"],l["slot_seconds"]],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        cached_quality=None if args.force else qualified_cache(out,meta,key)
        if cached_quality is not None:
            cached+=1;report.append({"line_id":l["line_id"],"status":"cached",**cached_quality});continue
        started=time.perf_counter()
        fd,tmp=tempfile.mkstemp(suffix=".wav",dir=out.parent);os.close(fd)
        try:
            quality,adjustment,attempt=synthesize_checked(tts,l["text"],b["preset"],speed,tmp,l["line_id"])
            info=wav_info(Path(tmp))
            os.replace(tmp,out)
            record={"key":key,"sha256":digest(out),"line_id":l["line_id"],"voice_id":l["voice_id"],"slot_seconds":l["slot_seconds"],"over_slot":info["seconds"]>l["slot_seconds"],"emotion_applied":False,"requested_emotion":l["delivery_emotion"],"speed":speed,"base_speed":b.get("speed",1.0),"emotion_method":"rate_proxy_only","quality_policy":POLICY,"quality":quality,"adjustment":adjustment,"attempts":attempt,"elapsed_seconds":time.perf_counter()-started,**info}
            generated+=1
            report.append({"line_id":l["line_id"],"status":"generated",**quality})
            tempmeta=meta.with_suffix(".tmp");tempmeta.write_text(json.dumps(record,indent=2),encoding="utf-8");os.replace(tempmeta,meta)
        finally:
            Path(tmp).unlink(missing_ok=True)
    summary={"generated":generated,"cached":cached,"total":len(lines),"quality_policy":POLICY,"lines":report}
    report_path=ROOT/"voices"/"quality-report.json"
    report_path.write_text(json.dumps(summary,indent=2),encoding="utf-8")
    print(json.dumps({"generated":generated,"cached":cached,"total":len(lines)}))
def main():
    p=argparse.ArgumentParser();p.add_argument("--config",type=Path,default=HERE/"voices.example.json");p.add_argument("--episode");p.add_argument("--line");p.add_argument("--dry-run",action="store_true");p.add_argument("--force",action="store_true");p.add_argument("--verify-model",action="store_true");run(p.parse_args())
if __name__=="__main__":main()
