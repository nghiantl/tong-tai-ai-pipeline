"""One-shot text-only frontend evidence collection. Never retrieves npm tarballs."""
import argparse,base64,hashlib,json,re,urllib.request,urllib.parse,urllib.error
from pathlib import Path
import prepare as p
import commercial_rights_gate as rights

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise ValueError("redirect forbidden for evidence metadata")
def get_text(url,max_bytes=512*1024):
    parsed=urllib.parse.urlsplit(url)
    p.require(parsed.scheme=="https" and parsed.hostname in ("registry.npmjs.org","raw.githubusercontent.com") and not parsed.username and not parsed.password and not parsed.query and not parsed.fragment and parsed.port is None,"restricted evidence URL")
    p.require(not parsed.path.lower().endswith((".tgz",".tar",".gz",".zip",".exe",".dll",".safetensors",".ckpt")),"binary downloads prohibited")
    req=urllib.request.Request(url,headers={"User-Agent":"Phase4J-source-evidence/1","Accept":"application/json, text/plain, */*"})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=15) as r:
        b=r.read(max_bytes+1)
    p.require(0<len(b)<=max_bytes,"metadata response size")
    b.decode("utf-8")
    return b
def pack(b):
    return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"base64":base64.b64encode(b).decode("ascii")}
def packages():
    raw=rights.verify_raw(p.load(p.HERE/"raw-rights-evidence.json"))
    inventory=p.load(p.HERE/"frontend-dependency-inventory.json")
    rights.verify_frontend_closure(raw,inventory)
    lock=raw[("leejet/sdcpp-webui","0c27f95a38c89bb601d6b1f0d70717a63c48a71e","pnpm-lock.yaml")].decode("utf-8")
    section=lock.split("\npackages:\n",1)[1].split("\nsnapshots:\n",1)[0]
    index={};key=None
    for line in section.splitlines():
        m=re.fullmatch(r"  (\S.*?):",line)
        if m:key=m[1].strip("'")
        m=re.search(r"integrity: (sha512-[A-Za-z0-9+/=]+)",line)
        if m and key:index[key]=m[1]
    out=[]
    for row in inventory["dependency_closure"]:
        k=row["package"];name,sep,version=k.rpartition("@")
        p.require(sep and k in index and re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?",version),"exact npm version and integrity")
        out.append((name,version,index[k]))
    p.require(len(out)==36 and len(set(out))==36,"package coverage")
    return out
def repo_info(meta):
    repo=meta.get("repository") or {};url=repo.get("url","") if isinstance(repo,dict) else repo
    rev=meta.get("gitHead","")
    m=re.fullmatch(r"(?:git\+)?https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?/?",url)
    if not m or not re.fullmatch(r"[0-9a-f]{40}",rev):return None
    name=m[1];p.require(all(x not in (".","..") for x in name.split("/")),"repository path")
    directory=repo.get("directory","") if isinstance(repo,dict) else ""
    if directory and (not re.fullmatch(r"[A-Za-z0-9_./-]+",directory) or any(x in ("",".","..") for x in directory.split("/"))):return None
    return name,rev,directory
def collect():
    results=[]
    for name,version,integrity in packages():
        url="https://registry.npmjs.org/"+urllib.parse.quote(name,safe="")+"/"+version
        row={"package":name,"version":version,"metadata_url":url,"lock_integrity":integrity,"license_reviewed":False}
        try:
            raw=get_text(url);meta=json.loads(raw)
            p.require(meta["name"]==name and meta["version"]==version and meta.get("dist",{}).get("integrity")==integrity,"npm identity or lock integrity mismatch")
            row.update(metadata=pack(raw),declared_license=meta.get("license"),metadata_match=True,source_license=None)
            info=repo_info(meta)
            if info:
                repo,rev,directory=info
                candidates=([directory+"/LICENSE",directory+"/LICENSE.md",directory+"/LICENSE.txt"] if directory else [])+["LICENSE","LICENSE.md","LICENSE.txt","LICENSE-MIT"]
                for path in candidates:
                    u="https://raw.githubusercontent.com/"+repo+"/"+rev+"/"+path
                    try:
                        b=get_text(u,128*1024);row["source_license"]={"repo":repo,"revision":rev,"path":path,"url":u,**pack(b)};break
                    except (OSError,ValueError,UnicodeError):continue
            row["status"]="source_license_found" if row["source_license"] else "metadata_only"
        except (OSError,ValueError,KeyError,UnicodeError) as exc:row.update(status="unresolved",error=str(exc)[:500],metadata_match=False)
        results.append(row)
    return {"scope":"exact_frontend_metadata_and_source_license_text_only","packages":results,"package_count":len(results),"metadata_matches":sum(x.get("metadata_match") is True for x in results),"source_license_count":sum(bool(x.get("source_license")) for x in results),"npm_tarballs_downloaded":0,"packages_installed":0,"commercial_clearance":False,"installation_authorized":False,"inference_authorized":False,"render_authorized":False,"blocked":460}
def main():
    a=argparse.ArgumentParser();a.add_argument("--out",required=True,type=Path);x=a.parse_args()
    p.require(x.out.is_absolute() and x.out.drive.upper()=="D:" and x.out.parent.is_dir() and x.out.parent.resolve()==x.out.parent,"existing D evidence directory")
    p.require(x.out.name=="frontend-rights-metadata.json" and not x.out.exists(),"new evidence report required")
    r=collect()
    with x.out.open("x",encoding="utf-8",newline="\n") as f:json.dump(r,f,indent=2,ensure_ascii=True);f.write("\n")
    print(json.dumps({k:v for k,v in r.items() if k!="packages"},indent=2))
if __name__=="__main__":main()
