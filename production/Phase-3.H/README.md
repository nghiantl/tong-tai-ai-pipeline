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

## 3.H.2 — Six-line correction workflow
Stop the previous reviewer. Preserve phase3h-local and all original WAVs. Run from repository root:
```powershell
python production/Phase-3.H/correction.py --out phase3h-local
python production/Phase-3.H/correction.py --out phase3h-local --config voices.local.json --generate
python production/Phase-3.H/correction-review.py --out phase3h-local
```
Use the previously tested offline HF environment and disconnect internet before generation. Open http://127.0.0.1:8766. Compare original and A/B/C, select only candidates satisfying all four listening criteria. If none passes, leave that line unselected and report it. Candidate speed factors 1/.97/.94, floor .85; duplicates possible at floor. All candidates remain separate; no original WAV is overwritten. Stop server and send correction/selections.json and candidates.json for owner review. Do NOT run finalize before explicit owner approval. The finalizer requires the approved SHA256 of selections.json via --approve-sha256; creates a separate final-audio workspace with 169 pairs, 163 byte-identical WAV/metadata pairs, six corrected pairs, regenerated reports and release manifest. Use that workspace for later production, not original Phase 3.G cache; no rerunning Phase 3.G synthesis on release. Final timing still uses estimated energy activity, not phoneme alignment. Local actual inference, comparison, release validation and 100-criterion acceptance remain pending. CI tests only synthetic inputs.

## Owner-approved final release (2026-12-01)
The exact six selections and raw selections.json SHA-256 are locked in owner-approval.json. Finalize only after checking the local selection hash. The finalizer now also updates each episode review report and runs verify-final-audio.py before publishing the isolated release. Run independently afterward:
```powershell
python production/Phase-3.H/verify-final-audio.py --out phase3h-local
``
Expected: verified 169, preserved_wav_and_metadata 163, corrected 6, originals_unchanged 169, owner_review_pass 169, lip_sync 70, shots 460, scenes 198, episodes 11, duration 1980, errors 0. Archive final-audio and correction evidence locally. No source WAV overwrite. The 100 QA criteria have evidence requirements; final measured audit and latest CI are prerequisites, not implied PASS. Lip timing remains energy-based; actual rendering and visual pacing review deferred.
