"""Read-only candidate playback; explicit selection export, never apply."""
import argparse, json, hashlib, secrets, os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from correction import ROOT, FAIL_IDS, load, save, sha, require, baseline
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--port",type=int,default=8766);a=p.parse_args()
    out=a.out.resolve();require(out!=ROOT and not any(out.is_relative_to(ROOT/d) for d in ("voices","production","episodes","characters","locations","story","bible",".git")),"separate output required")
    work=out/"correction";b=load(work/"baseline.json");require(baseline(out)==b,"baseline changed")
    manifest=load(work/"candidates.json");files={};rows=[]
    for lid in sorted(FAIL_IDS):
        group=[m for m in manifest if m["line_id"]==lid]
        require(len(group)==3 and {m["candidate"] for m in group}==set("ABC"),"candidate coverage")
        original=work/lid/"original.wav";require(sha(original)==b[lid]["sha256"],"original backup")
        files[lid+"/original"]=(original,b[lid]["sha256"])
        for m in group:
            f=work/lid/(m["candidate"]+".wav")
            require(sha(f)==m["sha256"] and m["original_sha256"]==b[lid]["sha256"],"candidate hash")
            files[lid+"/"+m["candidate"]]=(f,m["sha256"])
        rows.append({"line_id":lid,"text":b[lid]["row"]["text"],"voice_id":b[lid]["row"]["voice_id"],"candidates":group})
    selected=work/"selections.json";state=load(selected) if selected.exists() else {};token=secrets.token_urlsafe(24)
    html=Path(__file__).with_name("correction-review.html").read_bytes()
    class Handler(BaseHTTPRequestHandler):
        def send(self,data,kind,status=200):
            self.send_response(status);self.send_header("Content-Type",kind);self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(data)
        def js(self,d,status=200):self.send(json.dumps(d,ensure_ascii=False).encode(),"application/json; charset=utf-8",status)
        def local(self):return self.headers.get("Host")==f"127.0.0.1:{a.port}"
        def do_GET(self):
            if not self.local():return self.js({"error":"Forbidden"},403)
            path=urlsplit(self.path).path
            if path=="/":return self.send(html,"text/html; charset=utf-8")
            if path=="/data":return self.js({"rows":rows,"state":state,"token":token})
            if path.startswith("/audio/") and path[7:] in files:
                f,h=files[path[7:]];data=f.read_bytes()
                if hashlib.sha256(data).hexdigest()!=h:return self.js({"error":"Hash changed"},409)
                return self.send(data,"audio/wav")
            return self.js({"error":"Not found"},404)
        def do_POST(self):
            if not self.local() or self.path!="/select" or self.headers.get("Origin")!=f"http://127.0.0.1:{a.port}" or self.headers.get("X-Token")!=token:return self.js({"error":"Forbidden"},403)
            try:
                n=int(self.headers.get("Content-Length",0));require(0<n<10000,"length")
                d=json.loads(self.rfile.read(n));lid=d["line_id"];label=d["candidate"]
                require(lid in FAIL_IDS and label in "ABC" and len(label)==1,"invalid selection")
                f,h=files[lid+"/"+label];require(sha(f)==h and d["sha256"]==h,"stale candidate")
                require(all(d.get(k) is True for k in ("pronunciation","acting","emotion","continuity")),"all four checks required")
                state[lid]={"candidate":label,"sha256":h,"original_sha256":b[lid]["sha256"],"review":{k:"pass" for k in ("pronunciation","acting","emotion","continuity")},"status":"selected_pending_apply"}
                save(selected,state);return self.js(state)
            except (ValueError,KeyError,TypeError) as e:return self.js({"error":str(e)},400)
    print(f"http://127.0.0.1:{a.port}",flush=True)
    try:ThreadingHTTPServer(("127.0.0.1",a.port),Handler).serve_forever()
    except KeyboardInterrupt:pass
if __name__=="__main__":main()
