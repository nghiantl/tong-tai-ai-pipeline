# Phase 3.H / 3.H.1 / 3.H.2 acceptance

Owner acceptance: 2026-12-01. PR #14. Measured local UAT baseline e1d57b999901cc6aa4fdb3662d075fdac8ab9e05; CI #70 run 46622885308 passed Ubuntu and Windows. Final owner confirmation accepts 169/169 WAV, 163 unchanged WAV/metadata pairs, six approved corrections, 70 lip-sync records, 198 scenes, 460 shots, 11 x 180 seconds, and the limitations below.

## Evidence

Owner terminal: finalizer and independent verify-final-audio.py both completed with errors 0; verified 169, preserved_wav_and_metadata 163, corrected 6, originals_unchanged 169, owner_review_pass 169, lip_sync 70, shots 460, scenes 198, episodes 11, duration 1980, wav_seconds 434.39. WAV count 169; metadata count 169; regeneration queue []. Local baseline tests 6/6. Evidence is owner-reported measured UAT, not a fresh CI run with the private WAVs.

Owner approval SHA256: ed6d3f7f06f90d13d43a6b917a29fde4acd07892a8a4e41e86101259d82ffb6e.
Approved choices: EP01-SC10-DL01 B; EP02-SC02-DL01 B; EP07-SC17-DL01 B; EP08-SC05-DL01 B; EP10-SC03-DL01 B; EP11-SC11-DL01 A.

Original 169 WAVs remain in voices/output; production release is phase3h-local/final-audio. Retain both and the correction evidence and ZIP locally. No binary media committed. Source assets, script, shot boundaries and eight voice presets remain locked.

## QA gate

qa-checklist.json contains all 100 criteria and evidence mapping. 88 criteria are recorded as owner-accepted baseline evidence; QA-081–090 and QA-099–100 require successful final head CI with named regression coverage. A passing final CI is the gate for Ready for Review, not a claim that synthetic tests exercised actual TTS or rendering. QA-071 refers to finalization and timing, not the authorized candidate synthesis step. QA-063 refers to visible character/preset identity and voice ID in correction UI/reports. QA-070 requires notes support and persisted records, not mandatory nonempty notes.

Regression commit 79952af adds seven tests, covering missing WAV, wrong SHA, wrong PCM channel format, unknown voice, wrong cache key, overlapping dialogue and a measured positive control. Existing tests cover energy windows, slot bounds, cinematic beats, no slack, review decisions and correction selection. No approved generation or timing algorithm changed.

## Accepted reservations

- Energy-based 10ms RMS activity bounds are estimates, not phoneme alignment.
- Long post-roll and cinematic beats need visual pacing validation at rendering; actual lip sync not yet tested.
- Listening quality is owner-assessed, not automated ASR or independent listening.
- CI uses synthetic fixtures, not private production WAVs or live model inference.
- No independent rights audit beyond previous Phase 3.G evidence.
- No auto merge. Phase 3.I not started.
