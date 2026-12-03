# Phase 4.I — Production Blocker Resolution & Pilot Readiness

Research and planning only, BR-01–55. Baseline PR23 merge 3a002b76a21f7efda67f00b39c18826fa6b4bb8d. No model downloads, images, videos, paid services, production unlock, technique changes, Phase4.E.4, Phase4.F.4 or Phase5. All 460 tasks remain blocked.

## Design
- 4.I.1: reuse Phase4G inventory gates, validate all 204 actual reference hashes and 169 approved WAV hashes in measured mode (including Phase3H approved-audio verifier); emit blocker and dependency reports.
- 4.I.2: 459 image requirements (295 motion,94 I2V,70 lip), reference identities, costume/character data, prop and prompt hash, previous shot, 9:16; 12 distinct qualification samples, four per route, include eight pilot shots. No approved new images. Reference reuse only after composition/identity/costume/location checks; CPU SD1.5 img2img/inpaint with optional separately qualified IP-Adapter/ControlNet; manual composite where suitable; external image service only with explicit owner approval and rights/privacy review. Two candidates per shot is an estimate, not a requirement. Final 1080x1920, source draft 432x768 or576x1024. No automatic identity guarantee from seed.
- 4.I.3: LTX 2B v0.9.8 distilled CPU feasibility research priority, no verified CPU runtime or exact revision rights; reject restricted v0.9. Wan/FramePack hardware blockers remain. No silent motion/mock substitute.
- 4.I.4: SadTalker CPU portrait candidate, not equivalent to all video lip-sync tasks; exact checkpoints/face dependency rights unresolved. Wav2Lip public rejected. MuseTalk deferred; LivePortrait auxiliary only. 12 proposed nonfilm samples, Vietnamese visible viseme annotation, proposed 80ms tolerance only with reliable measurement. No face enhancer until cleared.
- 4.I.5: Noto Serif existing 80 glyph coverage, missing heart base; retain full locked text and variation sequence; research separately licensed Noto Emoji image overlay. Exact asset, license and readability still need separate qualification.
- 4.I.6: EP01 SC01–03, 0–30s; 8 shots, 3 motion/3 I2V/2 lip, three original dialogue lines, 750 frames. Source-driven exact validation, not generated video.
- 4.I.7: deny-by-default planning only. No switch to authorize execution. Separate explicit owner approval for any later experiment; Phase4E4/F4 and Phase5 remain separate. Pilot release needs eight approved images, actual qualified renderers, audio and continuity QA, measured resource budget and owner authorization.

Research registry records source URLs and unresolved exact revisions/rights; no download sizes, runtime benchmarks or commercial clearance are invented. Qualification protocols give future experiment criteria; no test inference authorized by this phase. Prior observations C10.28/D81.56 GiB are not current disk readings. Proposed ceilings are not model measurements. See QA checklist and requirements mapping.

## Local UAT (Windows PowerShell, Python 3.11)
Run from repository root after CI passes. Do not install model packages. Existing approved local manifest and final-audio folders required.

```powershell
git fetch origin
git switch feat/phase-4i-blocker-resolution
git pull --ff-only origin feat/phase-4i-blocker-resolution
git rev-parse HEAD
py -3.11 -m unittest discover -s tests -p test_blocker_resolution.py -v
Get-PSDrive C,D | Select Name,@{N='FreeGiB';E={[math]::Round($_.Free/1GB,2)}}
```
If phase4i-local exists, archive or rename it, never delete locked source data. Use UTF8 explicitly when reading JSON.
```powershell
py -3.11 production/Phase-4.I/blocker_plan.py --manifest phase3i-local/shot-production-manifest.json --queue phase3i-local/production-task-queue.json --audio phase3h-local/final-audio --out phase4i-local
if ($LASTEXITCODE -ne 0) { throw "Planning failed" }
py -3.11 production/Phase-4.I/validate_blocker_plan.py --manifest phase3i-local/shot-production-manifest.json --queue phase3i-local/production-task-queue.json --audio phase3h-local/final-audio --out phase4i-local
if ($LASTEXITCODE -ne 0) { throw "Independent audit failed" }
$r = Get-Content phase4i-local/readiness-report.json -Raw -Encoding UTF8 | ConvertFrom-Json
$r | ConvertTo-Json -Depth 6
$p = Get-Content phase4i-local/pilot-manifest.json -Raw -Encoding UTF8 | ConvertFrom-Json
$p.shots | Select shot_id,technique,start,end,frames
$s = Get-Content phase4i-local/image-qualification-plan.json -Raw -Encoding UTF8 | ConvertFrom-Json
$s.samples | Select shot_id,technique
```
Expected errors0, reports10, assets204, shots460, visual_shots459, audio_links169, actual_wav_hashes_checked169, pilot_frames750, sample_shots12, blocked460, render_ready0, render_authorized false. Fixture CI checks audio links only, actual_wav_hashes_checked0. Owner must review all 30 UAT criteria in qa-checklist.json; research criteria do not prove inference performance.

## Evidence ZIP
```powershell
$stamp = Get-Date -Format yyyyMMdd-HHmmss
$zip = "D:\Phase4I-UAT-$stamp.zip"
Compress-Archive -Path "phase4i-local\*.json" -DestinationPath $zip
Get-FileHash $zip -Algorithm SHA256
Write-Host $zip
```
Send terminal results, commit, ZIP and 30 UAT results. ZIP contains planning JSON only; no images, WAV, weights or fonts. Reports include locked dialogue text and project metadata; do not publish publicly.

## Boundaries
Independent validator does not generate reports. It compares report rows and hashes with the supplied locked-source manifest, queue, registry and media bytes; trust in the manifest's provenance also depends on the inherited Phase3I verifier and owner-approved Phase3H audio. Existing CI independently validates upstream source-derived manifests. No model downloads, hardware benchmarking, face generation, emoji rendering, live inference, or complete commercial clearance during this phase. No production ETA. Research source URLs are not immutable revision pins. Actual deployment feasibility remains unresolved.
