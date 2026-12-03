"""Validate metadata-only evidence from official GitHub API; never fetch or execute."""
import argparse,json,re
from pathlib import Path
import prepare as p
TAG="master-1173-95bb623"
NAME="sd-master-95bb623-bin-win-cpu-x64.zip"
BASE="https://github.com/leejet/stable-diffusion.cpp"
def inspect(release,commit,tagref):
    p.require(release["tag_name"]==TAG and release["draft"] is False,"release identity")
    p.require(release["html_url"]==BASE+"/releases/tag/"+TAG,"release URL")
    sha=commit["sha"]
    p.require(re.fullmatch("[0-9a-f]{40}",sha) and sha.startswith("95bb623"),"full commit")
    p.require(commit["html_url"]==BASE+"/commit/"+sha,"commit URL")
    p.require(tagref["ref"]=="refs/tags/"+TAG and tagref["object"]["type"]=="commit" and tagref["object"]["sha"]==sha,"direct tag binding; annotated tags need separate review")
    rows=[x for x in release["assets"] if x["name"]==NAME]
    p.require(len(rows)==1,"exact CPU archive absent or duplicate")
    x=rows[0];digest=x.get("digest")
    p.require(x["browser_download_url"]==BASE+"/releases/download/"+TAG+"/"+NAME and x["state"]=="uploaded","asset URL/state")
    p.require(type(x["size"]) is int and 0<x["size"]<=2*p.GIB,"asset size")
    p.require(isinstance(digest,str) and re.fullmatch("sha256:[0-9a-f]{64}",digest),"publisher digest absent")
    return {"scope":"metadata_only_untrusted_local_evidence_pending_review","runtime_tag":TAG,"runtime_commit":sha,"filename":NAME,"bytes":x["size"],"sha256":digest[7:],"url":x["browser_download_url"],"commit_signature_verified":commit.get("commit",{}).get("verification",{}).get("verified") is True,"known_model_and_runtime_bytes":4265146304+x["size"],"license_and_dependencies_bytes":None,"total_download_bytes":None,"rights_confirmed":False,"download_authorized":False,"inference_authorized":False,"render_authorized":False,"blocked":460}
def main():
    a=argparse.ArgumentParser();a.add_argument("--release",type=Path,required=True);a.add_argument("--commit",type=Path,required=True);a.add_argument("--tag",type=Path,required=True);x=a.parse_args()
    def read(path):
        p.require(path.stat().st_size<=4*1024**2,"metadata file too large")
        return json.loads(path.read_text(encoding="utf-8-sig"))
    print(json.dumps(inspect(read(x.release),read(x.commit),read(x.tag)),ensure_ascii=True))
if __name__=="__main__":main()
