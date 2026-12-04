"""Read-only Phase 4.J qualification plan. Not an execution or approval tool."""
import argparse, hashlib, json, re, struct, zlib
from pathlib import Path
import prepare as p
import audit_preparation
import archive_audit
import cli_scope

MODEL=p.MODEL_SHA
RUNTIME="e0cabf6defd59998c0a630158b194e84baf2609eb87e087e54e1f3bebc5a0ba5"
CLI="bf0985f19043c4d21c082c27e5ed55ed6e7a31e315832236204ae467b77a1dff"
MEASURED="4ec627c07047cf1db1690e23374948ac7fb84855bba154883e08d3848c13116e"
FIXTURE="b3427f0476eb48c28b054130f52e1458aab0147f0c06186c270f87f1539b6f85"
QA={"identity":25,"wardrobe":10,"emotion":10,"anatomy":10,"location":10,"composition":10,"lighting":5,"continuity":10,"detail":5,"technique":5}
DENIED={"installation_authorized":False,"model_download_authorized":False,"inference_authorized":False,"image_generation_authorized":False,"render_authorized":False,"blocked":460}
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def benchmark_plan():
    cases=[("B01",256,256,10,4,1),("B02",512,512,20,4,1),("B03",512,512,20,8,1),("B04",432,768,20,4,1),("B05",576,1024,20,4,1),("B06",432,768,25,4,3)]
    return {"mode":"plan_only","prompt":"A plain ceramic cup on a wooden table, soft daylight, no people, neutral background","negative_prompt":"text, watermark, logo","seed":123456,"sampler":"euler","rng":"cpu","cfg_scale":7,"parallel":1,"ram_ceiling_bytes":24*p.GIB,"timeout_seconds":1800,"system_reserve_bytes":3*p.GIB,"output_reserve_bytes":30*p.GIB,"cases":[{"id":i,"width":w,"height":h,"steps":s,"threads":t,"repetitions":n,"target_seconds":600 if (w,h)==(432,768) else 1200 if (w,h)==(576,1024) else None} for i,w,h,s,t,n in cases],"cli_source":{"revision":"95bb623c301d6d7ececcc70c474bec8958afe36f","main_blob":"dd9089f11c81f8c170ec1be77ef1b465df38f08a","common_blob":"1101f942e41d31e813a58338bf1337d6a0c214d6"},"model_sha256":MODEL,"runtime_sha256":RUNTIME,**DENIED}
def plan(manifest,phase4i,fixture=False):
    expected=FIXTURE if fixture else MEASURED
    p.require(digest(manifest)==expected,"locked manifest mismatch")
    audit_preparation.sample_audit(phase4i)
    samples=p.load(phase4i/"image-qualification-plan.json")["samples"]
    rows={r["shot_id"]:r for r in manifest["shots"]}
    p.require(len(rows)==460 and len(samples)==12,"sample counts")
    jobs=[]
    for sample in samples:
        r=rows[sample["shot_id"]]
        p.require(r["technique"]==sample["technique"] and r["input_key"]==sample["input_key"] and digest(r["prompt"])==sample["prompt_sha256"],"sample source binding")
        refs=r["references"]
        for ref in refs:
            path=(p.ROOT/ref["path"]).resolve()
            p.require(path.is_relative_to(p.ROOT) and path.is_file() and p.sha(path)==ref["sha256"],"reference byte mismatch "+ref["id"])
        source={"shot_id":r["shot_id"],"technique":r["technique"],"input_key":r["input_key"],"prompt_sha256":sample["prompt_sha256"],"prompt":r["prompt"],"references":refs,"previous_shot":r["previous_shot"],"model_sha256":MODEL,"runtime_archive_sha256":RUNTIME}
        jobs.append({**source,"source_fingerprint":digest(source),"candidate_budget":2,"correction_budget":1,"reference_conditioning":"pending_owner_selection_and_img2img_qualification","final_resolution":[1080,1920],"owner_approved":False,"image_sha256":None,"generation_authorized":False})
    return {"scope":"fixture_only" if fixture else "measured_plan_only","manifest_sha256":expected,"jobs":jobs,"benchmark":benchmark_plan(),"qa_weights":QA,"qa_min":90,"identity_min":23,"approved":0,**DENIED}
def review_score(scores,critical):
    p.require(set(scores)==set(QA) and type(critical) is list,"QA schema")
    p.require(all(type(scores[k]) is int and 0<=scores[k]<=v for k,v in QA.items()),"QA score range")
    return {"score":sum(scores.values()),"identity":scores["identity"],"visual_threshold_met":sum(scores.values())>=90 and scores["identity"]>=23 and not critical,"owner_approved":False,"render_authorized":False}
def png_dimensions(path,expected=(1080,1920)):
    """Check bounded, non-interlaced RGB/RGBA PNG framing, CRC and scanline payload."""
    p.require(path.is_file() and not path.is_symlink() and path.stat().st_size<=32*1024**2,"PNG size or path")
    with path.open("rb") as f:
        p.require(f.read(8)==b"\x89PNG\r\n\x1a\n","PNG signature")
        first=True; idat=False; ended=False; dims=None; compressed=bytearray()
        while True:
            h=f.read(8);p.require(len(h)==8,"PNG truncated")
            n,typ=struct.unpack(">I4s",h)
            p.require(n<=32*1024**2,"PNG chunk size")
            b=f.read(n);crc=f.read(4)
            p.require(len(b)==n and len(crc)==4 and zlib.crc32(typ+b)&0xffffffff==struct.unpack(">I",crc)[0],"PNG CRC")
            if first:
                p.require(typ==b"IHDR" and n==13,"PNG header")
                w,h,depth,color,comp,fil,inter=struct.unpack(">IIBBBBB",b)
                p.require((w,h)==tuple(expected) and 0<w<=1920 and 0<h<=1920 and depth==8 and color in (2,6) and comp==fil==inter==0,"PNG format: "+json.dumps({"expected_dimensions":list(expected),"actual_dimensions":[w,h],"bit_depth":depth,"color_type":color,"compression":comp,"filter":fil,"interlace":inter}))
                dims=(w,h);stride=w*(3 if color==2 else 4)+1;first=False
            else:p.require(typ!=b"IHDR","duplicate header")
            if typ==b"IDAT":
                p.require(not ended,"noncontiguous IDAT")
                idat=True;compressed.extend(b)
            elif idat:ended=True
            if typ==b"IEND":
                p.require(n==0 and idat and not f.read(1),"PNG end")
                break
            p.require(typ in (b"IHDR",b"PLTE",b"IDAT") or typ[0]&32,"unknown critical chunk")
    limit=dims[1]*stride
    decoder=zlib.decompressobj()
    raw=decoder.decompress(bytes(compressed),limit+1)
    p.require(len(raw)==limit and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,"PNG scanline payload")
    p.require(all(raw[i]<5 for i in range(0,len(raw),stride)),"PNG filter")
    return dims
def existing_runtime(archive_path,directory):
    """Read-only comparison; never creates or extracts anything."""
    a=archive_audit.verify_pinned_runtime(archive_path)
    p.require(directory.is_dir() and not directory.is_symlink(),"existing runtime directory required")
    cli_scope.verify_accepted_inventory(a["files"])
    keep,excluded=cli_scope.select(a["files"])
    expected={x["path"]:x for x in keep}
    actual={}
    for f in directory.rglob("*"):
        p.require(not f.is_symlink() and f.resolve().is_relative_to(directory.resolve()),"runtime path escape")
        if f.is_file():actual[f.relative_to(directory).as_posix()]=f
    p.require(set(actual)==set(expected),"installed inventory differs")
    for n,f in actual.items():
        row=expected[n]
        p.require(f.stat().st_size==row["bytes"] and p.sha(f)==row["sha256"],"installed hash differs "+n)
    p.require(p.sha(actual["sd-cli.exe"])==CLI,"CLI fingerprint")
    return {"verified_files":len(actual),"excluded_files":sorted(x["path"] for x in excluded),"server_execution_authorized":False,"redistribution_authorized":False,"cli_sha256":CLI,"runtime_archive_sha256":RUNTIME,"execution_tested":False,**DENIED}
def main():
    a=argparse.ArgumentParser()
    sub=a.add_subparsers(dest="mode",required=True)
    sub.add_parser("benchmark-plan")
    q=sub.add_parser("shot-plan");q.add_argument("--manifest",type=Path,required=True);q.add_argument("--phase4i",type=Path,required=True);q.add_argument("--fixture",action="store_true")
    r=sub.add_parser("verify-existing-runtime");r.add_argument("--archive",type=Path,required=True);r.add_argument("--directory",type=Path,required=True)
    x=a.parse_args()
    p.validate_registry(p.load(p.HERE/"model-registry.json"))
    result=benchmark_plan() if x.mode=="benchmark-plan" else plan(p.load(x.manifest),x.phase4i,x.fixture) if x.mode=="shot-plan" else existing_runtime(x.archive,x.directory)
    print(json.dumps(result,ensure_ascii=True,indent=2))
if __name__=="__main__":main()
