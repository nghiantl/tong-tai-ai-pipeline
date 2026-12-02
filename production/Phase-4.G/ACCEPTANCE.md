# Phase 4.G.1–4.G.4 — Owner acceptance (synthetic orchestration only)

Owner approved 2026-12-02, PR #22, PE-01–30, Local UAT 22/22, Visual QA 10/10, local regression 30/30, production inventory 460/460 blocked, eight synthetic scenarios, independent validator 2/2, 400 verified frames, five eligible cache hits, ZIP integrity and CI #119 PASS 2/2. Base 112ec0f122d9996ad481a57d399005ebe41cc38d; measured head 8eed497afa0013ca80f991abbbd085f3880a9cd7. No production authorization.

## Production planning and lock
Owner measured local plan (pre-hotfix 9051749, unchanged planner): manifest digest 4ec627c07047cf1db1690e23374948ac7fb84855bba154883e08d3848c13116e; 11 episodes, 198 scenes, 169 audio links, 1980 seconds, all 460 blocked, ready 0, authorized false, production ETA null. Episode counts EP01–EP11: 50,55,52,49,36,36,36,36,36,36,38; each 180 seconds. Techniques motion 295, I2V 94, lip 70, overlay 1; EP01 lip filter returns 13 blocked tasks. Canonical row hashes and queue consistency validated; not a new byte audit of the actual film WAVs and images. Preserve 204 assets, eight voices, 169 Final WAV, 198 scenes, 460 shots, exact locked story and ending. No technique substitution.

## CI evidence
CI #118 run 46833662280 passed both OS, 35 steps each, on 9051749. Local independent verifier initially failed after output rename because FFprobe format.filename changed. Hotfix a0b7cd ignores only that filename in a deep-copied QA comparison; 8eed497 adds two regression tests rejecting other metadata changes. Owner local 30 tests PASS in .094s. CI #119 run 46837548899, Ubuntu job 143309628840, 200 tests in 1.049s; Windows job 143309628507, 200 tests in 1.601s; both 35/35 steps PASS. Synthetic manifest digest b3427f0476eb48c28b054130f52e1458aab0147f0c06186c270f87f1539b6f85; queue digest 33ee6d1fcc04312184298bc348ef6df9fa72cacde4ca0d13a6f7582e0196d484; registry digest 3c64c43dd83fdb1d7f74c55f3fbc35ecadbb937666c06ff77592fec060fedc02. Both CI plans 460 blocked, 0 ready, false authorization. Prior phase protection through 4.F passed. Main push CI not independently verified (PR-only lookup). CI tests and inventory are distinct from owner FFmpeg runtime evidence.

## Archive recheck
UAT-20261202-150839.zip, 340231 bytes, 95 files, CRC valid; SHA256 537105fcb25a291d191b94a1c798b8d5eb28edaa2d12678362238a6892324a57. Reopened at final acceptance; commit.txt matches measured head; baseline 45 checkpoints, cached 35; both reports synthetic_pass_pending_owner_review. Recomputed each of 12 MP4 sizes/hashes, all matched; six baseline/cache pairs identical by SHA256. Runtime fingerprint 6e8dba3c51417bb2159d1a5c9bf924b12ce4424f2c82ef378193e0a2618778db both runs. Baseline run-2e8d5f96ae5a4dccb448cae9101dfc9b; cache run-7402e624ab6e4152bc31aaf15a2085c5. No fresh independent reviewer decode or Windows binary authentication.

| Task | Frames | Baseline attempts | Cache attempts | Cache hit | Bytes | MP4 SHA256 both runs |
|---|---:|---:|---:|---|---:|---|
| SYN-MOTION |25|1|0|yes|3063|b10cb6357a6e712b9dee572691ef992cd481c37f87e2bf2702da8ac39f3acccb|
| SYN-I2V |50|1|0|yes|4257|56aa6d126fca7bbc5892526e9653d63695ffa9d696f8563d9408d2a02f01730d|
| SYN-LIP |50|1|0|yes|14818|c17d51bb48ea604d525c8892d9d2c8017e31aea23b1c80e8090736b46788059e|
| SYN-TEXT |25|1|0|yes|2615|c3f8f675791280d3653cd1f538db38321998b116734cc52552b30a5314db5a31|
| SYN-RETRY |25|2|2|no|3063|b10cb6357a6e712b9dee572691ef992cd481c37f87e2bf2702da8ac39f3acccb|
| SYN-FAIL |0|3|3|no|—|expected failure|
| SYN-DEPENDENT |0|0|0|no|—|blocked|
| SYN-TAIL |25|1|0|yes|2615|c3f8f675791280d3653cd1f538db38321998b116734cc52552b30a5314db5a31|

Both owner validators errors=0, completed=6, expected_failed=1, dependency_blocked=1, frames=200, production_tasks_executed=0, render_authorized=false. Five eligible cache hits in second run; retry rerendered by design. Progress terminal=8/8, percent=100, ETA=0; not 100% success. Baseline 7.250s, cache 6.188s, difference 1.062s (14.65% reduction); scheduler wall time includes in-run QA, excludes subsequent independent validation. Previously measured encode sum .845s (~236.7fps), sampled peak working set ~27.36 MiB incomplete sampling; not film renderer benchmark. Prior local C10.67/D81.67 GiB, FFmpeg/FFprobe 9.0.2 Gyan. GPL declaration gate, no enable-nonfree, not complete commercial rights audit. Visual QA owner approved 10/10.

## Accepted limitations
Four separate fixed FFmpeg synthetic routes, not direct integration of prior renderer implementations and not actual AI I2V or lip-sync. 320x568 at 25fps; source 1080x1920 untouched. Layout bars not text/font QA. Lip geometry and center 20ms RMS windows, not phonemes, identity or sub-frame synchronization. Synthetic 50 lip frames/run (30 active,20 silent,zero mismatch). Sequential per invocation, no global concurrency lock. Timeout 120s per subprocess; not induced in local runtime. Low disk and recovery regression simulated, no real exhaustion/crash; restart all in new directory, no partial frame resume. Checkpoints exclusive and fsynced, not atomic. CPU/RAM samples may miss activity; no VRAM. Offline flags not OS sandbox. Cache excludes fault-injection tasks. Production ETA unknown. No model downloads, new paid services, production renders, auto merge, 4.E.4, 4.F.4 or 4.H.

## Closure
qa-checklist.json maps all 120 criteria: 118 accepted within documented evidence scope; QA-118 and QA-119 pending final acceptance-head CI. Record final closure in PR description after both OS PASS without adding another untested commit. Keep PR draft until then.
