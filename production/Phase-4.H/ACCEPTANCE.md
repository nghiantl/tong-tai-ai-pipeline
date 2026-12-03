# Phase 4.H.1–4.H.4 — Owner acceptance (synthetic only)

Owner approval 2026-12-03, PR #23, FQ-01–40. Local UAT 24/24, Visual & Listening QA 10/10, local regression 34/34, 24 source clips, eight selected shots, four scenes, 30s 1080x1920 25fps 750 frames, independent final validators 2/2, eligible cache 24/24, ZIP integrity and CI #123 PASS 2/2. Owner accepts reservations, including unresolved production heart emoji. Base 0c2a60ff9f067e4ed0ea6e53d0b23f898e4bb558; measured code head c578ca8b2ac5ce169ee0a4c8e0606fa80c9cc7d9.

## Production readiness and lock
Owner measured plan: manifest digest 4ec627c07047cf1db1690e23374948ac7fb84855bba154883e08d3848c13116e, queue 1f58ea8841c9e1bccf843179b43655d7fc3886df8243de165a732ae1b8e23955, registry 3c64c43dd83fdb1d7f74c55f3fbc35ecadbb937666c06ff77592fec060fedc02. 11 episodes, 198 scenes, 169 audio links, 1980 seconds, all 460 blocked, zero ready, authorization false, production ETA null. Preserve 204 reference assets, eight voices, 169 approved Final WAV, locked story, exact ending including ❤️, 295 motion/94 I2V/70 lip/one text shot. No new byte audit of actual film inputs on owner machine; inherited CI asset validation and Phase3I manifest consistency remain distinct evidence.

## CI
CI #123 run 46863468354 on measured code head: Ubuntu job 143398558425, 234 tests in 1.346s; Windows job 143398558829, 234 tests in 2.228s. Both 36/36 steps successful; previous phase protection through 4.G. Synthetic planning digest b3427f0476eb48c28b054130f52e1458aab0147f0c06186c270f87f1539b6f85, queue 33ee6d1fcc04312184298bc348ef6df9fa72cacde4ca0d13a6f7582e0196d484, registry same as measured. All 460 blocked, zero ready, false authorization. Owner local 34 tests in 1.069s. CI does not run the complete FFmpeg suites; measured owner runtime separate. Main push CI after PR22 not independently confirmed.

## Archive audit (re-executed for acceptance)
UAT-20261203-152220.zip, 10600361 bytes, SHA256 9dd5c57c26c33d046a75cb20831e39f500c55aadcd5bc9f431473730c9342558, CRC valid, 299 files: 58 MP4,18 WAV,158 JSON,52 logs,13 TXT. commit.txt matches measured code head. Recomputed hashes of all 58 MP4 (including sizes),18 WAV and eight renderer reports: 84/84 match. All 38 baseline/cache media pairs identical by hash. Both sets of three mix tracks have 720000 samples, mono PCM16 24000Hz; independently recomputed every sample sum voice+bed=timeline. 22 integration checkpoints per run. No fresh alternate-runtime full media decode, no font/license or binary authentication in archive audit.
Baseline run-3f7158d68c9540729c23bed943640606; cache run-ab7f1922d887474ead093b2b66bc80ca. Both runtime fingerprints d68071e18b0dffe188de46f35ed0a792f26dc0cb16b6dadae858d991e06e2ce6. FFmpeg/FFprobe 9.0.2 Gyan, reported hashes 589e50b766d251afdf181dd664d40bd94407e200b019989fd7468c7d118a28d0 / 02264dfa4f56baaa31e443ece8aa16d397f6b008200e7fd184d22b9009e75fd3. Owner disk C10.28 GiB, D81.56 GiB.

| Route | Source clips | Frames/run | Attempts baseline/cache | Cache hits | Runner wall seconds baseline/cache |
|---|---:|---:|---|---:|---|
| Motion |6|550|1/1|6|21.906/6.078|
| Text |6|750|1/1|6|13.875/7.157|
| I2V mock |6|500|1/1|6|11.703/5.438|
| Lip mock |6|400|1/1|6|11.000/5.625|
| Total |24|2200|4/4|24|58.484/24.298|

Both runs all four histories planned,queued,running,validating,completed. Source validators errors=0 per route. No retry actually induced. Eight selected shots: motion hold225/pan25, I2V baseline75/reverse75, lip preroll75/postroll100/edge50, text static125. Four scene groups 250/150/225/125 frames. Owner final independent validators both errors=0, 750 frames, 30s, eight shots, four scenes, 24 route clips, 720000 samples, max reduced RGB MAE 0.293901 (limit5), PCM/AAC 115 active/635 silent frames, peaks 6424/6456, false authorization. Both final MP4 215473 bytes, SHA256 6f16e6760eb42da22e7dc025ddbf683d0829aa70a37a3b0d7343d393f15ed4ce. Audio SHA256 voice 124bb97464c35f1ffcdeb7eec9e2c01acc13a9ea2aed7011bc81b19a2c82369e, bed 374a030938b4d336ca2703c5a3f050d66c64f2a53bed29e60a66ca909e0f322e, mix 385fffd77681116c9593d7e4fedb41be62febd8502931c4a068957a0bc2f96f1. Tone windows 16.8–18.2,19.2–20.4,23–25s. Owner visual and listening QA approved.
Integrated wall seconds 128.531 baseline/98.375 cache, reduction30.156s (23.46%); excludes separately invoked final verifier. Final encoding6.485/7.047s; observed final assembly peak working set585224192/585109504 bytes, incomplete process sampling. Not a film throughput forecast. No production tasks executed, neural=false, authorization=false.

## Font and emoji
Owner Noto Serif font hash 19e72cd8d595fae5bd74a5206f5d938512e1183d4fed7abb1ec1be1d7efa5f88; license cee9892f9f0cc8fe882c9e9537ee6a89621d86ee7ceaf70b02e2b2b1c25c061a; OFL1.1 declared, owner-supplied provenance https://github.com/notofonts/latin-greek-cyrillic/releases. 80 synthetic glyphs covered. Missing production U+2764 and U+FE0F reported. Variation selector need not have standalone glyph; exact sequence unverified. Archive JSON preserves ❤️, PowerShell display issue addressed by Get-Content -Encoding UTF8. Heart visual qualification not performed, remains blocked. No font or license files in evidence ZIP; no new rights authentication.

## Accepted reservations
Direct existing source CLI suites and validators; Phase4.G state helpers reused, not a production scheduler unlock. I2V and lip synthetic mocks, not actual AI. Scene intermediates libx264 qp0, no separate lossless pixel audit. Reduced RGB all-frame comparisons not full-resolution identity QA; audio central 20ms RMS not phoneme/sub-frame QA. Hard cuts only. Sequential per invocation, no global lock. Timeout1800s per suite and300s per assembly subprocess; process tree termination best effort, not induced/tested on Windows. Disk/recovery regression simulated, no deliberate exhaustion/crash, incomplete restart all, controlled failure requires new baseline. Checkpoints exclusive/fsynced not atomic. Parent-process sampling misses descendants, no VRAM. Offline flags not OS sandbox. FFmpeg and font license declarations not comprehensive rights audit. Cache reuses source clips, scenes and final encoded fresh. No model download, paid services, film rendering, technique substitution, auto merge, 4.E.4, 4.F.4 or Phase5.

## Closure
150 criteria individually mapped in qa-checklist.json; 148 accepted within evidence scope, QA-144 and QA-145 pending final acceptance-head CI. Record both final CI closures in PR description without adding an untested commit. Keep draft until both pass.
