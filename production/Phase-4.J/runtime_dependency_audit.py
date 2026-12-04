"""Static PE inspection only: no extraction, DLL loading, subprocess or network."""
import argparse, hashlib, json, re, struct, zipfile
from pathlib import Path
import prepare as p
import archive_audit as archive

def parse_pe(b):
    def check(ok,msg):
        p.require(ok,"PE: "+msg)
    def u(off,fmt):
        n=struct.calcsize(fmt)
        check(0<=off<=len(b)-n,"truncated field")
        return struct.unpack_from(fmt,b,off)[0]
    check(b[:2]==b"MZ","DOS signature")
    pe=u(60,"<I")
    check(b[pe:pe+4]==b"PE\0\0","signature")
    check(u(pe+4,"<H")==0x8664,"not AMD64")
    ns=u(pe+6,"<H"); optsize=u(pe+20,"<H"); opt=pe+24
    check(1<=ns<=96 and optsize>=112 and opt+optsize+40*ns<=len(b),"header bounds")
    check(u(opt,"<H")==0x20b,"not PE32+")
    base=u(opt+24,"<Q"); headers=u(opt+60,"<I")
    check(0<headers<=len(b),"header size")
    dirs=u(opt+108,"<I")
    check(dirs<= (optsize-112)//8,"directory count")
    sections=[]
    for i in range(ns):
        off=opt+optsize+40*i
        vs,va,rs,rp=struct.unpack_from("<IIII",b,off+8)
        check(rp+rs<=len(b),"section raw bounds")
        sections.append((va,max(vs,rs),rp,rs))
    def locate(rva,n):
        check(rva>0 and n>0 and rva+n<=2**32,"RVA range")
        matches=[]
        if rva+n<=headers:matches.append(rva)
        for va,vs,rp,rs in sections:
            if va<=rva and rva+n<=va+vs and rva-va+n<=rs:matches.append(rp+rva-va)
        check(len(matches)==1,"unmapped or ambiguous RVA")
        return matches[0]
    def name(rva):
        out=bytearray()
        for i in range(260):
            c=b[locate(rva+i,1)]
            if c==0:break
            out.append(c)
        else:raise ValueError("PE: unterminated DLL name")
        s=out.decode("ascii").lower()
        check(bool(re.fullmatch(r"[a-z0-9_.-]+\.dll",s)),"invalid DLL name")
        return s
    def imports(idx,stride,delay=False):
        if dirs<=idx:return []
        rva=u(opt+112+idx*8,"<I"); size=u(opt+116+idx*8,"<I")
        if not rva and not size:return []
        check(rva and size>=stride and size<=1024*1024,"directory bounds")
        out=[]
        for i in range(min(size//stride,4096)):
            off=locate(rva+i*stride,stride)
            vals=struct.unpack_from("<"+"I"*(stride//4),b,off)
            if not any(vals):return sorted(set(out))
            if delay:
                check(vals[0] in (0,1),"delay attributes")
                nr=vals[1] if vals[0] else vals[1]-base
            else:nr=vals[3]
            out.append(name(nr))
        raise ValueError("PE: missing import terminator")
    return {"machine":"AMD64","format":"PE32+","imports":imports(1,20),"delay_imports":imports(13,32,True)}

SYSTEM=set("kernel32.dll kernelbase.dll ntdll.dll advapi32.dll bcrypt.dll bcryptprimitives.dll crypt32.dll user32.dll gdi32.dll gdi32full.dll shell32.dll shlwapi.dll ole32.dll oleaut32.dll combase.dll ws2_32.dll winhttp.dll wininet.dll iphlpapi.dll secur32.dll version.dll psapi.dll dbghelp.dll normaliz.dll setupapi.dll cfgmgr32.dll rpcrt4.dll winmm.dll imm32.dll comdlg32.dll ucrtbase.dll msvcrt.dll powrprof.dll userenv.dll wldap32.dll dnsapi.dll netapi32.dll wintrust.dll imagehlp.dll".split())
def classify(n,internal):
    if re.search(r"cuda|cublas|cudnn|nvrtc|nvcuda|amdhip|hiprtc|rocblas|rocm|vulkan|opencl",n):return "gpu_backend"
    if n in internal:return "bundled"
    if re.match(r"^(vcruntime|msvcp|msvcr|concrt)\d",n):return "msvc_runtime"
    if re.match(r"^(vcomp|libomp|libiomp|libgomp)",n):return "openmp_runtime"
    if n in SYSTEM or n.startswith(("api-ms-win-","ext-ms-win-")):return "system_candidate"
    return "unresolved"

def graph(rows):
    internal=set(rows)
    edges={n:{d:classify(d,internal) for d in sorted(set(r["imports"]+r["delay_imports"]))} for n,r in rows.items()}
    def closure(root):
        p.require(root in rows,"missing "+root)
        visited=set(); stack=[root]
        while stack:
            n=stack.pop()
            if n in visited:continue
            visited.add(n)
            stack.extend(d for d,k in edges[n].items() if k=="bundled" and d not in visited)
        external={}
        for n in sorted(visited):
            external.update({d:k for d,k in edges[n].items() if k!="bundled"})
        return {"bundled":sorted(visited),"external":external}
    return edges,closure("sd-cli.exe"),closure("sd-server.exe")

def audit(path):
    a=archive.verify_pinned_runtime(path)
    evidence=p.load(p.HERE/"A1-ACCEPTANCE.json")
    p.require(evidence["archive"]["sha256"]==a["archive_sha256"] and evidence["archive"]["files"]==len(a["files"])==25,"A1 binding")
    rows={}; notices={}
    locked={r["filename"]:r for r in evidence["license_normalization"]["rows"]}
    with zipfile.ZipFile(path) as z:
        for r in a["files"]:
            n=r["path"]
            if n.lower().endswith((".exe",".dll")):
                p.require(r["bytes"]<=64*1024**2,"PE size limit")
                b=z.read(n)
                p.require(hashlib.sha256(b).hexdigest()==r["sha256"],"PE hash mismatch")
                key=Path(n).name.lower()
                p.require(key not in rows,"duplicate binary basename")
                rows[key]={"sha256":r["sha256"],**parse_pe(b)}
            if n in locked:
                b=z.read(n); h=locked[n]
                raw=hashlib.sha256(b).hexdigest()
                normalized=hashlib.sha256(b.replace(b"\r\n",b"\n")).hexdigest()
                p.require(raw==h["bundled_sha256"]==r["sha256"] and normalized==h["source_sha256"],"notice content mismatch")
                notices[n]={"raw_sha256":raw,"normalized_sha256":normalized,"match":True}
    p.require(len(rows)==19 and len(notices)==4,"inventory counts")
    p.require(p.sha(path)==a["archive_sha256"],"archive changed")
    edges,cli,server=graph(rows)
    external={d:k for e in edges.values() for d,k in e.items() if k!="bundled"}
    vendored=p.load(p.HERE/"vendored-review.json")
    return {"scope":"static_read_only","archive_sha256":a["archive_sha256"],"binary_count":len(rows),"binaries":rows,"dependency_graph":edges,"cli_closure":cli,"server_closure":server,"external_imports":external,"gpu_imports":sorted(d for d,k in external.items() if k=="gpu_backend"),"unresolved_imports":sorted(d for d,k in external.items() if k=="unresolved"),"msvc_runtime":sorted(d for d,k in external.items() if k=="msvc_runtime"),"openmp_runtime":sorted(d for d,k in external.items() if k=="openmp_runtime"),"normalized_notices":notices,"vendored_review":vendored,"limitations":["PE imports and delay imports only; no proof of dynamic LoadLibrary, static linkage or runtime compatibility","System candidates not verified on owner OS","CLI closure excludes dynamically selected CPU plugins; server closure does not prove separation"],"installation_ready":False,"rights_confirmed":False,"extraction_authorized":False,"installation_authorized":False,"executable_launch_authorized":False,"model_download_authorized":False,"inference_authorized":False,"render_authorized":False,"blocked":460}
def main():
    a=argparse.ArgumentParser();a.add_argument("--path",required=True,type=Path);x=a.parse_args()
    print(json.dumps(audit(x.path),indent=2))
if __name__=="__main__":main()
