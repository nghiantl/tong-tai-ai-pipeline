import argparse,json
from pathlib import Path
from importlib.metadata import version
from tts import model_manifest,load
p=argparse.ArgumentParser()
p.add_argument("--model-folder",required=True)
p.add_argument("--config",type=Path,required=True)
a=p.parse_args()
c=load(a.config)
if c["engine_revision"]!=version("vieneu"): raise ValueError("SDK version mismatch")
if Path(a.model_folder).name!=c["model_revision"]: raise ValueError("Snapshot revision mismatch")
c["model_folder"]=str(Path(a.model_folder).resolve())
c["model_manifest"]=model_manifest(c["model_folder"])
a.config.write_text(json.dumps(c,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("Locked SDK",c["engine_revision"],"files",len(c["model_manifest"]))
