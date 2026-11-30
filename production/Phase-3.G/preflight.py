import json,platform,sys,os
from importlib.metadata import version,PackageNotFoundError
def installed(name):
    try:return version(name)
    except PackageNotFoundError:return None
print(json.dumps({"python":sys.version,"os":platform.platform(),"machine":platform.machine(),"cpu":platform.processor(),"cores":os.cpu_count(),"vieneu":installed("vieneu"),"onnxruntime":installed("onnxruntime")},indent=2))
