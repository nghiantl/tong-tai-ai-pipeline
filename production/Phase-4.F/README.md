# Phase 4.F.1–4.F.3 — Lip-sync planning and synthetic tone/mouth UAT
Not AI lip-sync. No model, film image, final dialogue or phoneme generation enters mock renderer. All 460 production shots remain blocked. Prior Phase4B license screening preserved: public Wav2Lip rejected, SadTalker deferred, MuseTalk blocked hardware/rights. No selected model, pinned weights, actual peak RAM/VRAM, full download footprint or service quote. No paid service or download authorized.
## Local UAT (Windows PowerShell from repository root)
```powershell
git fetch origin
git switch feat/phase-4f-lipsync
git pull --ff-only origin feat/phase-4f-lipsync
git rev-parse HEAD
py -3.11 -m unittest discover -s tests -p test_lip_mock.py -v
Get-PSDrive C,D | Select-Object Name,@{Name="FreeGB";Expression={[math]::Round($_.Free / 1GB,2)}}
```
Expect 21 tests OK, C>=3GiB (5 recommended), D>=30GiB. Stop on error.
### Measured-local read-only audio audit
Use original Phase3H workspace with original WAVs, selections and final-audio subfolder. Existing Phase3I measured manifest must be present; substitute its actual path for the example below (do not use synthetic CI manifest).
```powershell
py -3.11 production/Phase-4.F/lip_plan.py --manifest phase3i-local/shot-production-manifest.json --final-audio phase3h-local/final-audio
```
This invokes Phase3H final audio audit first, then checks all 169 actual WAV hashes and 70 lip timing links; expect actual_wav_hashes_checked=169, plans=70, render_ready=0. If source/generated manifest files are absent, regenerate via locked Phase3D/E/F and Phase3I documented commands; no TTS rerun. Synthetic CI separately validates 169 metadata links with null hashes, not actual WAV bytes.
### Mock baseline
```powershell
py -3.11 production/Phase-4.F/render_lip.py --out D:\Phase4F-UAT
$run = Get-ChildItem D:\Phase4F-UAT -Directory -Filter 'run-*' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
py -3.11 production/Phase-4.F/verify_lip.py --report (Join-Path $run.FullName 'lip-report.json')
```
Expect six clips, 400 frames, 180 active, 220 silent, 0 AV mismatches, errors 0, neural false, render_authorized false. 1080x1920, 25fps, H264/AAC mono 24kHz. Six fixtures: short 25 frames, preroll 75, postroll 100, pause 100, edge 50, silence 50. Open mouth on specified tone windows, closed otherwise. Tone 400Hz; lower playback volume before listening.
### Cache
```powershell
py -3.11 production/Phase-4.F/render_lip.py --out D:\Phase4F-UAT --cache-from $run.FullName
$cached = Get-ChildItem D:\Phase4F-UAT -Directory -Filter 'run-*' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
py -3.11 production/Phase-4.F/verify_lip.py --report (Join-Path $cached.FullName 'lip-report.json')
(Get-Content (Join-Path $cached.FullName 'lip-report.json') -Raw | ConvertFrom-Json).results | Select-Object filename,status,cache_hit,elapsed_seconds
explorer.exe $run.FullName
```
Expect 6/6 hits and identical validation counts. Visual/listening QA VQ01 short 1s; VQ02 delayed onset preroll; VQ03 early end postroll; VQ04 pause closes mouth; VQ05 edge active throughout; VQ06 silence closed throughout; VQ07 stable geometric indicator; VQ08 no obvious playback desync; VQ09 no unexpected tone in silent intervals; VQ10 all six play normally. This is not Vietnamese pronunciation QA.
### Archive evidence
```powershell
$stamp = Get-Date -Format yyyyMMdd-HHmmss
$evidence = "D:\Phase4F-UAT\Evidence-$stamp"
New-Item -ItemType Directory -Path "$evidence\baseline","$evidence\cached" -Force
foreach ($file in (Get-ChildItem $run.FullName -File)) { if ($file.Extension -in ".json",".mp4",".wav") { Copy-Item $file.FullName "$evidence\baseline" } }
foreach ($file in (Get-ChildItem $cached.FullName -File)) { if ($file.Extension -in ".json",".mp4",".wav") { Copy-Item $file.FullName "$evidence\cached" } }
git rev-parse HEAD | Out-File "$evidence\commit.txt"
$zip = "D:\Phase4F-UAT\UAT-$stamp.zip"
Compress-Archive -Path "$evidence\*" -DestinationPath $zip
Write-Host $zip
```
Send terminal output including measured-local audit, both validators, cache and visual/listening results, and ZIP. No actual dialogue files in archive.
## Reservations
Synthetic tone timing is not phoneme/viseme alignment; Phase3H activity is 10ms energy estimate. Validator checks every decoded frame's mouth crop and central 20ms of each 40ms audio window (AAC boundary leakage allowance); not sub-frame sync or all-pixel perceptual QA. No real face, identity, Vietnamese articulation, neural model qualification. QSV/AMF options untested; CPU/RAM sampled, no VRAM. Recovery simulated, restart all from incomplete checkpoint, no frame resume, no global lock; disk polling in runner, verifier checks before subprocesses. No intentional disk exhaustion. Offline flags not OS sandbox. FFmpeg declaration gate not complete rights audit. No Phase4F.4, 4G, 4E.4 or production render.
