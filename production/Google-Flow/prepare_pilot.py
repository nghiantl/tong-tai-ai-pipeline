"""Build a local Flow production pack, with no network calls or paid generation."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def budget_ok(pilot_spent, month_spent, balance, next_cost):
    values = (pilot_spent, month_spent, balance, next_cost)
    require(all(type(v) is int and v >= 0 for v in values), "Use nonnegative integer credits")
    require(month_spent >= pilot_spent, "Monthly spend must include current-month pilot spend")
    return next_cost <= min(120 - pilot_spent, 1000 - month_spent, balance)

def validate(plan, root, reference_dir=None):
    registry = read_json(root / plan["registry"])
    require(len(registry) == plan["registry_count"] == 204, "Registry count mismatch")
    indexed = {r["id"]: r for r in registry}
    require(len(indexed) == 204, "Registry duplicate")
    require(len(plan["reference_assets"]) == 5, "Expected five reference images")
    require(sum(r["upload"] for r in plan["reference_assets"]) == 3, "Expected three upload ingredients")
    require(len({r["file"] for r in plan["reference_assets"]}) == 5, "Duplicate references")
    sources = {}
    for ref in plan["reference_assets"]:
        locked = indexed[ref["id"]]
        require(all(locked[k] == ref[k] for k in ("path", "sha256")), "Reference metadata drift")
        file = (reference_dir / ref["file"]) if reference_dir else (root / ref["path"])
        require(hashlib.sha256(file.read_bytes()).hexdigest() == ref["sha256"], "Reference bytes mismatch: " + ref["file"])
        sources[ref["file"]] = file
    scenes = {s["id"]: s for s in read_json(root / plan["source"])["scenes"]}
    require([s["source_scene"] for s in plan["shots"]] == [f"EP01-SC0{i}" for i in range(6, 10)], "Scene order")
    require([s["id"] for s in plan["shots"]] == [f"P02-S0{i}" for i in range(1, 5)], "Shot order")
    for shot in plan["shots"]:
        scene = scenes[shot["source_scene"]]
        line = scene["dialogue"][0]
        require(shot["speaker"] == line["speaker"] and shot["dialogue"] == line["text"], "Locked dialogue drift")
        require(shot["source_range"] == [scene["start"], scene["end"]], "Timeline drift")
        require(shot["source_dialogue_range"] == [line["start"], line["end"]], "Dialogue timing drift")
        require(shot["action"] == scene["action"], "Action drift")
        require(0 < shot["target_edit_seconds"] <= shot["generate_seconds"] == 8, "Shot duration")
    total = sum(s["target_edit_seconds"] for s in plan["shots"])
    require(20 <= total == plan["target_seconds"] <= 30, "Pilot duration")
    policy = plan["policy"]
    require((policy["pilot_cap"], policy["monthly_cap"], policy["topup"], policy["outputs"]) == (120, 1000, False, 1), "Budget policy drift")
    require(policy["example_max"] == 4*10 + 3*10 + 2*24 <= 120, "Example budget")
    return sources

def prompt(shot):
    return "\n\n".join([
        "Create one continuous 8-second cinematic live-action vertical 9:16 shot, realistic Vietnamese drama, 720p. Do not make a slideshow or animate a still with zoom or pan. Use the attached reference images AN.png (An Nhien, identity, white blouse and beige trousers), MP.png (Minh Phong, identity, black suit, white shirt, dark tie), LOC.png (warm hotel reception, interior geometry and lighting). Match faces, hair, clothing, age and hotel consistently. Both actors are adults. Render realistic body motion, finger joints and clothing physics.",
        "FRAMING: " + shot["framing"],
        "PERFORMANCE: " + shot["performance"],
        "CONTINUITY: " + shot["continuity"],
        "SINGLE EXACT SPOKEN LINE IN VIETNAMESE: " + '"' + shot["dialogue"] + '"',
        "VOICE: " + shot["voice"] + (" The speaker's visible mouth must synchronize to every Vietnamese syllable." if shot["visible_speaker"] else " The woman speaks off-camera; the visible man's mouth stays closed."),
        "AUDIO: audible Vietnamese dialogue, subtle continuous hotel room tone, realistic clothing and tissue rustle where appropriate, no music, no other voices. Speak only the quoted Vietnamese line exactly once, no translation, no narration, no ad-lib, no subtitles or text overlays.",
        "AVOID: image morphing, jump cuts inside the shot, facial drift, extra hands/fingers, hand-object teleportation, robotic gestures, unnatural blinking, frozen bodies, camera orbit, snap zoom, scene or wardrobe change. Finish with a short natural reaction and no fade."
    ]) + "\n"

def build(plan, root, out, reference_dir=None):
    sources = validate(plan, root, reference_dir)
    out.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(out, "w", ZIP_DEFLATED) as z:
        z.write(HERE / "README.md", "BAT-DAU.md")
        z.write(HERE / "pilot-v2.json", "pilot-v2.json")
        for ref in plan["reference_assets"]:
            sub = "upload" if ref["upload"] else "identity-check-only"
            z.write(sources[ref["file"]], f"references/{sub}/{ref['file']}")
        for shot in plan["shots"]:
            z.writestr(f"prompts/{shot['id']}.txt", prompt(shot))
        z.writestr("attempt-log.csv", "shot,attempt,model,seconds,displayed_cost,charged_credits,pilot_total,month_total,status,clip,notes\n")
        z.writestr("edit-list.csv", "shot,target_seconds,actual_in,actual_out,approved_clip\n" + "".join(f"{s['id']},{s['target_edit_seconds']},,,\n" for s in plan["shots"]))
        z.writestr("reference-sha256.txt", "".join(f"{r['sha256']}  references/{'upload' if r['upload'] else 'identity-check-only'}/{r['file']}\n" for r in plan["reference_assets"]))
    return out

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--reference-dir", type=Path, help="Optional directory with the five named original PNGs")
    p.add_argument("--out", type=Path)
    p.add_argument("--budget", type=int, nargs=4, metavar=("PILOT_SPENT","MONTH_SPENT","BALANCE","NEXT_COST"))
    args = p.parse_args()
    if args.budget is not None:
        allowed = budget_ok(*args.budget)
        print("ALLOW" if allowed else "STOP")
        return 0 if allowed else 2
    if not args.out:
        p.error("--out required for packaging")
    print(build(read_json(HERE / "pilot-v2.json"), args.root, args.out, args.reference_dir))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
