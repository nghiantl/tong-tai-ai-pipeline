"""Verify prompt coverage, locked references, dialogue, continuity and overlays."""
import importlib.util
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("builder",HERE/"build-prompt-packs.py")
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def main():
    rows=b.registry(); registered={r["id"]:r for r in rows}
    errors=[];counts=Counter();ids=set();duration=0
    def check(ok,msg):
        if not ok:errors.append(msg)
    prev=None
    for ep in b.EPISODES:
        d=b.load(HERE/ep/"prompt-pack.json")
        source=b.load(b.ROOT/"production/Phase-3.D"/ep/"shot-list.json")
        expected=b.build(ep,rows)
        check(d==expected,ep+": deterministic mismatch")
        flat=[(s,q) for s in source["scenes"] for q in s["shots"]]
        check(len(d["shots"])==len(flat),ep+": coverage")
        for p,(s,q) in zip(d["shots"],flat):
            sid=q["id"]
            check(p["shot_id"]==sid and sid not in ids,sid+": unique ID")
            ids.add(sid);counts[p["technique"]]+=1;duration+=p["end"]-p["start"]
            check((p["start"],p["end"],p["technique"])==(q["start"],q["end"],q["technique"]),sid+": timing/technique")
            check(p["dialogue"]==[s["dialogue"][i] for i in q["dialogue_indices"]],sid+": dialogue")
            check(p["lip_sync"]==q["lip_sync"],sid+": lip sync")
            check(p["prop_ids"]==s["props"],sid+": prop codes")
            check([r["character"] for r in p["characters"]]==q["visible_cast"],sid+": visible cast")
            check(p["continuity"]["previous_shot"]==prev,sid+": previous shot")
            prev=sid
            refs=[]
            for c in p["characters"]:
                wardrobe=next(x["wardrobe"] for x in s["visual_cast"] if x["character"]==c["character"])
                check(c["wardrobe_code"]==wardrobe,sid+": wardrobe code")
                check(c["identity"]["owner"]==c["character"] and c["identity"]["role"].lower()=="master",sid+": identity")
                check(c["wardrobe"]["owner"]==c["character"] and wardrobe.lower() in c["wardrobe"]["path"].lower(),sid+": wardrobe reference")
                for key,role in (("expression","expressions"),("angle","angles")):
                    if c[key]:check(c[key]["owner"]==c["character"] and c[key]["role"]==role,sid+": "+key)
                check(c["expression"]==b.emotion_ref(rows,c["character"],q["emotion"]),sid+": expression semantics")
                if c["expression"]:
                    ref=registered.get(c["expression"]["id"],{})
                    check("candidate" not in c["expression"]["path"].casefold() and "candidate" not in str(ref.get("warning") or "").casefold(),sid+": candidate expression")
                else:
                    check(c["character"]+": expression text only; MASTER identity prevails" in p["review_flags"],sid+": fallback flag")
                refs.extend(x for x in (c["identity"],c["wardrobe"],c["expression"],c["angle"]) if x)
            if p["location_reference"]:
                check(p["location_reference"]["owner"]==s["location"],sid+": location")
                refs.append(p["location_reference"])
            if p["location_detail_reference"]:
                check(p["location_detail_reference"]["owner"]==s["location"] and p["location_detail_reference"]["role"] in {"angles","variants"},sid+": location detail")
                refs.append(p["location_detail_reference"])
            for r in refs:
                check(r["id"] in registered and all(registered[r["id"]][k]==r[k] for k in r),sid+": registered reference")
                check((b.ROOT/r["path"]).is_file(),sid+": file exists")
            if q["technique"]=="text_overlay":
                check(p["image_prompt"] is None and not refs and p["overlay"]["start"]==175 and p["overlay"]["end"]==180,sid+": tribute")
            else:
                check(bool(p["image_prompt"] and p["negative_prompt"] and p["motion_instruction"] and p["location_reference"]),sid+": prompt fields")
            if s["scene_id"]=="EP07-SC08":check(all(c["character"]!="CHAR-01" for c in p["characters"]),sid+": phone-only")
            if s["scene_id"]=="EP08-SC18":check(p["overlay"]["text"]=="Cô Hạ, những tài sản này vốn thuộc về gia đình cô.",sid+": lawyer quote")
    check(len(ids)==460 and duration==1980,"series coverage")
    check(counts=={"lip_sync":70,"motion_2_5d":295,"image_to_video":94,"text_overlay":1},"technique counts")
    print({"shots":len(ids),"duration":duration,"techniques":dict(counts),"errors":errors})
    return bool(errors)
if __name__=="__main__":raise SystemExit(main())
