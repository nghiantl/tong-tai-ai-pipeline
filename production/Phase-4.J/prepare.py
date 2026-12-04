"""Stage A read-only preparation. No network, extraction, runtime launch or inference."""
import argparse,ctypes,hashlib,json,os,platform,re,shutil,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
GIB=1024**3
POLICY={"download_authorized":False,"inference_authorized":False,"render_authorized":False,"paid_services_authorized":False,"backend":"CPU","blocked":460}
MODEL_SHA="6ce0161689b3853acaa03779ec93eafe75a02f4ced659bee03f50797806fa2fa"
def require(ok,message):
    if not ok:raise ValueError(message)
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def validate_registry(d):
    require(d["scope"]=="phase4j_stage_a_preparation" and d["policy"]==POLICY and d["approval"] is None,"stage authorization")
    require(d["baseline"]=="52cff7db77d80f56e6a0a0b10dcec631224603bd","baseline")
    m=d["model"];r=d["runtime"]
    require(m["repository"]=="stable-diffusion-v1-5/stable-diffusion-v1-5" and m["revision"]=="f03de327dd89b501a01da37fc5240cf4fdba85a1" and m["filename"]=="v1-5-pruned-emaonly.safetensors" and m["sha256"]==MODEL_SHA,"model identity")
    require(m["size_bytes"]==4265146304,"model size")
    require(m["candidate_url"]=="https://huggingface.co/"+m["repository"]+"/resolve/"+m["revision"]+"/"+m["filename"],"pinned URL")
    require(m["license"]=="CreativeML OpenRAIL-M" and m["rights_confirmed"] is False and m["license_sha256"]=="be351ebe7ac01bcdbb018639aadcfd38f136b7dc3f2a3d4d3a24db51d1b210ef","model rights unresolved")
    require(r["repository"]=="leejet/stable-diffusion.cpp" and r["backend"]=="CPU" and r["required_cpu"]=="AVX2" and r["license"]=="MIT" and r["rights_confirmed"] is False,"runtime gate")
    require((r["commit"],r["asset_name"],r["archive_sha256"],r["archive_bytes"])==("95bb623c301d6d7ececcc70c474bec8958afe36f","sd-master-95bb623-bin-win-cpu-x64.zip","e0cabf6defd59998c0a630158b194e84baf2609eb87e087e54e1f3bebc5a0ba5",19133970),"runtime metadata mismatch")
    require(r["license_sha256"]=="b53fa08f515cb5a6fff7b9fd8fcd0961a4b80df29d74372d25e1f9171aa042ee" and r["dependency_manifest"] is None,"runtime license evidence and unresolved dependencies")
    require(d["resource"]=={"system_min_gib":3,"output_min_gib":30,"ram_ceiling_gib":24,"download_reserve_gib":10,"parallel":1},"resource policy")
    return {"errors":0,"stage":"A_preparation","download_authorized":False,"inference_authorized":False,"render_authorized":False,"blocked":460,"runtime_lock_complete":False}
def avx2():
    if platform.system()=="Windows":
        # PF_AVX2_INSTRUCTIONS_AVAILABLE = 40; unknown is not a pass.
        return bool(ctypes.windll.kernel32.IsProcessorFeaturePresent(40))
    try:return "avx2" in Path("/proc/cpuinfo").read_text().lower().split()
    except OSError:return None
def ram():
    if platform.system()=="Windows":
        class Memory(ctypes.Structure):
            _fields_=[("length",ctypes.c_ulong),("load",ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in ("total","available","page_total","page_available","virtual_total","virtual_available","extended")]
        m=Memory();m.length=ctypes.sizeof(m)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):return m.total,m.available
    else:
        try:
            d={x.split(":")[0]:int(x.split()[1])*1024 for x in Path("/proc/meminfo").read_text().splitlines() if ":" in x}
            return d["MemTotal"],d["MemAvailable"]
        except (OSError,ValueError,KeyError,IndexError):pass
    return None,None
def findings(system_free,output_free,total,available,cpu_avx2):
    errors=[]
    for name,value,min_gib in (("system_disk",system_free,3),("output_disk_with_download_reserve",output_free,40),("total_ram",total,28),("available_ram",available,8)):
        if value is None or value<min_gib*GIB:errors.append(name+"_low_or_unknown")
    if cpu_avx2 is not True:errors.append("avx2_unconfirmed")
    return errors
def preflight(output):
    require(platform.system()=="Windows","owner Windows preflight only")
    require(output.is_absolute() and output.drive.upper()=="D:" and output.exists() and output.is_dir(),"existing absolute D drive directory required")
    require(output.resolve().drive.upper()=="D:","resolved D drive required")
    system=Path(os.environ.get("SystemDrive","C:")+"/")
    s=shutil.disk_usage(system).free;d=shutil.disk_usage(output).free;t,a=ram();v=avx2()
    issues=findings(s,d,t,a,v)
    return {"mode":"read_only_preflight","os":platform.platform(),"cpu":platform.processor(),"logical_threads":os.cpu_count(),"avx2":v,"total_ram_bytes":t,"available_ram_bytes":a,"system_free_bytes":s,"output_free_bytes":d,"output":str(output.resolve()),"findings":issues,"preflight_pass":not issues,"download_authorized":False,"inference_authorized":False,"render_authorized":False}
def inspect_safetensors(path):
    size=path.stat().st_size
    with path.open("rb") as f:
        prefix=f.read(8);require(len(prefix)==8,"short safetensors header")
        n=struct.unpack("<Q",prefix)[0];require(2<=n<=100_000_000 and n<=size-8,"invalid header length")
        header=json.loads(f.read(n).decode("utf-8"))
    require(isinstance(header,dict),"invalid tensor header")
    spans=[];types={"F64":8,"F32":4,"F16":2,"BF16":2,"I64":8,"I32":4,"I16":2,"I8":1,"U8":1,"BOOL":1,"U16":2,"U32":4,"U64":8}
    for name,t in header.items():
        if name=="__metadata__":
            require(isinstance(t,dict) and all(isinstance(k,str) and isinstance(v,str) for k,v in t.items()),"invalid metadata");continue
        require(isinstance(t,dict) and t["dtype"] in types,"tensor dtype")
        shape=t["shape"];off=t["data_offsets"]
        require(isinstance(shape,list) and all(type(x) is int and x>=0 for x in shape),"tensor shape")
        require(isinstance(off,list) and len(off)==2 and all(type(x) is int for x in off),"tensor offsets")
        start,end=off;count=types[t["dtype"]]
        for x in shape:count*=x
        require(0<=start<=end<=size-8-n and end-start==count,"tensor data span")
        spans.append((start,end))
    require(bool(spans),"no tensors")
    cursor=0
    for start,end in sorted(spans):require(start==cursor,"tensor gap or overlap");cursor=end
    require(cursor==size-8-n,"unindexed data")
    return len(spans)
def verify_existing_model(path):
    # Only verifies an already present file. Never acquires or launches it.
    require(path.name=="v1-5-pruned-emaonly.safetensors" and path.is_file() and not path.is_symlink(),"model filename or path")
    require(path.stat().st_size==4265146304,"published model size mismatch")
    digest=sha(path);require(digest==MODEL_SHA,"published model SHA256 mismatch")
    tensors=inspect_safetensors(path)
    return {"filename":path.name,"bytes":path.stat().st_size,"sha256":digest,"tensor_count":tensors,"integrity_verified":True,"rights_confirmed":False,"download_authorized":False,"inference_authorized":False,"render_authorized":False}
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["validate","preflight","verify-existing-model"]);a.add_argument("--path",type=Path);x=a.parse_args()
    validate_registry(load(HERE/"model-registry.json"))
    if x.mode=="validate":r=validate_registry(load(HERE/"model-registry.json"))
    else:
        require(x.path is not None,"--path required")
        r=preflight(x.path) if x.mode=="preflight" else verify_existing_model(x.path)
    print(json.dumps(r,ensure_ascii=True))
    if r.get("preflight_pass") is False:sys.exit(1)
if __name__=="__main__":main()
