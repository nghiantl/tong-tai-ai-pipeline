# Phase 3.I — Production Readiness QA
Baseline f072e95 (merged PR #14); pre-merge CI #72 passed. Push-main CI not visible through PR-only workflow lookup. Read-only planning; no media rendering, TTS, paid provider or model download.
## Local UAT
From repository root on this branch, retain original WAVs and phase3h-local with correction evidence and final-audio. Run each command separately:
```powershell
python production/Phase-3.A/validate-assets.py --root .
python production/Phase-3.A/validate-documents.py
python production/Phase-3.D/build-shot-list.py --write
python production/Phase-3.E/build-prompt-packs.py
python production/Phase-3.F/build-dialogue-registry.py
python production/Phase-3.I/build-production-manifest.py --audio phase3h-local/final-audio --out phase3i-local
python production/Phase-3.I/validate-production-readiness.py --audio phase3h-local/final-audio --out phase3i-local
python -m unittest discover -s tests -p test_production_readiness.py -v
```
The builder invokes the full Phase 3.H release audit. Expected 204 assets, 460 shots/tasks, 198 scenes, 11 episodes, 459 visual prompts, 169 dialogue records, 70 lip records, 1980s. All 460 tasks intentionally blocked; renderer/editor qualification is Phase 4, not a readiness data failure. Fixture mode never represents production audio.
Output: shot-production-manifest.json, production-task-queue.json, summary.json and EP01–11/production-plan.json. Relative WAV paths resolve under the approved final-audio root; reference paths under repository root. Output paths are proposed MP4 names, not actual files. Input keys hash canonical planning records; qualified renderer fingerprint must additionally enter cache key. Cache policy is a pure planning helper; no execution, media decoding, persistence of attempts or automatic retries yet. Do not treat a cache hit as proof of decoded media quality.
Run hardware inventory in HARDWARE.md. Archive phase3i-local reports and send terminal evidence; do not send private WAVs again. QA checklist contains 100 pending criteria; actual visual continuity, props, render performance and phoneme alignment remain gates for Phase 4. No auto merge.
