# Phase 3.C — Scene Breakdown

Baseline: PR #8 merged at c6db333; owner UAT 100/100, CI #24 PASS 2/2. Source screenplay fields are immutable. 11 JSON files, 198 scenes, 1980 seconds. Production status remains planned.

## Record contract
Each record retains source action, cast, location, wardrobe, props, dialogue, audio, transition and timeline. Additional fields: visual_cast (excludes telephone-only Minh Phong in EP07-SC08), emotion, lighting, render_mode/reason, previous/next continuity, speech estimate and asset/production status. No actual asset selection or generated media.

## Hybrid plan
79 image_to_video, 69 lip_sync, 50 motion_2_5d. Provisional quota-driven allocation using dialogue and movement cues; not a rendering feasibility guarantee. Dialogue in non-lip-sync scenes requires offscreen/reaction staging or later reassignment. Multi-speaker scenes may require several shots. Exact camera, asset paths and prompt selection deferred to 3.D/3.E. All speech requires actual WAV verification.

## Carry-forward issues
All eight approved Phase 3.A warnings and all Phase 3.B QA notes remain binding; see original files unchanged. WARN-06: EP11 screenplay garden wedding conflicts with approved indoor LOC-11 MASTER; breakdown prioritizes indoor reference, pending staging acceptance. EP07-SC08 telephone only. EP08-SC18 lawyer quote as text; no ninth character. EP11-SC16/17 dialogue timing and SC18 five-second tribute need production review. Props are registry IDs, not verified individual reference images. Do not add legal conclusions, new story beats or generated media.

## QA
Run `python production/Phase-3.C/validate-scene-breakdown.py` from repo root. Existing screenplay validator and protected-source diff remain required. CI and owner UAT pending. Phase 3.D requires separate approval.
