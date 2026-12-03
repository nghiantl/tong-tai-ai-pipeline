# Phase 4.H — Final qualification (synthetic only)

FQ-01–40 / Phase 4.H.1–4.H.4. Reuse the exact locked Phase 4.C–4.F CLI suites and their independent validators, sequentially, using Phase 4.G state transitions and safety primitives. Four suites produce 24 fixtures; eight selected shots become four lossless intermediate scenes (250,150,225,125 frames) and a final 750-frame/30s H264 AAC MP4. The synthetic 400Hz tone track and quiet 200Hz calibration track are summed without clipping. No actual film inputs or AI inference, no model or font downloads, no paid service, no technique changes. All 460 production tasks remain blocked.

## Local UAT (Windows, existing Python 3.11, FFmpeg 9.0.2, previously approved Noto font)
Run from repo root. Do not continue if a command fails. C >=3 GiB (5 recommended), D >=30 GiB.
```powershell
git fetch origin
git switch feat/phase-4h-final-qualification
git pull --ff-only origin feat/phase-4h-final-qualification
git rev-parse HEAD
py -3.11 -m unittest discover -s tests -p test_final_qualification.py -v
Get-PSDrive C,D | Select Name,@{N='FreeGiB';E={[math]::Round($_.Free/1GB,2)}}
ffmpeg -version
ffprobe -version
```
Expected 34 local tests. Use existing font and license from Phase 4.D:
```powershell
$font = "D:\Download\NotoSerif-v2.015\NotoSerif\hinted\ttf\NotoSerif-Regular.ttf"
$ofl = "D:\Download\NotoSerif-v2.015\OFL.txt"
$source = "https://github.com/notofonts/latin-greek-cyrillic/releases"
Test-Path $font
Test-Path $ofl
py -3.11 production/Phase-4.D/font_gate.py --font $font --license $ofl --source $source
```
Both paths must exist. Expected synthetic Vietnamese glyph coverage; missing U+2764 or U+FE0F may be reported. U+FE0F is a variation selector, not a standalone glyph requirement. No new font/model download. Emoji readiness is a blocker report, NOT actual emoji rendering qualification, and the exact production heart remains locked.

## Production readiness (read-only)
```powershell
py -3.11 production/Phase-4.H/qualification.py --manifest phase3i-local/shot-production-manifest.json --queue phase3i-local/production-task-queue.json
```
Expected measured_local, 460 blocked, 0 ready, false authorization, 11 episodes, 198 scenes, 169 audio links, 1980s, synthetic_sequence_frames=750, four synthetic scenes. Earlier Phase3I validation supplies actual asset/audio integrity; this stage checks manifest and queue consistency, not a new file byte audit.

## Baseline runtime and independent QA
```powershell
$root = "D:\Phase4H-UAT"
$b = py -3.11 production/Phase-4.H/run_qualification.py --out $root --font $font --license $ofl --source $source
if ($LASTEXITCODE -ne 0) { $b; throw "Baseline failed; inspect qualification-report.json" }
$b
$run = ($b | ConvertFrom-Json).report
py -3.11 production/Phase-4.H/verify_final.py --report $run
if ($LASTEXITCODE -ne 0) { throw "Independent baseline QA failed" }
$r = Get-Content $run -Raw | ConvertFrom-Json
$r.routes | Select route,state,attempts,cache_hits
$r.final_qa | ConvertTo-Json -Depth 8
$r.emoji
```
Expected status synthetic_pass_pending_owner_review, four routes completed, 24 source clips, eight selected shots, four scenes, 750 frames, 30s, 720000 samples, PCM/AAC 115 active and 635 silent frames, zero errors, false authorization. Exact mix source reconstruction and reduced RGB frame MAE <=5.0. Source suites independently verify their fixtures. The final reduced-image comparison is not full-resolution visual identity or phoneme QA.

## Cache runtime
```powershell
$c = py -3.11 production/Phase-4.H/run_qualification.py --out $root --font $font --license $ofl --source $source --cache-from (Split-Path $run)
if ($LASTEXITCODE -ne 0) { $c; throw "Cache failed" }
$c
$cached = ($c | ConvertFrom-Json).report
py -3.11 production/Phase-4.H/verify_final.py --report $cached
if ($LASTEXITCODE -ne 0) { throw "Independent cache QA failed" }
$cr = Get-Content $cached -Raw | ConvertFrom-Json
$cr.routes | Select route,state,attempts,cache_hits
```
Expected 24 eligible source cache hits, independent QA as baseline. Scene/final files are freshly assembled, not cached. Same fingerprint required. Runtime cache may be slower due to revalidation; no promised speedup.

## Visual/listening QA
Open both synthetic-30s.mp4 outputs. VQ01 motion hold/pan 0–10s; VQ02 mock right/reverse 10–16s; VQ03 lip preroll 16–19s; VQ04 postroll 19–23s; VQ05 edge 23–25s; VQ06 Vietnamese static text 25–30s; VQ07 hard cuts at 9,10,13,16,19,23,25s; VQ08 audible tone only at 16.8–18.2,19.2–20.4,23–25s; VQ09 no clipping, black gaps or playback errors; VQ10 cache sequence matches baseline visually. Use low volume. Heart emoji is NOT shown; report its unresolved blocker rather than claim qualification.
```powershell
explorer.exe (Split-Path $run)
```
## Evidence ZIP
Include integration reports, source suites used by both runs (all JSON, MP4, WAV, TXT except font/license copies), checkpoint snapshots and final videos/audio. No font files or film assets. Preserve relative route folder structure for audit. Reports contain original absolute local paths; ZIP is evidence, not a portable runnable cache.
```powershell
$stamp = Get-Date -Format yyyyMMdd-HHmmss
$evidence = Join-Path $root "Evidence-$stamp"
New-Item -ItemType Directory -Path $evidence -Force | Out-Null
foreach ($report in @($run,$cached)) {
    $d = Get-Content $report -Raw | ConvertFrom-Json
    foreach ($dir in @((Split-Path $report)) + @($d.routes | ForEach-Object { Split-Path $_.report })) {
        $rel = $dir.Substring($root.Length).TrimStart('\')
        $dest = Join-Path $evidence $rel
        New-Item -ItemType Directory -Path $dest -Force | Out-Null
        Get-ChildItem $dir -File | Where-Object { $_.Extension -in '.json','.mp4','.wav','.log','.txt' -and $_.Name -ne 'OFL.txt' } | Copy-Item -Destination $dest
    }
}
git rev-parse HEAD | Out-File (Join-Path $evidence 'commit.txt')
$zip = Join-Path $root "UAT-$stamp.zip"
Compress-Archive -Path "$evidence\*" -DestinationPath $zip
Get-FileHash $zip -Algorithm SHA256
```
Send terminal output, both validators, visual QA and archive. Check free disk before packaging.

## UAT 24 checks
01 branch/head; 02 regression; 03 disk; 04 font gate; 05 production inventory; 06 blocker registry; 07 baseline status; 08 four routes; 09 24 source fixtures; 10 eight shots; 11 four scenes; 12 final video format; 13 750 frames; 14 30s; 15 PCM samples; 16 mixer headroom; 17 activity windows; 18 independent baseline QA; 19 cache hits; 20 independent cached QA; 21 recovery/disk simulated tests; 22 Visual QA; 23 ZIP integrity; 24 CI both OS. All 150 QA criteria require evidence; do not mark untested items PASS.

## Boundaries and limitations
Renderer suite timeout 1800s, scene/final encoder timeout 300s, up to three route attempts. Existing source suite subprocess guards retained. Process tree termination best effort (Windows taskkill /T /F or POSIX process group); not a sandbox or guaranteed cleanup. Sequential per run, no global lock, sampled parent-process CPU/RAM may miss descendant resource use; no VRAM. Exclusive fsynced checkpoints, not atomic. Interrupted run with no final report: --restart-from <run directory> restarts all; no partial reuse. Controlled failed report requires new baseline. Do not deliberately exhaust disk or kill processes. Regression/CI no runtime dependencies newly downloaded. No 4.E.4, 4.F.4 or Phase 5. No production unlock even after synthetic success.
