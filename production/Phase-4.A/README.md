# Phase 4.A / 4.A.1 — Hardware qualification

Owner approved 3 GiB system minimum, 5 GiB recommendation, 30 GiB production minimum. Reported C 18.59 GiB and D 84.37 GiB. Recheck at runtime. The historic Phase 3.I policy stays locked. Windows output must resolve to D:. No automatic deletion of user data. Do not disable paging or manually delete Windows system folders. Review Storage settings categories before any cleanup.

## Local UAT (Windows PowerShell)
From the repo, preserve any local changes before switching branches:
```powershell
git status --short
git fetch origin
git switch feat/phase-4a-hardware-qualification
git pull --ff-only origin feat/phase-4a-hardware-qualification
git rev-parse HEAD
py -3.11 -m unittest discover -s tests -p test_hardware_qualification.py -v
$root = "D:\AI-Models\phase4a-qualification"
py -3.11 production/Phase-4.A/qualify.py --out $root
py -3.11 production/Phase-4.A/qualify.py --out $root --benchmark
```
Use the exact report path printed by the benchmark (not inventory). Set $report to that path.
```powershell
py -3.11 production/Phase-4.A/validate-qualification.py --report $report --media
Get-Content $report
```
For fresh decode verification ensure disk thresholds still met first. No user-data deletion. Optional GPU failure is acceptable if explicitly recorded; CPU both sizes must pass for profile proposal. Six 3-second synthetic tests, 25fps, AAC stereo 48kHz. Native Windows CPU time and observed peak working set are best effort; short tasks may finish before sampling. CPU percentage is expressed relative to one logical core, can exceed 100. VRAM not measured; requires explicit owner reservation. No new packages needed. No production authorization.

## Recovery
Unit tests simulate disk failure and timeout without actually filling disks. If a real benchmark is interrupted, preserve the run directory and wait until its FFmpeg process has exited. Run:
```powershell
py -3.11 production/Phase-4.A/qualify.py --out $root --benchmark --restart-from "D:\AI-Models\phase4a-qualification\run-REPLACE-WITH-INCOMPLETE-ID"
```
Recovery reads the latest valid incomplete checkpoint and starts all six tasks in a new directory; no reuse or deletion, no frame-level resume. Do not forcibly interrupt a real benchmark just to test disk exhaustion. For a completed blocked report, rerun normally after resolving the condition. A crash during report writing may leave truncated evidence.

## Evidence
Send inventory and benchmark qualification.json, validator terminal result, regression output, and git HEAD. Keep actual MP4 and checkpoint/log files locally; validator --media uses local files. CI tests are synthetic/fixture tests and not physical hardware qualification. 100 criteria in qa-checklist.json remain pending until evidence reviewed; QA-064 requires owner acknowledgement of unmeasured VRAM. Main push CI not visible via PR-only connector. Do not merge before owner acceptance.
