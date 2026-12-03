"""Read-only ZIP structural audit; not publisher verification, never extracts or launches."""
import argparse,json,stat,zipfile,re,hashlib
from pathlib import Path,PurePosixPath
import prepare as p
MAX_FILES=1024
MAX_TOTAL=2*1024**3
def inspect(path):
    p.require(path.is_file() and not path.is_symlink(),"archive file required")
    p.require(path.stat().st_size<=MAX_TOTAL,"archive size cap")
    rows=[];seen=set();total=0
    with zipfile.ZipFile(path) as z:
        entries=z.infolist();p.require(0<len(entries)<=MAX_FILES,"entry count")
        for e in entries:
            name=e.filename
            parts=name.rstrip("/").split("/")
            p.require(bool(name) and not name.startswith("/") and "\\" not in name and all(x not in ("",".","..") and not re.search(r'[:<>|?*"\x00-\x1f]',x) and not x.endswith((" ",".")) and not re.fullmatch(r'(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?',x) for x in parts),"unsafe archive path")
            key=name.rstrip("/").casefold();p.require(key not in seen,"duplicate path");seen.add(key)
            kind=stat.S_IFMT(e.external_attr>>16)
            p.require(kind in (0,stat.S_IFREG,stat.S_IFDIR) and not e.flag_bits&1,"special or encrypted entry")
            p.require(e.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),"unsupported compression")
            total+=e.file_size;p.require(total<=MAX_TOTAL,"uncompressed size cap")
            if not e.is_dir():
                h=hashlib.sha256();count=0
                with z.open(e) as f:
                    for data in iter(lambda:f.read(1024*1024),b""):
                        count+=len(data);p.require(count<=e.file_size,"entry length");h.update(data)
                p.require(count==e.file_size,"entry length")
                rows.append({"path":name,"bytes":count,"sha256":h.hexdigest()})
    return {"archive_sha256":p.sha(path),"archive_bytes":path.stat().st_size,"uncompressed_bytes":total,"files":rows,"structural_audit_pass":True,"publisher_digest_verified":False,"rights_confirmed":False,"runtime_lock_complete":False,"download_authorized":False,"inference_authorized":False,"render_authorized":False}
def main():
    a=argparse.ArgumentParser();a.add_argument("--path",required=True,type=Path);x=a.parse_args()
    print(json.dumps(inspect(x.path),ensure_ascii=True))
if __name__=="__main__":main()
