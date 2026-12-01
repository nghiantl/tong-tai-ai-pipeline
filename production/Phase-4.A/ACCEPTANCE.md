# Phase 4.A / 4.A.1 acceptance

Owner approval: 2026-12-01. PR #16. Base 8aecd32c04a6d385b106dd642d003abac7089ccc. Measured head 3edbaa783866eba69311ce94398cf4e92e73112b. Owner confirms local UAT 16/16, local regression 24/24 (0.574s), encoder benchmark 6/6, independent validator errors 0, CI #88 2/2. CI run 46662064581 Ubuntu job 142694017817 (89 tests, 0.583s) and Windows job 142694018516 (89 tests, 0.926s). Prior-phase asset/screenplay protection passed.

## Measured evidence

UAT-20261201-210630.zip CRC verified, four files: inventory.json, benchmark.json, validator.txt, commit.txt. Commit matches measured head. Reports show Windows build 19045, i7-6700HQ 4/8, RAM 34234535936 bytes, Intel HD530 1GiB driver 31.0.101.2111, AMD W5170M 2GiB driver 27.20.20904.1004, FFmpeg/FFprobe 9.0.2, 241 advertised encoders, zero hardware probe errors/findings. Benchmark system free bytes before/after 19959001088/19958480896; production free bytes 90592088064/90580692992. No disk stop. Validator output: errors 0, results 6, passed 6, cpu_passed 2, fresh_media_probe true, qualified_pending_review true, render_authorized false. Actual MP4s not in ZIP; media hashes and fresh decode were checked on owner machine, not independently decoded here.

| Encoder | Size | Seconds | Encoding FPS | Observed peak working set bytes |
|---|---|---:|---:|---:|
| libx264 | 720x1280 | 0.985 | 76.14 | 357138432 |
| libx264 | 1080x1920 | 1.469 | 51.06 | 683683840 |
| h264_qsv | 720x1280 | 0.750 | 100.00 | 121217024 |
| h264_qsv | 1080x1920 | 0.844 | 88.86 | 167006208 |
| h264_amf | 720x1280 | 2.016 | 37.20 | 69992448 |
| h264_amf | 1080x1920 | 1.985 | 37.78 | 118779904 |

All six recorded probes: H264 yuv420p, 9:16, 25 fps, 75 frames, 3.000000 seconds, AAC 48000 Hz stereo. CPU samples present for all six; sampling flag indicates optional sampling unavailable or process exited, not complete end-of-process measurement.

## Approved profile and policy

libx264 baseline; h264_qsv preferred candidate for subsequent acceleration evaluation; h264_amf alternative. Synthetic qualification only, not approval of visual quality or actual film renderer. Benchmark profile 25 fps, target 4 Mbps, AAC stereo 48kHz. System C minimum 3 GiB, recommendation 5 GiB; D minimum 30 GiB. Sequential benchmark, process-local TEMP/TMP/TMPDIR and cache under D, guard polling approximately every 250ms plus sampling overhead, persistent logs, no deletion of user data. Legacy Phase 3.I threshold unchanged. Recovery reads latest valid checkpoint and restarts all tests in a fresh directory, no frame resume or reuse. Disk-stop/recovery evidence is regression simulation; no real disk filling/power loss test.

## QA closure and reservations

qa-checklist.json records 98 accepted criteria and QA-079/080 pending final-head Ubuntu/Windows CI. Final CI closure may be recorded in PR description for exact tested head without a new untested commit. The 169 final WAVs are retained based on previous locked local audit; no new WAV audit performed. CI uses synthetic fixtures. VRAM not measured, CPU/RAM sampled with limitations, no long-duration encoder stress or film visual-quality comparison. Main push CI not visible through PR-only workflow lookup. All 460 production tasks remain blocked; no renderer selection or Phase 4.B authorized. No paid service, no automatic deletion, no merge.
