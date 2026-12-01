# Phase 3.H — Dialogue Timing & Voice QA
Baseline e2a6fa19ce894820e31dc85e49b7d6bf22853cc7. PR #13 owner accepted technical audio QA. Preserve original 169 WAVs and metadata; no synthesis, no video, no changes to approved script, shots or voices.
## Local Windows UAT
From repository root after switching to this branch:
```powershell
python production/Phase-3.D/build-shot-list.py --write
python production/Phase-3.E/build-prompt-packs.py
python production/Phase-3.F/build-dialogue-registry.py
python production/Phase-3.H/build-dialogue-timing.py --out phase3h-local
python -m unittest discover -s tests -p test_dialogue_timing.py -v
```
The output folder must be separate from source files. Expect 169 measured records, 70 lip-sync records, 198 scenes, 460 shots, 11 episodes and 1980s. Energy activity is an estimate using 10ms RMS windows at -40 dBFS, not speech detection or phoneme timestamps. Phase 3.H.1: pre-roll is the emotion target (0.3–1.2 seconds) capped at 35% of slack; post-roll is divided into reaction, existing source action/expression, and final hold. All beats are provisional, within the existing shot; no new plot or cuts. Post-roll >=3s is flagged; >=5s is priority review. No WAV modification. All listening QA is pending. Review original WAVs alongside text and emotion in voice-qa-report.json; record pronunciation, acting, emotion, continuity, decision and notes. Do not regenerate automatically. QA checklist 100 criteria; pending is not PASS. CI fixture mode exercises locked registry/shot structure without real WAVs; never use its output for production.

## Cinematic timing and listening review UAT
Run from repository root:
```powershell
python production/Phase-3.H/build-dialogue-timing.py --out phase3h-local
python production/Phase-3.H/validate-dialogue-timing.py --out phase3h-local
python -m unittest discover -s tests -p test_dialogue_timing.py -v
python production/Phase-3.H/voice-review.py --out phase3h-local
```
Open http://127.0.0.1:8765 locally; play each WAV, compare with locked text and emotion, rate four dimensions and save. Filter pending or regeneration review, stop with Ctrl+C and restart to verify persistence. review-progress.json keys include line ID and audio SHA256; changed audio invalidates prior rating. regeneration-queue.json lists candidates awaiting owner approval, never invokes TTS. Export both files plus reports by zipping phase3h-local after stopping server. Keep review state backed up. No external network required. Browser playback and full manual listening are local UAT, not proven by synthetic CI. QA checklist remains pending until evidence is recorded. Energy timing is not phoneme alignment. Do not merge.
