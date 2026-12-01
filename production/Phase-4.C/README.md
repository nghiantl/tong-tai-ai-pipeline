# Phase 4.C — Synthetic Motion 2.5D
Scope: MT-01–22, synthetic-only. No film input, no model download, no automatic merge. Phase 4.B production gates remain closed. Python 3.11 stdlib and existing FFmpeg/FFprobe. OpenCV fallback remains a candidate, not implemented.
## Local Windows UAT
Run from repository root. Ensure C >=3 GiB (5 recommended), D >=30 GiB. Use dedicated external D directory, not inside checkout. Run sequentially. Do not delete previous runs.
```powershell
git fetch origin
git switch feat/phase-4c-motion-pipeline
git pull --ff-only origin feat/phase-4c-motion-pipeline
git rev-parse HEAD
py -3.11 -m unittest discover -s tests -p test_motion_pipeline.py -v
py -3.11 production/Phase-4.C/render_motion.py --out D:\Phase4C-UAT
$run = Get-ChildItem D:\Phase4C-UAT -Directory -Filter 'run-*' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
py -3.11 production/Phase-4.C/verify_motion.py --report (Join-Path $run.FullName 'motion-report.json')
py -3.11 production/Phase-4.C/render_motion.py --out D:\Phase4C-UAT --cache-from $run.FullName
$cached = Get-ChildItem D:\Phase4C-UAT -Directory -Filter 'run-*' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
py -3.11 production/Phase-4.C/verify_motion.py --report (Join-Path $cached.FullName 'motion-report.json')
(Get-Content (Join-Path $cached.FullName 'motion-report.json') -Raw | ConvertFrom-Json).results | Select-Object status,cache_hit,filename
```
Stop on any nonzero exit. Check report path corresponds to the intended run, six clips, 550 frames, 22 seconds, zero errors, six cache hits. View six baseline MP4s: zoom in/out, pan, tilt, parallax (red 48px and blue 24px on fixed grid), hold. Confirm no clipping, artifacts or visible jerk; samples do not prove continuous smoothness. Optional explicit QSV/AMF run only after baseline succeeds, not required for baseline acceptance. 
Recovery: unit test simulates incomplete/corrupt checkpoint; actual interruption optional, do not fill disk. To restart a genuinely interrupted run without final report use --restart-from <run-directory> with same --out. New run restarts all six, no frame resume or reuse. Completed failed run: new normal run. No automatic deletion.
CI tests configuration, synthetic manifest planning and mocked recovery/cache; actual FFmpeg runtime and local hardware are separate UAT evidence. Report SHA256 and actual media checks do not grant production rights. Independent validator checks disk before each process but not continuously during that process. Renderer uses Phase 4.A guard polling. Resource observations incomplete, no VRAM measurement. Synthetic chroma-key planes do not establish real-image masks or disocclusion quality. No full dependency/weights license clearance. No concurrent runs.
## Evidence
Return terminal output, baseline and cache motion-report.json, independent validator results, exact git commit, and visual review of six clips. Keep all 460 production tasks blocked. Checklist is pending evidence until owner approval and CI completion.
