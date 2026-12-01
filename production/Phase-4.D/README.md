# Phase 4.D — Synthetic Text Overlay UAT
Scope: TX-01–22. No production rendering. Three metadata overlays remain blocked; only one is technique text_overlay. Six fixed synthetic Vietnamese clips, 5s/125 frames each, 30s/750 frames total. No model or font download performed by the scripts. No actual film text accepted by renderer.
## Font preparation
Use an existing authentic Noto Sans or Noto Serif single TTF/OTF (regular) and the OFL 1.1 license file from the SAME release. Candidate upstream: https://github.com/notofonts/latin-greek-cyrillic/releases . If absent, obtain a small official font release manually; no model, no cost. Do not substitute a random Windows font or unrelated OFL document. Keep original archive/version/source URL for owner review. The gate records owner-supplied provenance and hashes; it does not authenticate upstream signatures or prove shaping. Production heart/variation-selector coverage is separately reported; no silent deletion or replacement. The registry remains unapproved.
## Windows local UAT
From checkout root, PowerShell. Use exact paths to your actual font and license:
```powershell
git fetch origin
git switch feat/phase-4d-text-overlay
git pull --ff-only origin feat/phase-4d-text-overlay
git rev-parse HEAD
py -3.11 -m unittest discover -s tests -p test_text_overlay.py -v
Get-PSDrive C,D | Select-Object Name,@{Name="FreeGB";Expression={[math]::Round($_.Free / 1GB,2)}}
$font = Read-Host "Full path of Noto TTF/OTF"
$ofl = Read-Host "Full path of matching OFL license"
$source = Read-Host "Official notofonts GitHub release URL"
py -3.11 production/Phase-4.D/font_gate.py --font "$font" --license "$ofl" --source "$source"
py -3.11 production/Phase-4.D/render_text.py --out D:\Phase4D-UAT --font "$font" --license "$ofl" --source "$source"
$run = Get-ChildItem D:\Phase4D-UAT -Directory -Filter 'run-*' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
py -3.11 production/Phase-4.D/verify_text.py --report (Join-Path $run.FullName 'text-report.json')
```
Stop on nonzero exit; do not continue on failed validator. Expected six clips, 750 frames, 18 samples, errors 0, render_authorized false. C>=3GiB (5 recommended), D>=30GiB. Use a single run at a time.
After baseline passes:
```powershell
py -3.11 production/Phase-4.D/render_text.py --out D:\Phase4D-UAT --font "$font" --license "$ofl" --source "$source" --cache-from $run.FullName
$cached = Get-ChildItem D:\Phase4D-UAT -Directory -Filter 'run-*' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
py -3.11 production/Phase-4.D/verify_text.py --report (Join-Path $cached.FullName 'text-report.json')
(Get-Content (Join-Path $cached.FullName 'text-report.json') -Raw | ConvertFrom-Json).results | Select-Object filename,status,cache_hit,elapsed_seconds
explorer.exe $run.FullName
```
Six cache hits expected. Owner visual checks: static legible, fade smooth, multiline spacing, left/right alignment, shadow/outline readable, accents and glyph shapes correct, no clipping, no unexpected glyph boxes, all clips play. Compare against each UTF-8 fixture. Report any failed check. Do not share font binary; zip reports, fixture text, MP4s and checkpoints only, not font.ttf or copied license. Preserve original font locally for reproducibility.
Recovery: --restart-from prior incomplete run directory under same output root, with same font args. Restart all; no resume per frame, no reuse. Completed failed runs require normal new run. Regression simulates corrupted checkpoints; no intentional disk exhaustion.
## Limitations
CI validates schema, locked manifest and unit tests; actual drawtext and font runtime is local UAT. Cmap checks codepoint mapping not glyph rendering/complex shaping or license authentication. Three bright-pixel samples only, not OCR, complete frame-by-frame or exact contrast/outline test. Font fallback not implemented; Pillow candidate requires package pin, native libraries, license and visual QA. No GPU benchmark required; optional explicit QSV/AMF not qualified. Independent validator checks disk before each process, not continuously; renderer uses Phase4A guard. No global concurrency lock. CPU/RAM sampled, VRAM unknown. No actual production authorization.
