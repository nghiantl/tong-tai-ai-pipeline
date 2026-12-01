"""Planning-only cache/resume/retry policy. Never launches a renderer."""
import hashlib,json
from pathlib import Path
def key(input_key,renderer_fingerprint):
    if not renderer_fingerprint:raise ValueError("Qualified renderer fingerprint required")
    return hashlib.sha256(json.dumps([input_key,renderer_fingerprint],separators=(",",":")).encode()).hexdigest()
def cache_hit(task,record,root,renderer_fingerprint):
    if task["state"]=="blocked" or task.get("blockers"):return False
    if record.get("key")!=key(task["input_key"],renderer_fingerprint) or record.get("visual_qa")!="pass":return False
    root=Path(root).resolve();p=(root/task["output"]).resolve()
    return p.is_relative_to(root) and p.is_file() and p.stat().st_size>0 and hashlib.sha256(p.read_bytes()).hexdigest()==record.get("sha256")
def retry_allowed(task):
    return task["state"]=="failed" and not task.get("blockers") and 0<=task["attempts"]<task["max_attempts"]
def resume_state(task,record,root,renderer_fingerprint):
    if task["state"]=="blocked" or task.get("blockers"):return "blocked"
    if cache_hit(task,record,root,renderer_fingerprint):return "cached"
    if task["state"]=="failed":return "retry_pending" if retry_allowed(task) else "failed_terminal"
    return "pending_review"
