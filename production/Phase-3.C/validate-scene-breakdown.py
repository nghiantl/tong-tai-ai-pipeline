"""Validate Phase 3.C against locked screenplays; standard library only."""
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
MODES = {"image_to_video": 79, "lip_sync": 69, "motion_2_5d": 50}
FIELDS = ("id", "start", "end", "segment", "location", "cast", "props", "action", "dialogue", "audio", "transition")

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def validate():
    errors, records = [], []
    def check(ok, message):
        if not ok:
            errors.append(message)
    for n in range(1, 12):
        ep = f"EP{n:02d}"
        source = f"episodes/{ep}/screenplay.json"
        try:
            original = load(ROOT / source)
            breakdown = load(HERE / ep / "scene-breakdown.json")
            check(breakdown["episode"] == ep and breakdown["title"] == original["title"], ep + ": metadata")
            check(len(breakdown["scenes"]) == len(original["scenes"]) == 18, ep + ": count")
            for s, r in zip(original["scenes"], breakdown["scenes"]):
                sid = s["id"]
                records.append(r)
                for key in FIELDS:
                    check(r[key] == s[key], f"{sid}: changed {key}")
                check(r["source"] == source and r["episode"] == ep, sid + ": source")
                expected = [c for c in s["cast"] if not (sid == "EP07-SC08" and c["character"] == "CHAR-01")]
                check(r["visual_cast"] == expected, sid + ": visual cast")
                for key in ("emotion", "lighting", "render_reason"):
                    check(isinstance(r[key], str) and bool(r[key].strip()), f"{sid}: empty {key}")
                check(r["render_mode"] in MODES, sid + ": mode")
                check(r["render_mode"] != "lip_sync" or bool(s["dialogue"]), sid + ": lip sync without dialogue")
                for key in ("entry", "exit", "note"):
                    check(bool(r["continuity"][key].strip()), f"{sid}: continuity {key}")
                speech = r["speech"]
                check(speech["estimated_seconds"] == sum(l["end"] - l["start"] for l in s["dialogue"]), sid + ": speech duration")
                rate = round(max((len(l["text"].split()) / (l["end"] - l["start"]) for l in s["dialogue"]), default=0), 2)
                check(abs(speech["max_words_per_second"] - rate) < 0.011, sid + ": speech rate")
                check(speech["requires_wav_check"] is bool(s["dialogue"]), sid + ": WAV check")
                check(r["production_status"] == "planned" and r["asset_status"] == "reference_selection_pending_phase_3e", sid + ": premature production status")
        except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
            errors.append(f"{ep}: {exc}")
    check(len(records) == 198, "total scene count")
    check(len({r["id"] for r in records}) == 198, "duplicate scene IDs")
    check(sum(r["end"] - r["start"] for r in records) == 1980, "total duration")
    check(Counter(r["render_mode"] for r in records) == MODES, "hybrid budget")
    for i, r in enumerate(records):
        check(r["continuity"]["previous"] == (records[i-1]["id"] if i else None), r["id"] + ": previous")
        check(r["continuity"]["next"] == (records[i+1]["id"] if i+1 < len(records) else None), r["id"] + ": next")
    return errors

if __name__ == "__main__":
    errors = validate()
    for error in errors:
        print(error)
    if not errors:
        print("Phase 3.C: 198 scenes / 1980 seconds; 79/69/50 hybrid plan PASS")
    raise SystemExit(bool(errors))
