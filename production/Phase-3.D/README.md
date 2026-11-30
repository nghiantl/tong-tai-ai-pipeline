# Phase 3.D — Shot List
Baseline: PR #9 merged at 0b60aa6d, UAT 100/100. All 198 scenes are input; 11 episode JSON outputs are generated deterministically, not checked into git. Run from repository root:
```sh
python production/Phase-3.D/build-shot-list.py --write
python production/Phase-3.D/validate-shot-list.py
```
CI runs both commands on Windows and Ubuntu and uploads shot-lists artifacts. Each scene maintains 10 seconds and original dialogue slots, including short slots; each shot has size, angle, camera motion, safe framing, blocking, eyeline, visible cast, mouth visibility and technique. Scene-level 79/69/50 allocation remains unchanged; shot-level counts are different. No render, no prompt or WAV creation.
Rules-based draft: camera/position choices are starting points, not a verified manual storyboard. Dialogue without lip-sync uses listener/insert/rear framing. Check physical action coverage, screen direction and 1-second cuts manually. WARN-06 indoor wedding MASTER, EP07-SC08 phone voice, EP08-SC18 lawyer text and EP11-SC18 175–180s tribute remain mandatory. Actual WAV timing, title readability and rendering feasibility remain deferred. No extra characters or props are authorized.
## UAT
1. Generate all 11 JSON files; 198 scenes / 1980 seconds.
2. Confirm shot IDs and gapless timeline; original dialogue preserved and each line assigned once.
3. Inspect opening, ending, scene transitions and emotional framing for each episode.
4. Verify lip-sync only for visible speakers; other dialogue mouths hidden/not speaking.
5. Review physical action, props, character blocking and screen direction, particularly EP01 coffee, EP04–05 hand continuity, EP06 montage, EP07 phone, EP08 quote, EP10–11 proposal, indoor wedding and ending tribute.
6. Verify 9:16 / 1080x1920, subtitle safe margins, original scene hybrid allocation.
7. Confirm both CI jobs pass and previous phases remain protected. No merge without owner approval.
