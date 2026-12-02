# Phase 4.G — Production Execution Engine (synthetic only)

PE-01–30, Phase 4.G.1–4.G.4. Production inventory is read-only. All 460 tasks remain blocked; no actual film render is authorized. Four small independent FFmpeg fixtures test orchestration, not the approved 4.C–4.F renderer implementations or real AI. No actual film inputs enter the runtime. No model acquisition, new dependency installation, paid service, technique substitution, or automatic merge.

## Windows Local UAT

Run from the repository root using the existing Python 3.11 and FFmpeg/FFprobe installation. Do not continue after a command fails. Existing C>=3 GiB (5 recommended) and D>=30 GiB required.

```powershell
git fetch origin
git switch feat/phase-4g-execution-engine
git pull --ff-only origin feat/phase-4g-execution-engine
git rev-parse HEAD
py -3.11 -m unittest discover -s tests -p test_execution_engine.py -v
Get-PSDrive C,D | Select-Object Name,@{Name="FreeGiB";Expression={[math]::Round($_.Free / 1GB,2)}}
ffmpeg -version
ffprobe -version
```

Expect 28 tests. Use existing measured Phase 3.I manifest and queue; replace directory only if stored elsewhere. Planning checks the supplied documents' canonical row hashes, exact queue consistency, registry, timeline and coverage; it does not independently reopen 169 WAVs or 204 source images. The earlier Phase3I validator and audio audit remain the source of media integrity evidence.

```powershell
Test-Path phase3i-local/shot-production-manifest.json
Test-Path phase3i-local/production-task-queue.json
$plan = py -3.11 production/Phase-4.G/engine.py plan --manifest phase3i-local/shot-production-manifest.json --queue phase3i-local/production-task-queue.json
if ($LASTEXITCODE -ne 0) { throw "Plan failed" }
$p = $plan | ConvertFrom-Json
$p | Select-Object mode,source_mode,manifest_sha256,episodes,scenes,audio_lines,duration,blocked,render_ready,render_authorized,production_eta_seconds
$p.episode_reports | Format-Table
$p.techniques
```

Expected: measured_local, 460 blocked, 0 ready, 11 episodes, 198 scenes, 169 audio links, 1980s; each episode 180s. Counts 295/94/70/1. Production ETA null (not qualified). Selection example:
```powershell
$s = py -3.11 production/Phase-4.G/engine.py plan --manifest phase3i-local/shot-production-manifest.json --queue phase3i-local/production-task-queue.json --episode EP01 --technique lip_sync | ConvertFrom-Json
$s.selection
$s.selected_tasks | Format-Table task_id,technique,state,render_authorized
```

## Synthetic baseline, independent verification, cache
```powershell
py -3.11 production/Phase-4.G/engine.py run --out D:\Phase4G-UAT
if ($LASTEXITCODE -ne 0) { throw "Runtime failed" }
$run = Get-ChildItem D:\Phase4G-UAT -Directory -Filter 'run-*' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
py -3.11 production/Phase-4.G/verify_engine.py --report (Join-Path $run.FullName 'engine-report.json')
if ($LASTEXITCODE -ne 0) { throw "Verification failed" }
$r = Get-Content (Join-Path $run.FullName 'engine-report.json') -Raw | ConvertFrom-Json
$r.tasks | Select-Object @{N='task';E={$_.task.task_id}},state,attempts,cache_hit,bytes
py -3.11 production/Phase-4.G/engine.py run --out D:\Phase4G-UAT --cache-from $run.FullName
if ($LASTEXITCODE -ne 0) { throw "Cache run failed" }
$cached = Get-ChildItem D:\Phase4G-UAT -Directory -Filter 'run-*' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
py -3.11 production/Phase-4.G/verify_engine.py --report (Join-Path $cached.FullName 'engine-report.json')
if ($LASTEXITCODE -ne 0) { throw "Cache verification failed" }
```

Expected each run: six completed, one expected failed, one dependency blocked, 200 decoded frames, zero errors, production_tasks_executed=0, render_authorized=false. Baseline attempts: 1,1,1,1,2,3,0,1. Cache hits=5 (normal completed tasks only), attempts 0,0,0,0,2,3,0,0. SYN-RETRY deliberately repeats fault injection, so do not expect six cache hits. SYN-FAIL is expected; SYN-DEPENDENT must be blocked; SYN-TAIL continues. Progress 100% means all eight reached terminal state, not 100% success. ETA estimates synthetic terminal throughput only.

## Recovery and resource safety
Regression tests simulate low disk and corrupted/incomplete checkpoints. Do not intentionally fill disk or interrupt an active render. For an actually interrupted run with a readable incomplete checkpoint and no final engine-report.json, use:
```powershell
py -3.11 production/Phase-4.G/engine.py run --out D:\Phase4G-UAT --restart-from 'D:\Phase4G-UAT\run-REPLACE_WITH_INTERRUPTED_RUN'
```
Recovery starts all fixtures in a new directory; no partial render reuse. Completed runs cannot restart. Sequential per invocation, no global lock. Timeout 120 seconds per subprocess, not whole task. CPU/RAM samples may be unavailable; VRAM not measured. C/D floor checked before and during subprocesses, no intentional disk exhaustion. Checkpoints exclusive and fsynced, not atomic. No OS network sandbox; offline flags and fixed local-only command allowlist.

## Visual review and evidence
VQ01 horizontal motion; VQ02 vertical motion; VQ03 mouth opens during tone and closes otherwise (lower volume); VQ04 white layout bars stable; VQ05 retry output plays; VQ06 tail output plays; VQ07 six baseline clips decode; VQ08 five cached outputs byte-identical to baseline; VQ09 failed task no final MP4; VQ10 dependent no final MP4. Not real font, identity, phoneme or neural quality validation.

```powershell
explorer.exe $run.FullName
$stamp = Get-Date -Format yyyyMMdd-HHmmss
$evidence = "D:\Phase4G-UAT\Evidence-$stamp"
New-Item -ItemType Directory -Path "$evidence\baseline","$evidence\cached" -Force
foreach ($file in (Get-ChildItem $run.FullName -File)) { if ($file.Extension -in ".json",".mp4") { Copy-Item $file.FullName "$evidence\baseline" } }
foreach ($file in (Get-ChildItem $cached.FullName -File)) { if ($file.Extension -in ".json",".mp4") { Copy-Item $file.FullName "$evidence\cached" } }
git rev-parse HEAD | Out-File "$evidence\commit.txt"
$zip = "D:\Phase4G-UAT\UAT-$stamp.zip"
Compress-Archive -Path "$evidence\*" -DestinationPath $zip
Write-Host $zip
```
Send terminal output, both validator outputs, Visual QA results and ZIP. Archive excludes actual film assets and dialogue.

## UAT acceptance list
UAT01 branch/head; 02 regression; 03 disk; 04 measured inventory; 05 episode totals; 06 technique totals; 07 selection; 08 authorization; 09 baseline runtime; 10 six completed; 11 injected retry; 12 permanent failure; 13 dependent blocked; 14 tail isolated; 15 validator; 16 200 frames; 17 cache five hits; 18 cache revalidation; 19 recovery and disk simulation tests; 20 visual QA; 21 archive integrity; 22 final CI both OS. QA-001–120 remain pending evidence until reviewed. CI inventory/tests are not actual FFmpeg runtime evidence unless separately run. No Phase4E.4, 4F.4, 4H or production pilot.
