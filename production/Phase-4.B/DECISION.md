# Renderer decision and fallback strategy
## RS-01–20
Research covers requirements, hardware/offline/CPU/GPU/RAM/VRAM/disk compatibility, four technique routes, preliminary software/weights/commercial/dependency review, privacy/cost, registry, fallback and QA. Exact component pinning and runtime qualification deferred to authorized later phases.

295 motion_2_5d: FFmpeg filter/compositing candidate first, OpenCV fallback; Blender optional deferred. True parallax requires foreground/background separation, disocclusion handling and consistent identities. Simple zoom/pan alone is not full parallax.
1 text_overlay: FFmpeg drawtext candidate, Pillow fallback, Noto font candidate. Verify Vietnamese diacritics, shaping, readability, safe zone and duration. Other visual prompt overlays still require review.
94 image_to_video: no qualified local renderer. Wan2.1 14B hardware blocked; LTX 2B v0.9 rejected on research-only terms. Do not silently downgrade to still-image motion. Consider resource-light compositing only as a specifically approved shot-level change, or separately authorized compatible hardware/service.
70 lip_sync: no qualified local renderer. Wav2Lip public version rejected; SadTalker/MuseTalk research only. Audio-over-still or hiding mouth is not lip-sync and may alter shot intent; requires explicit owner approval, never silent fallback. Preserve final WAV and timing.
All 460 blocked and render_ready 0. No change to locked shot techniques. Failure leaves task blocked for owner review, not automatic paid provider selection.

Phase 4.C may implement CPU motion adapter only after owner acceptance; Phase 4.D typography; 4.E/4.F require unresolved gates. Encoder libx264 baseline, QSV acceleration candidate, AMF alternative, as approved 4.A. No renderer installed/qualified in 4.B. No paid service or media. No model downloads.
