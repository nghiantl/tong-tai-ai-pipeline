"""Scope-only CPU CLI policy. No extraction, launch, download, or legal clearance."""
import argparse,json,re,hashlib
from pathlib import Path
import prepare as p
import archive_audit as archive
import runtime_dependency_audit as deps

RUNTIME="e0cabf6defd59998c0a630158b194e84baf2609eb87e087e54e1f3bebc5a0ba5"
CLI="bf0985f19043c4d21c082c27e5ed55ed6e7a31e315832236204ae467b77a1dff"
NOTICES={"ggml.txt","stable-diffusion.cpp.txt","libwebm.txt","libwebp.txt"}
EXCLUDED={"sd-server.exe","start-server.bat","start-server.sh"}
EXPECTED={"scope":"internal_cpu_cli_only","approval_date":"2026-12-04","runtime_archive_sha256":RUNTIME,"cli_sha256":CLI,"internal_film_workflow_only":True,"server_execution_authorized":False,"redistribution_authorized":False,"extraction_authorized":False,"installation_authorized":False,"executable_launch_authorized":False,"model_download_authorized":False,"reference_rights_confirmed":False,"model_use_accepted":False,"inference_authorized":False,"render_authorized":False,"commercial_clearance":False,"blocked":460}

def approval():
    d=p.load(p.HERE/"CLI-SCOPE-APPROVAL.json")
    p.require(d==EXPECTED and all(type(d[k]) is type(v) for k,v in EXPECTED.items()),"CLI-only approval scope changed")
    return d

def select(rows):
    """Only CLI, reviewed DLLs (including dynamic CPU variants), and four notices."""
    approval()
    names={r["path"] for r in rows}
    p.require(len(names)==len(rows)==25,"full pinned archive inventory required")
    p.require(EXCLUDED<=names and NOTICES<=names and "sd-cli.exe" in names,"expected runtime members")
    keep=[];excluded=[]
    for r in rows:
        n=r["path"]
        p.require(re.fullmatch(r"[A-Za-z0-9_.-]+",n) is not None and n not in (".",".."),"flat runtime inventory")
        p.require(type(r["bytes"]) is int and r["bytes"]>0 and re.fullmatch(r"[0-9a-f]{64}",r["sha256"]) is not None,"member evidence")
        if n in EXCLUDED:excluded.append(r)
        elif n=="sd-cli.exe" or n in NOTICES or (n.lower().endswith(".dll") and not re.search(r"cuda|cublas|cudnn|nvrtc|hip|rocm|vulkan|opencl|server",n,re.I)):keep.append(r)
        else:raise ValueError("unreviewed CLI member: "+n)
    p.require(len(keep)==22 and len(excluded)==3 and sum(r["path"].lower().endswith(".dll") for r in keep)==17,"CLI subset counts")
    p.require(next(r["sha256"] for r in keep if r["path"]=="sd-cli.exe")==CLI,"CLI fingerprint")
    return keep,excluded

def verify_accepted_inventory(rows):
    d=p.load(p.HERE/"CLI-SUBSET-ACCEPTANCE.json")
    accepted=d["planned_files"]+d["excluded_files"]
    canonical=lambda values:json.dumps(sorted(values,key=lambda r:r["path"]),sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
    p.require(hashlib.sha256(canonical(accepted)).hexdigest()=="fb47d673e55843631cdd1220f297abda9f7a8aaaacb4732b5d646dc8bd429951","accepted CLI inventory digest")
    p.require(canonical(rows)==canonical(accepted),"archive differs from accepted CLI inventory")
    p.require(d["scope"]=="owner_cli_subset_read_only_accepted" and d["runtime_archive_sha256"]==RUNTIME and d["planned_bytes"]==49538673 and d["archive_uncompressed_bytes"]==51460669 and d["blocked"]==460,"acceptance binding")
    for k in ("server_execution_authorized","redistribution_authorized","installation_authorized","model_download_authorized","inference_authorized","render_authorized","commercial_clearance"):
        p.require(d[k] is False,"acceptance scope escalation")
    return d

def plan(path):
    a=archive.verify_pinned_runtime(path)
    verify_accepted_inventory(a["files"])
    keep,excluded=select(a["files"])
    d=deps.audit(path)
    included={r["path"].lower() for r in keep}
    p.require(not d["gpu_imports"] and not d["unresolved_imports"],"unresolved runtime import")
    p.require(set(d["cli_closure"]["bundled"])<=included,"CLI imports excluded member")
    p.require(all(name in included for name in d["binaries"] if name!="sd-server.exe"),"unexpected executable")
    p.require(all(k in included for n in included if n in d["dependency_graph"] for k,v in d["dependency_graph"][n].items() if v=="bundled"),"included dependency requires excluded binary")
    p.require(p.sha(path)==RUNTIME,"archive changed")
    return {"scope":"cli_only_read_only_subset_plan","runtime_archive_sha256":RUNTIME,"cli_sha256":CLI,"archive_files":25,"planned_files":keep,"excluded_files":excluded,"planned_bytes":sum(r["bytes"] for r in keep),"cli_static_closure":d["cli_closure"],"included_binary_imports":{n:r for n,r in d["binaries"].items() if n in included},"normalized_notices":d["normalized_notices"],"limitations":["PE imports and delay imports only; dynamically loaded CPU plugins included conservatively; static linkage and embedded bytes not proven absent.","No WebUI executable or start scripts selected. CLI scope is not a full rights or installation approval."],"server_execution_authorized":False,"redistribution_authorized":False,"installation_authorized":False,"model_download_authorized":False,"inference_authorized":False,"render_authorized":False,"commercial_clearance":False,"blocked":460}

def main():
    a=argparse.ArgumentParser();a.add_argument("--archive",required=True,type=Path);a.add_argument("--out",type=Path);x=a.parse_args()
    r=plan(x.archive)
    if x.out:
        p.require(x.out.is_absolute() and x.out.drive.upper()=="D:" and x.out.parent.is_dir() and x.out.parent.resolve()==x.out.parent and not x.out.exists(),"new D evidence file")
        with x.out.open("x",encoding="utf-8",newline="\n") as f:json.dump(r,f,indent=2);f.write("\n")
    print(json.dumps(r,indent=2))
if __name__=="__main__":main()
