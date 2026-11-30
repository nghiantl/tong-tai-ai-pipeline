import argparse
import json
import re
import sys
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
IDS = [f"EP{i:02d}" for i in range(1, 12)]

def load(path):
    def unique(pairs):
        result = {}
        for k,v in pairs:
            if k in result:
                raise ValueError(f"duplicate JSON key: {k}")
            result[k] = v
        return result
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)

def render(d):
    header = f"# {d['episode']} – {d['title']}\n\n180 giây · 18 cảnh dự kiến · 6 phân đoạn. Lời thoại triển khai mới, ba câu cuối giữ nguyên nguồn.\n\n"
    if d["episode"] != "EP01":
        header = f"# {d['episode']} – {d['title']}\n\n180 giây · 18 cảnh dự kiến · 6 phân đoạn. Lời thoại triển khai từ nguồn đã khóa.\n\n"
    blocks = []
    for s in d["scenes"]:
        cast = ", ".join(c["character"]+" / "+c["wardrobe"] for c in s["cast"])
        props = ", ".join(s["props"])
        lines = "\n".join(f"**{l['speaker']} ({l['start']}–{l['end']}s):** {l['text']}" for l in s["dialogue"]) or "Không thoại."
        blocks.append(f"## {s['id']} | {s['start']}–{s['end']}s | {s['location']}\n\nNhân vật/trang phục: {cast}. Đạo cụ: {props}.\n\n{s['action']}\n\n{lines}\n\nÂm thanh: {s['audio']} Chuyển: {s['transition']}.\n")
    return header + "\n".join(blocks)

def catalog(bible):
    chars = {}
    for m in re.finditer(r"^CHAR-(\d{2}) – .*?\n(.*?)(?=^CHAR-\d{2} – |^3\. Location Bible|\Z)", bible, re.M|re.S):
        chars["CHAR-"+m[1]] = set(re.findall(r"^([A-Z]{2}-\d{2})\t",m[2],re.M))
    return chars, set(re.findall(r"^LOC-\d{2}(?= – )",bible,re.M)), set(re.findall(r"^PROP-\d{2}(?=\t)",bible,re.M))

def validate(d, md, episode, schema, bible, story):
    errors = []
    def check(ok, field, msg):
        if not ok:
            errors.append(f"{episode}/{field}: {msg}")
    for e in Draft202012Validator(schema).iter_errors(d):
        errors.append(f"{episode}/schema/{'/'.join(map(str,e.absolute_path))}: {e.message}")
    if errors:
        return errors
    chars,locs,props = catalog(bible)
    check(d["episode"] == episode,"episode","directory mismatch")
    check(d["source"] == "story/Phase-1/phase-1.txt","source","invalid source")
    titles = dict(re.findall(r"^Tập (\d+) – (.+)$",story,re.M))
    check(d["title"] == titles.get(str(int(episode[2:]))),"title","source mismatch")
    for i,s in enumerate(d["scenes"]):
        field = f"scenes/{i}"
        check(s["id"] == f"{episode}-SC{i+1:02d}",field+"/id","invalid or duplicate ID")
        check((s["start"],s["end"],s["segment"]) == (i*10,(i+1)*10,i//3+1),field+"/timeline","gap, overlap or segment mismatch")
        check(s["location"] in locs,field+"/location","unknown location")
        cast = [c["character"] for c in s["cast"]]
        check(len(cast)==len(set(cast)),field+"/cast","duplicate character")
        for c in s["cast"]:
            check(c["character"] in chars,field+"/cast","unknown character")
            check(c["wardrobe"] in chars.get(c["character"],set()),field+"/wardrobe","invalid wardrobe")
        check(set(s["props"]) <= props and len(s["props"])==len(set(s["props"])),field+"/props","unknown or duplicate prop")
        last=s["start"]
        for k,l in enumerate(s["dialogue"]):
            f=field+f"/dialogue/{k}"
            check(l["speaker"] in cast,f+"/speaker","speaker absent")
            check(last <= l["start"] < l["end"] <= s["end"],f+"/timing","overlap or out of bounds")
            check(len(l["text"].split()) <= 4.5*(l["end"]-l["start"]),f+"/text","estimated speech budget exceeded")
            last=l["end"]
        check(all(s[k].strip() for k in ("action","audio","transition")),field,"blank content")
    if episode=="EP01":
        check([s["dialogue"][0]["text"] if s["dialogue"] else None for s in d["scenes"][-3:]] == ["Cô đang cần ba trăm triệu để cứu mẹ, đúng không?", "Anh điều tra tôi?", "Tôi có một đề nghị. Kết hôn với tôi."],"closing","locked dialogue mismatch")
        check(d["scenes"][-1]["transition"]=="cut_black","closing","missing cut_black")
    check(md.rstrip("\n")==render(d).rstrip("\n"),"markdown","full rendered content mismatch")
    return errors

def main(argv=None):
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group()
    g.add_argument("--episode",choices=IDS)
    g.add_argument("--all",action="store_true")
    p.add_argument("--require-complete",action="store_true")
    p.add_argument("--report",type=Path)
    a=p.parse_args(argv)
    errors=[]; results=[]
    try:
        schema=load(HERE/"screenplay.schema.json")
        Draft202012Validator.check_schema(schema)
        if load(ROOT/"production/Phase-3.A/story-source-status.json").get("production_lock") is not True:
            raise ValueError("Production Lock missing")
        bible=(ROOT/"bible/Phase-2/phase-2.txt").read_text(encoding="utf-8")
        story=(ROOT/"story/Phase-1/phase-1.txt").read_text(encoding="utf-8")
        found=sorted(x.name for x in (ROOT/"episodes").iterdir() if x.is_dir() and re.fullmatch(r"EP\d+",x.name))
        selected=[a.episode] if a.episode else found
        if a.require_complete and (a.episode or found!=IDS):
            errors.append("require-complete: expected EP01–EP11")
        if not selected: errors.append("no episodes found")
        for ep in selected:
            try:
                if ep not in IDS: raise ValueError("unknown episode directory")
                folder=ROOT/"episodes"/ep
                errs=validate(load(folder/"screenplay.json"),(folder/"screenplay.md").read_text(encoding="utf-8"),ep,schema,bible,story)
            except (OSError,ValueError,KeyError,TypeError) as e:
                errs=[f"{ep}: {e}"]
            errors.extend(errs)
            results.append({"episode":ep,"status":"FAIL" if errs else "PASS","errors":errs})
            if not errs: print(f"{ep}: 18/18 scenes, 180/180 seconds PASS")
    except (OSError,ValueError,KeyError,TypeError) as e:
        errors.append(str(e))
    report={"status":"FAIL" if errors else "PASS","episodes":results,"errors":errors}
    for e in errors: print(e,file=sys.stderr)
    if a.report:
        try:
            a.report.parent.mkdir(parents=True,exist_ok=True)
            a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        except OSError as e:
            print(e,file=sys.stderr)
            return 1
    return int(bool(errors))

if __name__=="__main__":
    sys.exit(main())
