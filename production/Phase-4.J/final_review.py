"""Offline owner review page and final evidence audit, no server and no merge action."""
import argparse,html,json,re
from pathlib import Path
import prepare as p
import qualification_plan as q
import qualification_evidence as ev
import shot_candidate_runner as runner
import runtime_acquisition as acq
import benchmark_runner as bench
import commercial_rights_gate as rights
import reference_trial_runner as reference

def collect(plan,workspace):
    p.require(plan["scope"]=="measured_plan_only","actual measured manifest required")
    rows=[]
    for job in plan["jobs"]:
        candidates=[];finals={}
        for cid in ("C1","C2","C3"):
            d=workspace/job["shot_id"]/cid
            if not d.exists():continue
            p.require(d.resolve().is_relative_to(workspace.resolve()),"candidate path")
            c=p.load(d/"candidate.json");p.require(c["id"]==cid and c["source_fingerprint"]==job["source_fingerprint"],"candidate binding")
            _,key=runner.settings_for(job,c["settings"]);p.require(key==c["cache_key"],"candidate cache")
            f=ev.file_bound(workspace,c["image"]);q.png_dimensions(f,(c["settings"]["width"],c["settings"]["height"]))
            p.require(f.resolve()==(d/"candidate.png").resolve(),"candidate path binding")
            ev.file_bound(workspace,c["log"])
            candidates.append(c)
            if (d/"upscale.json").is_file():
                u=p.load(d/"upscale.json")
                p.require(u["shot_id"]==job["shot_id"] and u["id"]==cid and u["source_fingerprint"]==job["source_fingerprint"] and u["upscale"]=="lanczos" and u["upscale_source_sha256"]==c["image"]["sha256"],"upscale binding")
                final=ev.file_bound(workspace,u["final_image"]);q.png_dimensions(final);p.require(final.resolve()==(d/"final.png").resolve(),"final path binding")
                finals[cid]=u
        p.require(candidates and finals,"missing candidate/upscale "+job["shot_id"])
        rows.append({"shot_id":job["shot_id"],"source_fingerprint":job["source_fingerprint"],"prompt":job["prompt"]["image_prompt"],"references":[{"id":r["id"],"uri":(p.ROOT/r["path"]).resolve().as_uri()} for r in job["references"]],"candidates":candidates,"finals":finals})
    return rows
def review_html(plan,workspace):
    p.require(workspace.is_dir() and not workspace.is_symlink(),"review workspace")
    rows=collect(plan,workspace)
    doc={"plan_sha256":q.digest(plan),"rows":rows,"qa":q.QA,"model_sha256":q.MODEL,"runtime_archive_sha256":q.RUNTIME,"cli_sha256":q.CLI}
    # Escape JSON for HTML script data; no third-party assets or requests.
    data=json.dumps(doc,ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    page="""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file: data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'"><title>Phase 4.J - Owner Review</title><style>body{font:16px system-ui;max-width:1100px;margin:auto;padding:24px;background:#f5f5f5;color:#222}section{background:white;padding:18px;margin:18px 0;border:1px solid #ccc;border-radius:8px}img{max-width:220px;max-height:390px;object-fit:contain}label{display:inline-block;margin:6px}input[type=number]{width:52px}textarea{width:95%}button{padding:12px}pre{white-space:pre-wrap}figure{display:inline-block;margin:8px}small{display:block}</style><h1>Phase 4.J – 12 shot qualification</h1><p>Đối chiếu ảnh gốc, candidate và bản 1080×1920. Chấm điểm từng tiêu chí; không chọn PASS nếu sai nhân vật, continuity hoặc có lỗi nghiêm trọng. Không có thao tác render sản xuất.</p><div id="shots"></div><label><input type="checkbox" id="offline">Xác nhận ảnh được tạo offline trên CPU theo phạm vi đã phê duyệt</label><button id="export">Xuất JSON nghiệm thu</button><p id="status"></p><script type="application/json" id="data">"""+data+"""</script><script>
const d=JSON.parse(document.getElementById('data').textContent), forms=[];
function el(tag,text,parent){const x=document.createElement(tag);if(text!==null)x.textContent=text;if(parent)parent.append(x);return x}
for(const shot of d.rows){const s=el('section',null,document.getElementById('shots'));el('h2',shot.shot_id,s);el('p',shot.prompt,s);const refs=el('div',null,s);for(const r of shot.references){const f=el('figure',null,refs);let im=el('img',null,f);im.src=r.uri;el('figcaption',r.id,f)}
const choice=el('select',null,s);el('option','Chọn candidate đã upscale',choice).value='';
for(const c of shot.candidates){const f=el('figure',null,s);let im=el('img',null,f);im.src=c.image.path;el('figcaption',c.id+' · '+c.settings.strategy,f);if(shot.finals[c.id]){const u=shot.finals[c.id];let im2=el('img',null,f);im2.src=u.final_image.path;el('figcaption','1080×1920 · '+u.final_image.sha256.slice(0,12),f);el('option',c.id,choice).value=c.id}}
const scores={};const qa=el('div',null,s);for(const [k,max] of Object.entries(d.qa)){const l=el('label',k+' / '+max+' ',qa);let x=el('input',null,l);x.type='number';x.min=0;x.max=max;x.step=1;scores[k]=x}
const critical=el('textarea',null,s);critical.placeholder='Lỗi nghiêm trọng (mỗi dòng một lỗi; để trống nếu không có)';const l=el('label','Đồng ý ảnh đã chọn đúng với hash và QA ',s);const approved=el('input',null,l);approved.type='checkbox';forms.push({shot,choice,scores,critical,approved})}
document.getElementById('export').onclick=()=>{const status=document.getElementById('status');try{if(!document.getElementById('offline').checked)throw Error('Chưa xác nhận offline');const shots=forms.map(f=>{const c=f.choice.value,u=f.shot.finals[c];if(!u||!f.approved.checked)throw Error('Chưa duyệt '+f.shot.shot_id);const qa={};for(const [k,x] of Object.entries(f.scores)){if(x.value===''||!Number.isInteger(Number(x.value))||Number(x.value)<0||Number(x.value)>d.qa[k])throw Error('Điểm chưa hợp lệ '+f.shot.shot_id);qa[k]=Number(x.value)}const defects=f.critical.value.split('\\n').map(x=>x.trim()).filter(Boolean);if(defects.length||qa.identity<23||Object.values(qa).reduce((a,b)=>a+b,0)<90)throw Error('QA chưa đạt '+f.shot.shot_id);return {shot_id:f.shot.shot_id,source_fingerprint:f.shot.source_fingerprint,candidates:f.shot.candidates,selected_candidate:c,final_image:u.final_image,upscale:u.upscale,upscale_source_sha256:u.upscale_source_sha256,qa,critical_defects:defects,owner_review:{approved:true,approved_sha256:u.final_image.sha256}}});const report={mode:'measured_local',plan_sha256:d.plan_sha256,runtime_archive_sha256:d.runtime_archive_sha256,cli_sha256:d.cli_sha256,model_sha256:d.model_sha256,offline_owner_confirmed:true,backend:'CPU',render_authorized:false,blocked:460,shots};const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));a.download='shot-review.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);status.textContent='Đã tạo JSON bằng chứng; không cấp quyền render.'}catch(e){status.textContent=e.message}}
</script></html>"""
    path=workspace/"owner-review.html"
    with path.open("x",encoding="utf-8",newline="\n") as f:f.write(page)
    return {"review_page":str(path),"shots":len(rows),"owner_approved":False,**q.DENIED}
def readiness():
    gate=rights.audit(*[p.load(p.HERE/n) for n in ("raw-rights-evidence.json","model-provenance-review.json","STATIC-DEPENDENCY-ACCEPTANCE.json")])
    return {"commercial_clearance":gate["commercial_clearance"],"a2_approval_committed":acq.A2_APPROVAL_SHA256 is not None,"benchmark_approval_committed":bench.BENCHMARK_APPROVAL_SHA256 is not None,"shot_approval_committed":runner.SHOTS_APPROVAL_SHA256 is not None,"reference_approval_committed":reference.REFERENCE_APPROVAL_SHA256 is not None,"missing_acceptances":[n for n in ("A2-ACCEPTANCE.json","A3-ACCEPTANCE.json","BENCHMARK-ACCEPTANCE.json","REFERENCE-ACCEPTANCE.json","SHOT-ACCEPTANCE.json","FINAL-UAT-ACCEPTANCE.json") if not (p.HERE/n).is_file()],"required_si":64,"required_qa":200,"required_uat":40,"merge_ready":False,"note":"No merge readiness from presence or self-reported scores alone; review measured evidence and final CI before separate owner acceptance.",**q.DENIED}
def checklist_audit(report,root):
    locked=p.load(p.HERE/"qa-checklist.json");counts={}
    for group,n in (("requirements",64),("qa",200),("uat",40)):
        expected={x["id"] for x in locked[group]};p.require(len(expected)==n,"locked checklist")
        seen=set()
        for row in report[group]:
            i=row["id"];p.require(i in expected and i not in seen,"checklist ID")
            seen.add(i);p.require(row["status"]=="pass" and isinstance(row["reason"],str) and bool(row["reason"].strip()),"unpassed criterion "+i)
            p.require(isinstance(row["evidence"],list) and bool(row["evidence"]),"missing criterion evidence "+i)
            for f in row["evidence"]:ev.file_bound(root,f)
        p.require(seen==expected,"incomplete checklist "+group)
        counts[group]=len(seen)
    p.require(report["owner_final_acceptance"] is True and report["render_authorized"] is False and report["blocked"]==460,"owner acceptance scope")
    return counts
def verify_final(plan,benchmark_report,benchmark_root,shot_report,shot_root,checklist,checklist_root):
    b=ev.benchmark(benchmark_report,benchmark_root)
    s=ev.shots(plan,shot_report,shot_root)
    p.require(b["targets_met"] and s["visual_thresholds_met"],"measured thresholds not met")
    counts=checklist_audit(checklist,checklist_root)
    # This validates submitted evidence, not live CI or legal rights.
    return {"benchmark":b,"shots":s,"checklist_counts":counts,"submitted_evidence_valid":True,"merge_ready":False,"remaining_review":"Verify independent source/rights, real local measurements and live CI on final commit; explicit owner final acceptance required.",**q.DENIED}
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["readiness","review","verify-final"]);a.add_argument("--manifest",type=Path);a.add_argument("--phase4i",type=Path);a.add_argument("--workspace",type=Path);a.add_argument("--benchmark-root",type=Path);a.add_argument("--checklist-root",type=Path);x=a.parse_args()
    if x.mode=="readiness":r=readiness()
    else:
        p.require(all(v is not None for v in (x.manifest,x.phase4i,x.workspace)),"review paths required")
        plan=q.plan(p.load(x.manifest),x.phase4i)
        if x.mode=="review":r=review_html(plan,x.workspace)
        else:
            p.require(x.benchmark_root is not None and x.checklist_root is not None,"benchmark and checklist roots required")
            r=verify_final(plan,p.load(x.benchmark_root/"benchmark-report.json"),x.benchmark_root,p.load(x.workspace/"shot-review.json"),x.workspace,p.load(x.checklist_root/"final-uat.json"),x.checklist_root)
    print(json.dumps(r,ensure_ascii=True,indent=2))
if __name__=="__main__":main()
