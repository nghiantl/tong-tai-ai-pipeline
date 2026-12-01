# Phase 4.C — Acceptance (synthetic-only)
Owner approval: 2026-12-01. PR #18. Base 2b4b1d5d55c5eddc7a2aedcb66841690cdb281a9. Measured head 61cd4d20da40fbe150cdecd97e2097767b28e96d.
Owner explicitly approves Local UAT 20/20, Visual QA 10/10, regression 16/16 (0.048s), cache 6/6, two independent local validator passes (errors 0, six clips, 550 frames, six endpoint checks each), ZIP integrity and CI #102. Scope: synthetic baseline, not film rendering.
## CI evidence
CI #102 run 46673708268: Ubuntu job 142735634782 117 tests in 0.726s PASS; Windows job 142735634236 117 tests in 0.956s PASS. Both validate 295 blocked motion plans, render_ready 0, render_authorized false; manifest digest b3427f0476eb48c28b054130f52e1458aab0147f0c06186c270f87f1539b6f85. Both 204 assets and protected paths checks PASS. Main push CI unavailable through PR-only lookup.
## Archive evidence
UAT-20261201-220752.zip SHA256 f01e874bfe518d84505674c2632855f2d2a8dcd98041f6b059ff578a991e5278. Independently opened archive; 122 entries, CRC valid, two motion reports, 12 MP4 sizes and hashes match reports, six baseline/cache pairs byte-identical, fingerprint identical. Baseline run-0db20013ee3242a2a630928c50827b49; cache run-c9842c6615b64aa09a9f7ab1683892f3. Both synthetic_pass_pending_visual_review, libx264, render_authorized false. Local FFmpeg/FFprobe hashes 589e50b766d251afdf181dd664d40bd94407e200b019989fd7468c7d118a28d0 / 02264dfa4f56baaa31e443ece8aa16d397f6b008200e7fd184d22b9009e75fd3. Runtime fingerprint 6bb9159eaa6250e58e6ebbcfe8d6c13ff39cc4e091e6524374ebf8a49f4c0498.
## Measured synthetic baseline
| Effect | Frames | Encode seconds | Observed peak working set bytes | Cache copy seconds | MP4 SHA256 (both runs) |
|---|---:|---:|---:|---:|---|
| zoom_in | 75 | 2.109 | 476618752 | .016 | 9c6804d1fc4ed4f3315229f766bd7a3b548d865881826e7b1bcd048f42c66acf |
| zoom_out | 75 | 2.047 | 483311616 | .016 | 8c3bc2559ccb7ecf91170c17a294af041c4b288405bfb303b9d0f696b3dedd26 |
| pan | 25 | .734 | 303161344 | .015 | f19cd8cda6ffafa9006a153c5a69ad52847f65ad9379cf76ce459b74852cab7d |
| tilt | 75 | 1.625 | 486600704 | .016 | 313a9df315d7bdd47e106b507035bc1772a63b1b31109e1795749e4cb62e0d01 |
| parallax | 75 | 4.047 | 645541888 | .015 | 67d3189bd7e151a28952227650e911a8a21e974cae1a79ac11f93a93252ff2b4 |
| hold | 225 | 1.703 | 469262336 | 0.000 | ca752a0982d42859f9699c895df0b18bb83ede2023fd344fdf734e91f74a8acc |

550 frames, 22s video, 12.265s encode sum, .078s cache-copy sum (timer resolution; zero is not instantaneous). Neither sum includes full pipeline validation. All baseline rows have observed CPU/working-set samples and sampling_unavailable_or_process_exited flag. No VRAM measurements. Owner disk inventory C18.62/D84.36 GiB.
## Reservations
Actual local verification is owner terminal evidence, archive hash/size verification independently repeated; no new local decode or pixel remeasurement by reviewer. Owner visual review explicitly approved 10/10. Linear easing code support not independently benchmarked; smoothstep fixture tested. Three sampled frames, not exhaustive motion smoothness or background pixel comparison. Synthetic chroma-key three planes only; no real masks/disocclusion/face framing qualification. OpenCV fallback not implemented; QSV/AMF optional CLI choices not exercised in 4.C. Recovery tested by simulation only, restart all no frame resume. No global concurrency lock; run sequentially. Renderer polls disk guard, independent validator only before each subprocess; no actual disk exhaustion or interruption test. Cache key/size/hash and second validator passed, not universal visual authorization. License gate recognizes declared GPL/LGPL and excludes nonfree build; full dependency and commercial rights audit remains pending. No new actual WAV audit; preserve prior 169 Final WAV acceptance.
## Closure
qa-checklist.json maps 98 accepted criteria (including documented scope limits); QA-094 and QA-095 pending final-head CI. Closure recorded in PR description only after both OS pass for exact final commit, avoiding untested extra commit. All 460 production tasks remain blocked, 295 motion plans read-only, 94 I2V and 70 lip-sync unchanged, one text overlay unchanged. Keep 204 images, 198 scenes, 8 voices, 169 WAV, Phase 4.B restrictions, C3GiB min/C5 recommended/D30 min. No film media, no model downloads, no paid service, no merge or Phase 4.D.
