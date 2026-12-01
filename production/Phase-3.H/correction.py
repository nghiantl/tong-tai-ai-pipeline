"""Staged correction only; original production WAVs remain immutable."""
import argparse, hashlib, importlib.util, json, os, shutil, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
FAIL_IDS={"EP01-SC10-DL01","EP02-SC02-DL01","EP07-SC17-DL01","EP08-SC05-DL01","EP10-SC03-DL01","EP11-SC11-DL01"}
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def save(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(".tmp");tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8");os.replace(tmp,p)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def speeds(base):return [round(max(.85,base*f),3) for f in (1,.97,.94)]
def baseline(out):
    rows=[r for i in range(1,12) for r in load(out/f"EP{i:02d}"/"dialogue-timing.json")["records"]]
    state=load(out/"review-progress.json")
    require(len(rows)==len({r["line_id"] for r in rows})==169,"coverage")
    result={}
    for r in rows:
        lid=r["line_id"];p=ROOT/r["audio_path"]
        require(p.resolve()==(ROOT/"voices/output"/r["episode"]/(lid+".wav")).resolve() and p.resolve().is_relative_to(ROOT/"voices/output"),"source path")
        require(sha(p)==r["audio_sha256"]==load(p.with_suffix(".json"))["sha256"],lid+": source hash")
        review=state[lid+":"+r["audio_sha256"]]
        require(review["decision"]==("regenerate_review" if lid in FAIL_IDS else "pass"),lid+": review decision")
        require(review["pronunciation"]==("fail" if lid in FAIL_IDS else "pass") and all(review[k]=="pass" for k in ("acting","emotion","continuity")),lid+": ratings")
        result[lid]={"sha256":r["audio_sha256"],"metadata_sha256":sha(p.with_suffix(".json")),"row":r,"review":review}
    require(set(result)>=FAIL_IDS,"six failed IDs")
    return result
def open_engine(config):
    # Reuse exact locked Phase 3.G audit via its existing runner; intercept only the constructor return.
    t=module("locked_tts",ROOT/"production/Phase-3.G/tts.py")
    from unittest.mock import patch
    os.environ["HF_HUB_OFFLINE"]="1";os.environ["TRANSFORMERS_OFFLINE"]="1"
    import vieneu
    original=vieneu.Vieneu;engines=[]
    def capture(*a,**kw):
        e=original(*a,**kw);engines.append(e);return e
    with patch.object(vieneu,"Vieneu",capture):
        t.run(argparse.Namespace(config=config,episode="EP01",line=None,dry_run=False,verify_model=True,force=False))
    require(len(engines)==1,"audited engine missing")
    return t,engines[0]
def generate(out,config):
    b=baseline(out);work=out/"correction"
    lock=work/"baseline.json"
    if lock.exists():require(load(lock)==b,"baseline changed")
    else:save(lock,b)
    t,engine=open_engine(config);cfg=load(config)
    manifest=[]
    for lid in sorted(FAIL_IDS):
        r=b[lid]["row"];p=ROOT/r["audio_path"]
        folder=work/lid;folder.mkdir(parents=True,exist_ok=True)
        for source,name in [(p,"original.wav"),(p.with_suffix(".json"),"original.json")]:
            dest=folder/name
            if dest.exists():require(sha(dest)==sha(source),"backup changed")
            else:shutil.copy2(source,dest)
        v=cfg["voices"][r["voice_id"]];base=t.delivery(v["speed"],r["delivery_emotion"])
        for label,speed in zip("ABC",speeds(base)):
            dest=folder/(label+".wav");meta=dest.with_suffix(".json")
            if dest.exists() or meta.exists():
                require(dest.exists() and meta.exists(),"partial candidate; inspect manually")
                m=load(meta);require(m["sha256"]==sha(dest) and m["speed"]==speed and m["original_sha256"]==b[lid]["sha256"],"candidate changed")
            else:
                tmp=folder/(label+".pending.wav")
                try:
                    quality,adjustment,attempt=t.synthesize_checked(engine,r["text"],v["preset"],speed,tmp,lid)
                    info=t.wav_info(tmp);require(info["seconds"]<=r["slot_seconds"],"candidate exceeds slot")
                    m={"line_id":lid,"candidate":label,"sha256":sha(tmp),"original_sha256":b[lid]["sha256"],"voice_id":r["voice_id"],"preset":v["preset"],"text":r["text"],"speed":speed,"quality":quality,"adjustment":adjustment,"attempts":attempt,"quality_policy":"aq-v1",**info}
                    os.replace(tmp,dest);save(meta,m)
                finally:tmp.unlink(missing_ok=True)
            require(not t.flags(t.inspect_wav(dest)) and t.wav_info(dest)["seconds"]<=r["slot_seconds"],"candidate AQ")
            manifest.append(m)
    require(baseline(out)==b,"original inputs changed")
    save(work/"candidates.json",manifest)
    print(json.dumps({"preserved":169,"passed_locked":163,"candidates":len(manifest)}))
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--config",type=Path,default=ROOT/"voices.local.json");p.add_argument("--generate",action="store_true");a=p.parse_args()
    out=a.out.resolve()
    require(out!=ROOT and not any(out.is_relative_to(ROOT/d) for d in ("voices","production","episodes","characters","locations","story","bible",".git")),"separate output required")
    if a.generate:generate(out,a.config)
    else:
        b=baseline(out);print(json.dumps({"verified":len(b),"pass":163,"fail":6}))
if __name__=="__main__":main()
