# Roadmap

- Phase 1: cốt truyện 11 tập, đã duyệt; bản gốc cần khôi phục.
- Phase 2: 8 nhân vật, 12 bối cảnh, thư viện đã nghiệm thu; Bible gốc cần khôi phục.
- Phase 3.A: Production Bible & Asset Registry; 3.A.1 hoàn thành; 3.A.2 baseline đang nghiệm thu.
- Phase 3.B: Episode Screenplay (blocked); 3.C Scene Breakdown; 3.D Shot List; 3.E Prompts & Continuity; 3.F Voice Bible; 3.G Offline TTS; 3.H Dialogue Timing & Voice QA; 3.I Readiness QA.
- Phase 4: thử image-to-video/lip-sync; Phase 5: pilot 30 giây; Phase 6: EP01; Phase 7: EP02–11; Phase 8: QA hậu kỳ và phát hành (kế hoạch).

Mỗi bước cần phê duyệt trước khi chuyển tiếp. Không tạo ảnh trong Phase 3.A.2.

## Update 2026-11-30 — Phase 3.A.3.1 (supersedes earlier status)
Original source bytes reconstructed and verified against uploaded SHA-256; WARN-01–08 approved. Final CI/UAT pending; Production Lock not yet declared. No Phase 2 asset changes.

## Final acceptance — 2026-11-30 (supersedes earlier status)
Production Lock approved; user UAT 12/12 at 64bdc1f, CI run 46373425295 both OS PASS. PR #3 awaits final documentation CI and manual merge. Phase 3.B requires separate approval.

## Phase 3.B.1
EP01 screenplay framework and draft added; CI and UAT pending. No media generation or Phase 3.C work.

## Phase 3.B.1.1
EP01 accepted 18/18 at fd31684; PR #4 merged. Validator hardening implemented, pending CI and UAT. EP02–EP04 not started.

## Phase 3.B.2
EP02–EP04 drafted (54 scenes, 540 seconds). REM-01–03 addressed. CI and user acceptance pending. EP01 and Phase 3.A protected.

## Phase 3.B.3
EP05–EP07 drafted, 54 scenes / 540 seconds. Source beat review and UAT pending. Preserve EP01–EP04 and PR #6 production notes.

## Phase 3.B.4 — 2026-11-30
PR #7 merged at 75ab5e0; owner confirmed Phase 3.B.3 UAT. EP08–EP11 drafted: 72 scenes / 720 seconds. All eleven episodes now have screenplay MD/JSON (198 scenes / 1980 seconds); final CI and UAT pending. Protect EP01–EP07, Production Lock and all 204 assets. Phase 3.C not started.

## Phase 3.C — 2026-11-30
PR #8 merged at c6db333; owner UAT 100/100, CI #24 PASS. Phase 3.B closed. Scene breakdown drafted for all 198 scenes, 1980 seconds; provisional hybrid allocation 79 image-to-video / 69 lip-sync / 50 motion 2.5D. Validator and source protection added; CI and owner UAT pending. No media generation, no shot list, no Phase 3.D implementation.

## Phase 3.D — 2026-11-30
PR #9 merged at 0b60aa6d; owner UAT 100/100. Shot list generator and validator for all 198 scenes; CI generates per-episode JSON and publishes artifacts. Draft staging and WAV timing require review. No media generation or Phase 3.E. CI/UAT pending.

## Phase 3.E — 2026-11-30
PR #10 merged at 46bcd8f; owner UAT 50/50, CI #28 PASS. Prompt pack generator and validator for 460 approved shots, registered identity/wardrobe/expression/location references, provider-neutral motion instructions, overlays and continuity. CI artifacts generated per episode. No new media or Phase 3.F. CI/UAT pending; prop reference gaps and manual visual review remain.

## Phase 3.F — 2026-11-30
PR #11 merged at 0f77b00; UAT 3.E 100/100 and 3.E.1 20/20, CI #33 PASS. Eight design-only voice profiles and reproducible registry for 169 dialogue lines, 1322 allocated seconds, 70 lip-sync lines expected. No engine binding, reference audio or synthesis. CI and UAT pending. Phase 3.G requires separate approval.
