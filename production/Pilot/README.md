# EP01 Pilot V1 — 40-second animatic
Owner authorized separate pilot only on 2026-12-06. Main baseline retained; PR #25 not modified. The exact EP01 50–90s excerpt (SC06–09) uses four existing location/wardrobe reference assets, four original dialogue lines and locked VieNeu cache. Eight 5-second cuts, camera zoom, Vietnamese dialogue subtitles, quiet original synthesized chord score. This is a reference montage/animatic, NOT real acting, lip sync, true depth parallax or AI video. No new model or image generation, no paid service, no publication or production authorization. 460 shots remain blocked.
Run offline on the owner's Windows machine after CI passes; keep existing TTS cache and approved font. From root:

```powershell
git fetch origin
git switch feat/ep01-pilot-v1
git pull --ff-only origin feat/ep01-pilot-v1
powershell -ExecutionPolicy Bypass -File production/Pilot/run-pilot.ps1

```
If local branch does not yet exist, use git switch --track origin/feat/ep01-pilot-v1. If the script reports missing/stale approved WAV, rerun with -PrepareVoices using existing locked local TTS config and model, still physically offline. Do not download new models. Output D:\Pilot-UAT\EP01-Pilot-V1-<timestamp>\EP01-Pilot-V1.mp4 and pilot-report.json. Do not upload work/font or voice WAVs. Send final MP4 and report for review. FFprobe verifies 1080x1920, H264, AAC, 25fps, 1000 frames, 40s; subjective video and voice quality remain owner review. CI tests source binding and synthetic PCM, not actual film render. No automatic merge.
