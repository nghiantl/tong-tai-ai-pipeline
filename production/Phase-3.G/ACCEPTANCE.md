# Phase 3.G / 3.G.1 technical acceptance
Owner approval: 2026-11-30. UAT baseline commit 15313a614848fbb21da5b982298edc80a6442be4; CI #51 run 46452551648, Ubuntu and Windows successful.
## Owner-confirmed evidence
- Windows 10, Python 3.11.9, VieNeu 3.8.4, ONNX CPU; 32 audition WAVs generated disconnected; eight distinct presets approved in voices.approved.json.
- Six local model checksums locked; four ONNX sessions verified. Model card licensing evidence in approved config; no independent rights-holder audit.
- EP01 AQ-v1: 16/16 WAVs, former SC15 clipping resolved; local regression 9/9. Full run: 153 generated + 16 cached = 169; repeat 0 generated + 169 cached.
- 169 WAV and 169 JSON, owner confirms matching SHA-256, no clipping, no slot overruns. Episode counts: 16,19,16,13,13,11,15,17,18,15,16. Source registry: 169 lines, 1322 allocated seconds, 70 lip-sync lines, one telephone line.
- Evidence archive Phase-3G-Full-UAT.zip retained by owner, not committed. Exclude .wav.bak from production inputs.
## Reservations accepted by owner
1. Native emotion conditioning not established; rate proxy only, emotion_applied=false. Listening, pronunciation and acting QA deferred to 3.H.
2. Actual model never triggered retry in UAT; synthetic tests cover recovery on attempts 2/3 and exhaustion; these are not real-engine failure tests.
3. Config and constants hashes verified on disk, their actual read operations not traced; ONNX sessions audited.
4. No video generation, lip-sync rendering, timing edits or screenplay changes. Do not treat technical acceptance as release approval.
5. Preserve all eight voices, six hashes, AQ-v1 policy and cache keys. Keep original 169 audio pairs for 3.H.
## Final review
Regression additions after UAT baseline exercise retry control flow with mocks and cache rejection with real synthetic PCM. Final head CI must pass both OS before Ready for Review. Manual merge only; no automatic merge.
