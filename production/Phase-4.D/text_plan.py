"""Read-only planning and fixed synthetic text fixtures."""
import hashlib,json,unicodedata
from pathlib import Path
FPS=25
FRAMES=125
ENCODERS=("libx264","h264_qsv","h264_amf")
SAFE=(108,192,972,1728)
TITLE="CÔ VỢ HỢP ĐỒNG CỦA TỔNG TÀI\nHẾT\nHợp đồng có thể hết hạn, nhưng tình yêu chân thành thì không.\nCảm ơn bạn đã đồng hành cùng Minh Phong và An Nhiên suốt 11 tập phim. ❤️"
QUOTE="Cô Hạ, những tài sản này vốn thuộc về gia đình cô."
def check(ok,msg):
    if not ok:raise ValueError(msg)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def suite():
    texts=[
        ("static","Thử chữ tiếng Việt\nĂ Â Ê Ô Ơ Ư Đ", "center",False,False),
        ("fade","Ánh sáng dịu dàng\nHòa bình và yêu thương","center",True,False),
        ("multiline","Đường về nhà\nChuyện nhỏ mỗi ngày\nỪ, hãy mỉm cười!","center",False,False),
        ("left","Ắ Ằ Ẳ Ẵ Ặ\nẤ Ầ Ẩ Ẫ Ậ\nỨ Ừ Ử Ữ Ự","left",False,False),
        ("right","Ế Ề Ể Ễ Ệ\nỐ Ồ Ổ Ỗ Ộ\nỚ Ờ Ở Ỡ Ợ","right",False,False),
        ("outline","Đậm nét chữ Việt\nTử tế và chân thành","center",False,True)]
    return [{"id":i,"text":unicodedata.normalize("NFC",t),"align":a,"fade":f,"outline":o,"frames":FRAMES,"fps":FPS,"resolution":[1080,1920],"font_size":64,"line_spacing":24,"safe":list(SAFE)} for i,t,a,f,o in texts]
def validate(c):
    check(c in suite(),"only exact synthetic fixtures permitted")
    check(c["text"]==unicodedata.normalize("NFC",c["text"]),"NFC")
    check(all(ch=="\n" or not unicodedata.category(ch).startswith("C") for ch in c["text"]),"control character")
    check(all(0<len(s)<=24 for s in c["text"].splitlines()),"line length")
    return c
def plan(manifest):
    rows=manifest["shots"]
    check(len(rows)==460 and len({r["shot_id"] for r in rows})==460,"coverage")
    counts={k:sum(r["technique"]==k for r in rows) for k in ("motion_2_5d","image_to_video","lip_sync","text_overlay")}
    check(counts=={"motion_2_5d":295,"image_to_video":94,"lip_sync":70,"text_overlay":1},"techniques")
    overlays=[]
    for r in rows:
        check(r["status"]=="planned_blocked" and r["blockers"] and r["input_key"]==digest({k:v for k,v in r.items() if k!="input_key"}),"source identity/gate")
        o=r["prompt"]["overlay"]
        if o is None:continue
        title=r["technique"]=="text_overlay"
        check(o["method"]=="editor_text" and o["readability_review"] is True and o["start"]==r["start"] and o["end"]==r["end"],"overlay timeline")
        check((title and r["shot_id"]=="EP11-SC18-SH02" and r["start"]==175 and r["end"]==180 and o["text"]==TITLE) or (not title and r["scene_id"]=="EP08-SC18" and o["text"]==QUOTE),"locked overlay")
        overlays.append({"shot_id":r["shot_id"],"technique":r["technique"],"text_sha256":hashlib.sha256(o["text"].encode()).hexdigest(),"frames":round((o["end"]-o["start"])*25),"state":"blocked"})
    check(len(overlays)==3 and sum(r["technique"]=="text_overlay" for r in overlays)==1,"overlay coverage")
    return {"overlays":overlays,"render_authorized":False,"render_ready":0,"manifest_sha256":digest(manifest)}
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--manifest",type=Path,required=True);a=p.parse_args()
    print(json.dumps(plan(json.loads(a.manifest.read_text(encoding="utf-8")))))
