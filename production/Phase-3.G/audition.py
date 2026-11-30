import argparse, json, os, time
from pathlib import Path
from importlib.metadata import version
from tts import ROOT, HERE, load, wav_info
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--prepare-online",action="store_true",help="Explicitly allow initial model download")
    p.add_argument("--preset",action="append",default=[])
    p.add_argument("--character")
    a=p.parse_args()
    if not a.prepare_online:
        os.environ["HF_HUB_OFFLINE"]="1"
        os.environ["TRANSFORMERS_OFFLINE"]="1"
    from vieneu import Vieneu
    t=Vieneu(mode="v3nano")
    print("SDK:",version("vieneu"),"Presets:",t.list_preset_voices())
    profiles=load(ROOT/"production/Phase-3.F/voice-bible.json")["profiles"]
    for profile in profiles:
        if profile["character_id"]!=a.character:continue
        for i,preset in enumerate(a.preset):
            for j,line in enumerate(profile["audition_lines"]):
                out=ROOT/"voices/auditions"/profile["voice_id"]/f"candidate-{i+1}-{j+1}.wav"
                out.parent.mkdir(parents=True,exist_ok=True)
                start=time.perf_counter()
                t.save(t.infer(line,voice=preset),str(out))
                info=wav_info(out)
                out.with_suffix(".json").write_text(json.dumps({"preset":preset,"sdk":version("vieneu"),"text":line,"elapsed":time.perf_counter()-start,**info},ensure_ascii=False),encoding="utf-8")
if __name__=="__main__":main()
