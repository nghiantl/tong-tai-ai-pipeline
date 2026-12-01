"""Local-only Voice QA web server. Writes review state, never source WAVs."""
import argparse, hashlib, json, os, secrets, tempfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from threading import Lock
ROOT=Path(__file__).resolve().parents[2]
FIELDS=("pronunciation","acting","emotion","continuity")
def load(p): return json.loads(p.read_text(encoding="utf-8"))
def identity(row): return row["line_id"]+":"+row["audio_sha256"]
def normalize(payload):
    ratings={k:payload.get(k,"pending") for k in FIELDS}
    if any(v not in ("pending","pass","fail") for v in ratings.values()): raise ValueError("Invalid rating")
    notes=payload.get("notes","")
    if not isinstance(notes,str) or len(notes)>4000: raise ValueError("Invalid notes")
    decision="regenerate_review" if "fail" in ratings.values() else ("pass" if all(v=="pass" for v in ratings.values()) else "pending")
    return {**ratings,"notes":notes,"decision":decision}
def queue(rows,state):
    return [{ "line_id":r["line_id"],"audio_sha256":r["audio_sha256"],"voice_id":r["voice_id"],"text":r["text"],"status":"awaiting_owner_approval","review":state[identity(r)]} for r in rows if state.get(identity(r),{}).get("decision")=="regenerate_review"]
def atomic(path,data):
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f: json.dump(data,f,ensure_ascii=False,indent=2)
        os.replace(tmp,path)
    finally: Path(tmp).unlink(missing_ok=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--port",type=int,default=8765);a=p.parse_args()
    out=a.out.resolve()
    if out==ROOT or any(out.is_relative_to(ROOT/d) for d in ("voices","production","episodes","characters","locations","story","bible",".git")): raise ValueError("Separate output directory required")
    if load(out/"summary.json")["mode"]!="measured_local": raise ValueError("Real measured reports required")
    rows=[]
    for i in range(1,12):
        ep=f"EP{i:02d}"
        d=load(out/ep/"dialogue-timing.json")
        if d["mode"]!="measured_local": raise ValueError("Fixture not allowed")
        rows.extend(d["records"])
    byid={r["line_id"]:r for r in rows}
    if len(rows)!=169 or len(byid)!=169: raise ValueError("Coverage")
    for r in rows:
        expected=ROOT/"voices/output"/r["episode"]/(r["line_id"]+".wav")
        if (ROOT/r["audio_path"]).resolve()!=expected.resolve() or not expected.resolve().is_relative_to(ROOT/"voices/output"): raise ValueError("Invalid audio path")
        if hashlib.sha256(expected.read_bytes()).hexdigest()!=r["audio_sha256"]: raise ValueError("Audio changed: "+r["line_id"])
    statefile=out/"review-progress.json"
    state=load(statefile) if statefile.exists() else {}
    state={identity(r):normalize(state[identity(r)]) for r in rows if identity(r) in state}
    mutex=Lock();token=secrets.token_urlsafe(24)
    html=Path(__file__).with_name("voice-review.html").read_text(encoding="utf-8")
    class Handler(BaseHTTPRequestHandler):
        def send_data(self,data,ctype,status=200):
            self.send_response(status);self.send_header("Content-Type",ctype);self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.end_headers();self.wfile.write(data)
        def json(self,data,status=200): self.send_data(json.dumps(data,ensure_ascii=False).encode(),"application/json; charset=utf-8",status)
        def local(self):return self.headers.get("Host") in (f"127.0.0.1:{a.port}",f"localhost:{a.port}")
        def do_GET(self):
            if not self.local(): return self.json({"error":"Invalid host"},403)
            path=urlsplit(self.path).path
            if path=="/":return self.send_data(html.encode(),"text/html; charset=utf-8")
            if path=="/api/data":
                with mutex: return self.json({"rows":rows,"state":state,"token":token})
            if path.startswith("/audio/") and path[7:] in byid:
                r=byid[path[7:]];data=(ROOT/r["audio_path"]).read_bytes()
                if hashlib.sha256(data).hexdigest()!=r["audio_sha256"]:return self.json({"error":"Audio changed"},409)
                return self.send_data(data,"audio/wav")
            return self.json({"error":"Not found"},404)
        def do_POST(self):
            if not self.local() or self.path!="/api/review" or self.headers.get("X-Review-Token")!=token or self.headers.get("Origin") not in (f"http://127.0.0.1:{a.port}",f"http://localhost:{a.port}"):return self.json({"error":"Forbidden"},403)
            try:
                n=int(self.headers.get("Content-Length",0))
                if not 0<n<=20000:raise ValueError("Invalid length")
                data=json.loads(self.rfile.read(n));r=byid[data["line_id"]]
                if data["audio_sha256"]!=r["audio_sha256"]:raise ValueError("Stale review")
                if hashlib.sha256((ROOT/r["audio_path"]).read_bytes()).hexdigest()!=r["audio_sha256"]:raise ValueError("Audio changed")
                rating=normalize(data)
                with mutex:
                    updated={**state,identity(r):rating}
                    atomic(statefile,updated)
                    state.clear();state.update(updated)
                    atomic(out/"regeneration-queue.json",queue(rows,state))
                    return self.json({"rating":rating})
            except (ValueError,KeyError,TypeError) as e:return self.json({"error":str(e)},400)
    atomic(statefile,state);atomic(out/"regeneration-queue.json",queue(rows,state))
    print(f"Voice QA: http://127.0.0.1:{a.port} (Ctrl+C to stop)",flush=True)
    ThreadingHTTPServer(("127.0.0.1",a.port),Handler).serve_forever()
if __name__=="__main__": main()
