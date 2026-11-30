# Phase 3.F — Voice Bible
Baseline: PR #11 merged at 0f77b00; UAT 3.E 100/100 and 3.E.1 20/20, CI #33 PASS.
Eight design-only voice identities, 169 original dialogue lines, 1322 allocated seconds. No audio exists yet. VieNeu-TTS is the planned offline engine per Phase 2; engine version, actual preset/reference binding, accent, licensing and consent must be verified in 3.G. Never use unconsented voice references. Target mono 24 kHz PCM16 WAV and relative rate values are provisional design choices, not claimed engine capabilities.
## Generate
From repository root:
```sh
python production/Phase-3.D/build-shot-list.py --write
python production/Phase-3.E/build-prompt-packs.py
python production/Phase-3.F/build-dialogue-registry.py
python production/Phase-3.F/validate-voice-bible.py
```
CI exports voice-bible.json and 11 dialogue-registry JSON files on both OS. Outputs are reproducible, not checked into Git.
## Voice and emotion rules
One unique VOICE ID per character across all episodes. Two exact screenplay audition lines per character. No audio paths claim existence: output paths are planned. Scene emotion is a provisional hint, not proof of speaker emotion; explicit overrides cover selected key lines, other lines need audition review. Ten delivery categories: neutral, warm, happy, sad, tense, firm, cold, angry, surprised, moved. Emotion must not change identity; no forced speed-up. Whitespace word-unit rate >3/sec flags a rough timing risk, not a measured duration. Every line requires WAV timing review.
## Continuity
Original UTF-8 text, hash, speaker, start/end and shot ID retained. 70 lip-sync lines; phone-only Minh Phong EP07-SC08 uses same voice with later post-processing. EP08 lawyer quote and EP11 tribute remain editor text, not narration. Non-lip-sync lines are offscreen or mouth-hidden per approved shot plan. No added narration, audio, media or changed screenplay.
## UAT
Confirm eight profiles and Bible alignment; unique fixed voice IDs; all audition lines belong to their characters; 169 lines across 11 episodes; 1322 allocated seconds; original text, timing and shot links; ten emotion categories and overrides; 70 lip-sync lines and one phone line; no extra narration; unique planned WAV paths; both OS CI and artifacts; prior phases protected. Listen-test and lock actual voices in 3.G, timing QA in 3.H. Manual merge only.
