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
The output folder must be separate from source files. Expect 169 measured records, 70 lip-sync records, 198 scenes, 460 shots, 11 episodes and 1980s. Energy activity is an estimate using 10ms RMS windows at -40 dBFS, not speech detection or phoneme timestamps. Pre-roll is at most 250ms or half available slack; all remaining slack is post-roll, provisional until owner reviews visual pacing. No WAV modification. All listening QA is pending. Review original WAVs alongside text and emotion in voice-qa-report.json; record pronunciation, acting, emotion, continuity, decision and notes. Do not regenerate automatically. QA checklist 100 criteria; pending is not PASS. CI fixture mode exercises locked registry/shot structure without real WAVs; never use its output for production.
