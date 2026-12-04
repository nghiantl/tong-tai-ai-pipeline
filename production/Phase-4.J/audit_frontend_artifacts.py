"""Quarantine-only npm artifact notice audit. No extraction, install or execution."""
import argparse, base64, hashlib, io, json, re, tarfile, urllib.parse, urllib.request
from pathlib import Path, PurePosixPath
import prepare as p
import collect_frontend_rights as metadata

OWNER_REPORT_SHA256="a71f2ea97cd80d1cb411cd775ff42147ccf36842f3be51d576b1dedcdc8d9c63"
APPROVAL_SHA256="bccc8a18221c7c8c09c3d3c58e713005618aefc946325d6db8af90cb7143c0ea"
MAX_ARCHIVE=32*1024*1024
MAX_TOTAL=128*1024*1024
MAX_EXPANDED=64*1024*1024
MAX_NOTICE=1024*1024

def approval_digest(path):
    # Git may check out this JSON with CRLF on Windows. Normalize only CRLF.
    return hashlib.sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()

def approval():
    p.require(APPROVAL_SHA256 is not None,"separate owner npm artifact audit approval required")
    f=p.HERE/"FRONTEND-ARTIFACT-APPROVAL.json"
    p.require(f.is_file() and approval_digest(f)==APPROVAL_SHA256,"artifact approval binding")
    d=p.load(f)
    p.require(d["scope"]=="frontend_npm_artifact_read_only" and d["owner_report_sha256"]==OWNER_REPORT_SHA256 and d["download_authorized"] is True,"artifact audit scope")
    p.require(d["package_count"]==36 and d["max_download_bytes"]==MAX_TOTAL,"approved count/byte cap")
    for k in ("reference_rights_confirmed","model_use_accepted","package_install_authorized","execution_authorized","runtime_install_authorized","model_download_authorized","inference_authorized","render_authorized"):
        p.require(d[k] is False,"scope escalation")

def official_url(name,version):
    leaf=name.rsplit("/",1)[-1]
    return "https://registry.npmjs.org/"+name+"/-/"+leaf+"-"+version+".tgz"

def inspect(data,name,version,integrity):
    p.require(0<len(data)<=MAX_ARCHIVE,"archive size")
    p.require("sha512-"+base64.b64encode(hashlib.sha512(data).digest()).decode()==integrity,"lock SHA512 mismatch")
    notices=[];seen=set();manifest=None;expanded=0
    with tarfile.open(fileobj=io.BytesIO(data),mode="r:gz") as t:
        for m in t:
            if m.name=="package" and m.isdir():
                continue
            parts=m.name.split("/")
            p.require(len(seen)<20000 and len(parts)>=2 and parts[0]=="package" and all(x not in ("",".","..") for x in parts) and "\\" not in m.name and ":" not in m.name,"unsafe package path")
            p.require(m.name not in seen and (m.isfile() or m.isdir()),"duplicate or unsupported member")
            seen.add(m.name);expanded+=m.size
            p.require(0<=m.size and expanded<=MAX_EXPANDED,"expanded byte limit")
            if not m.isfile():continue
            leaf=parts[-1].lower()
            is_notice=bool(re.fullmatch(r"(?:licen[cs]e|copying|notice|third[-_ ]?party[-_ ]?(?:notices?(?:[-_ ]?text)?|licen[cs]es?)|copyright|authors)(?:[._-].*)?",leaf))
            if m.name=="package/package.json" or is_notice:
                p.require(m.size<=MAX_NOTICE,"notice/manifest size limit")
                f=t.extractfile(m)
                p.require(f is not None,"member read")
                b=f.read(MAX_NOTICE+1)
                p.require(len(b)==m.size,"member length mismatch")
                if m.name=="package/package.json":manifest=json.loads(b)
                else:
                    b.decode("utf-8-sig")
                    notices.append({"path":m.name,**metadata.pack(b)})
    p.require(manifest is not None and (manifest["name"],manifest["version"])==(name,version),"archive package identity")
    root_license_present=any(re.fullmatch(r"package/licen[cs]e(?:[._-].*)?",x["path"],re.I) for x in notices)
    return {"name":name,"version":version,"sha512":integrity,"archive_sha256":hashlib.sha256(data).hexdigest(),"archive_bytes":len(data),"expanded_bytes":expanded,"manifest_license":manifest.get("license"),"notices":notices,"root_license_present":root_license_present,"member_count":len(seen)}

def audit(report_path):
    approval()
    p.require(report_path.is_file() and p.sha(report_path)==OWNER_REPORT_SHA256,"owner metadata report binding")
    report=p.load(report_path);metadata.verify_report(report)
    total=0;results=[]
    for row in report["packages"]:
        name,version=row["package"],row["version"]
        meta=json.loads(metadata.unpack(row["metadata"],512*1024))
        url=official_url(name,version)
        p.require(meta["dist"]["tarball"]==url,"npm registry artifact URL mismatch")
        req=urllib.request.Request(url,headers={"User-Agent":"Phase4J-artifact-notices/1"})
        limit=min(MAX_ARCHIVE,MAX_TOTAL-total)
        p.require(limit>0,"total download budget exhausted")
        with urllib.request.build_opener(metadata.NoRedirect()).open(req,timeout=30) as response:
            length=response.headers.get("Content-Length")
            p.require(length is not None and length.isdigit() and 0<int(length)<=limit,"bounded registry content length required")
            b=response.read(int(length))
            p.require(len(b)==int(length),"truncated registry response")
        total+=len(b);p.require(total<=MAX_TOTAL,"total download limit")
        result=inspect(b,name,version,row["lock_integrity"])
        p.require(result["manifest_license"]==row["declared_license"],"declared license mismatch")
        results.append(result)
    p.require(len(results)==36,"package coverage")
    return {"scope":"npm_artifact_integrity_and_notice_evidence_not_clearance","owner_report_sha256":OWNER_REPORT_SHA256,"package_count":len(results),"download_bytes":total,"root_licenses_found":sum(x["root_license_present"] for x in results),"packages":results,"extracted_files":0,"packages_installed":0,"executed_packages":0,"embedded_payload_verified":False,"commercial_clearance":False,"installation_authorized":False,"inference_authorized":False,"render_authorized":False,"blocked":460}

def main():
    a=argparse.ArgumentParser();a.add_argument("--report",required=True,type=Path);a.add_argument("--out",required=True,type=Path);x=a.parse_args()
    p.require(x.out.is_absolute() and x.out.drive.upper()=="D:" and x.out.parent.is_dir() and x.out.parent.resolve()==x.out.parent and x.out.name=="frontend-artifact-notices.json" and not x.out.exists(),"new D: evidence file required")
    r=audit(x.report)
    with x.out.open("x",encoding="utf-8",newline="\n") as f:json.dump(r,f,indent=2);f.write("\n")
    print(json.dumps({k:v for k,v in r.items() if k!="packages"},indent=2))
if __name__=="__main__":main()
