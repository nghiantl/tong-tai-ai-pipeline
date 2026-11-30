import json
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

def validate():
    bible = (ROOT / "bible/Phase-2/phase-2.txt").read_text(encoding="utf-8")
    story = (ROOT / "story/Phase-1/phase-1.txt").read_text(encoding="utf-8")
    assert json.loads((ROOT / "production/Phase-3.A/story-source-status.json").read_text(encoding="utf-8"))["production_lock"]
    d = json.loads((ROOT / "episodes/EP01/screenplay.json").read_text(encoding="utf-8"))
    assert d["episode"] == "EP01" and d["duration"] == 180 and len(d["scenes"]) == 18
    assert d["hook"]["start"] == 0 and 3 <= d["hook"]["end"] <= 5
    assert d["title"] in story
    md = (ROOT / "episodes/EP01/screenplay.md").read_text(encoding="utf-8")
    for i,s in enumerate(d["scenes"]):
        assert s["id"] == f"EP01-SC{i+1:02d}" and s["start"] == i*10 and s["end"] == (i+1)*10 and s["segment"] == i//3+1
        assert s["location"] in re.findall(r"LOC-\d{2}", bible)
        cast = {c["character"] for c in s["cast"]}
        for c in s["cast"]:
            section = bible.split(c["character"]+" – ",1)[1].split("\nCHAR-",1)[0].split("3. Location Bible",1)[0]
            assert c["wardrobe"] in section
        assert all(p in re.findall(r"PROP-\d{2}",bible) for p in s["props"])
        assert s["action"] and s["audio"] and s["id"] in md and s["action"] in md
        last = s["start"]
        for line in s["dialogue"]:
            assert line["speaker"] in cast and last <= line["start"] < line["end"] <= s["end"]
            assert len(line["text"].split()) <= 4.5*(line["end"]-line["start"])
            assert line["text"] in md
            last = line["end"]
    assert [s["dialogue"][0]["text"] for s in d["scenes"][-3:]] == ["Cô đang cần ba trăm triệu để cứu mẹ, đúng không?", "Anh điều tra tôi?", "Tôi có một đề nghị. Kết hôn với tôi."]
    assert d["scenes"][-1]["transition"] == "cut_black"
    print("EP01: 18/18 scenes, 180/180 seconds PASS")
if __name__ == "__main__":
    validate()
