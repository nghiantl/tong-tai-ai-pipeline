# Phase 4.E.1–4.E.3 — I2V planning and geometric mock UAT
This is NOT neural image-to-video inference. No film image, prompt or weights can be submitted to the renderer. All 94 real I2V tasks stay blocked, all 460 production shots remain unauthorized. No download, paid service, automatic technique conversion, Phase 4.E.4 or Phase 4.F.
## Feasibility
model-registry.json records candidate sources and screening decisions. FP16 parameter bytes are parameters times two, not download size or total inference memory. Full footprint, peak RAM/VRAM, exact pinned revisions and service quotes are unknown; no real model selected. Prior Phase4B restricted LTX v0.9 decision remains binding. Newer versions require their own rights and hardware audit. Owner i7-6700HQ, ~32GiB RAM, Intel HD530 1GiB, AMD W5170M 2GiB, no CUDA. Mock CPU encode is not evidence of neural runtime feasibility. Future qualification requires exact weights/license/dependencies, compatible hardware, explicit owner approval and actual identity/motion QA.
## Local Windows UAT
From repository root, PowerShell:
```powershell
git fetch origin
git switch feat/phase-4e-image-to-video
git pull --ff-only origin feat/phase-4e-image-to-video
git rev-parse HEAD
py -3.11 -m unittest discover -s tests -p test_i2v_mock.py -v
Get-PSDrive C,D | Select-Object Name,@{Name="FreeGB";Expression={[math]::Round($_.Free / 1GB,2)}}
py -3.11 production/Phase-4.E/render_mock.py --out D:\Phase4E-UAT
$run = Get-ChildItem D:\Phase4E-UAT -Directory -Filter 'run-*' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
py -3.11 production/Phase-4.E/verify_mock.py --report (Join-Path $run.FullName 'mock-report.json')
```
Stop on any nonzero exit. Expect 18 unit tests, C>=3GiB (5 recommended), D>=30GiB, 6 clips, 500 frames, 18 sample checks, errors 0, neural false, render_authorized false. Clips short 25, baseline 75, reverse 75, vertical 75, long 175, hold 75; 1080x1920, 25fps, H264 silent. Only libx264 baseline required; QSV/AMF optional unqualified. CI generates the protected manifest and checks 94 blocked plans separately; local UAT does not need film assets or final WAV for synthetic runtime.
After baseline validator PASS:
```powershell
py -3.11 production/Phase-4.E/render_mock.py --out D:\Phase4E-UAT --cache-from $run.FullName
$cached = Get-ChildItem D:\Phase4E-UAT -Directory -Filter 'run-*' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
py -3.11 production/Phase-4.E/verify_mock.py --report (Join-Path $cached.FullName 'mock-report.json')
(Get-Content (Join-Path $cached.FullName 'mock-report.json') -Raw | ConvertFrom-Json).results | Select-Object filename,status,cache_hit,elapsed_seconds
explorer.exe $run.FullName
```
Expect 6/6 hits, validator errors 0. Visual QA: VQ01 short plays 1s; VQ02 baseline right; VQ03 reverse left; VQ04 vertical down; VQ05 long plays 7s; VQ06 hold stationary; VQ07 stable red square geometry; VQ08 no unexpected flicker; VQ09 no clipping; VQ10 all six play. This is not character or AI quality QA.
Recovery uses --restart-from a prior incomplete run directory under same output root, restarts all six without cache reuse, preserves prior files. Completed failed runs require new run; corrupt checkpoints skipped. Do not intentionally exhaust disk. Unit tests simulate recovery.
Evidence ZIP (reports/checkpoints/MP4 only, no temp logs):
```powershell
$stamp = Get-Date -Format yyyyMMdd-HHmmss
$evidence = "D:\Phase4E-UAT\Evidence-$stamp"
New-Item -ItemType Directory -Path "$evidence\baseline","$evidence\cached" -Force
foreach ($file in (Get-ChildItem $run.FullName -File)) { if ($file.Extension -in ".json",".mp4") { Copy-Item $file.FullName "$evidence\baseline" } }
foreach ($file in (Get-ChildItem $cached.FullName -File)) { if ($file.Extension -in ".json",".mp4") { Copy-Item $file.FullName "$evidence\cached" } }
git rev-parse HEAD | Out-File "$evidence\commit.txt"
$zip = "D:\Phase4E-UAT\UAT-$stamp.zip"
Compress-Archive -Path "$evidence\*" -DestinationPath $zip
Write-Host $zip
```
## Limitations
FFmpeg synthetic geometric animation only, not actual I2V inference or image-conditioned generation. Seed selects geometry, not neural RNG. Three sampled frames per clip, not full temporal perceptual QA. Resource sampling may miss activity, no VRAM measurement. Renderer uses Phase4A disk polling and timeout; independent verifier checks disk before subprocesses. No global concurrency lock; run sequentially. Offline flags not an OS network sandbox; fixed lavfi inputs, no network calls. License gate only identifies FFmpeg declaration/build flags, not complete rights audit. Model registry is screening, not a pinned or qualified model. Identity, hands, clothes, background, camera semantics and actual shot continuity remain future QA. No production authorization.
