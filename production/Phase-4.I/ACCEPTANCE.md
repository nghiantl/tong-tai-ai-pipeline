# Phase 4.I.1–4.I.7 — Owner acceptance (research and planning only)

Owner explicit approval 2026-12-03: BR-01–55, 180 QA criteria, Local UAT30/30, local regression29/29, 204 reference asset hashes,169 approved Final WAV hashes,460 blocked shots,459 visual image requirements,12 qualification samples,8 pilot shots/750 frames, independent validator errors0, archive integrity PASS. Research/planning only, no actual renderer or commercial clearance. PR24 baseline 3a002b76a21f7efda67f00b39c18826fa6b4bb8d; measured code head bb2dd01b14f3a3c2d66826390180e0c7f927df0f.

## Measured local evidence
Owner Python3.11 regression29/29 in0.095s. Conditional fixture integration test returns without exercising fixture if absent; actual source-derived fixture exercised separately in CI. Owner C7.86GiB/D81.40GiB; historical registry C10.28/D81.56GiB, re-budget before any installation. Rename-Item failed because output directory did not exist; harmless, subsequent planner and independent validator succeeded.
Phase3H timing verifier validated169 lines,70 lip lines,460 shots, errors0. Approved Final Audio verifier verified169, preserved WAV+metadata163, corrected6, originals unchanged169, owner_review_pass169, WAV seconds434.39, errors0. Measured manifest digest 4ec627c07047cf1db1690e23374948ac7fb84855bba154883e08d3848c13116e; queue 1f58ea8841c9e1bccf843179b43655d7fc3886df8243de165a732ae1b8e23955; registry 3c64c43dd83fdb1d7f74c55f3fbc35ecadbb937666c06ff77592fec060fedc02. Owner planner and independent validator check 204 actual asset bytes and169 actual WAV hashes. Independent validator errors0,10 reports,460 shots,459 visual shots,169 audio links,12 sample shots,750 pilot frames,460 blocked,0 ready, authorization false. Archive contains no asset/WAV bytes, so local byte checks are owner runtime evidence, not reviewer rehash of media.

## Archive audit
Reopened Phase4I-UAT-20261203-214628.zip in this acceptance turn, 130241 bytes, SHA256 e2da5db8c1e403208e2ae41da50b13ebc72b1adbf9553ea349d311f51010e858 matches owner. CRC clean; exactly10 JSON files parsed. Rechecked 460 unique blocked IDs,460 dependency rows exact against blocker records,459 unique visual IDs and image paths,459 source input keys and techniques against blockers, all image approvals false/hash null; 109 distinct referenced asset IDs (not a change to 204 registered assets). All12 distinct samples and eight pilot rows match image inventory input keys/prompt digests/techniques; eight pilot IDs subset of sample IDs. Contiguous0–30s,750 frames, three audio windows inside assigned shots; title prompt canonical SHA256 recomputed and heart retained. Policy equals readiness policy. Archive audit verifies internal consistency, not independent reconstruction from all original media/source manifests.

| Report | SHA256 |
|---|---|
| authorization-policy.json | 2f629d8fc33d5fe9f84fa917ad5b5ed20f123c97d5c599e64748b70cfc109695 |
| blocker-registry.json | c50c3ac275ef3426ee95a1d9e8e490a5a02606d595c54cb7e37c6c93a08822ec |
| dependency-matrix.json | f0d418d9731de9067a92ac73232114aa3be703c3ca6caa63d351fde81a4eca57 |
| hardware-budget.json | 8f6af8782a809f593e546e06d79ab2153e5f8dd5e6c126d3afc6236ec179c6d8 |
| image-qualification-plan.json | bb2f765e99ca51314b0ab33d4ff4323ef742d778c84a87ea69561a600d3e9973 |
| pilot-manifest.json | b6d394280e7adbe5efb1ba6d0527d1bb608f20f0023d7d0078656f7102083777 |
| readiness-report.json | 8b3173b05dbe8d0da46c0d718be120d5b032adff2aa0a879a130c8806ab59ba7 |
| shot-image-inventory.json | ab3895f0714a820ed36f4cf7d2c42c78619d30ea3d45dda9293e7929d6d7827a |
| title-binding.json | 789f6aee8e8acf3682216fe22707d4926f9c7b35502298c410984f84d6e826ea |
| typography-resolution.json | 0fc766866e57fdd8771c2ecb7d4b2d7936e447cd70fd83f9af686cb8b0f817fa |

## Pilot and qualification samples
EP01 0–30s, SC01–03, 8 shots: SC01-SH01 lip0–5, SH02 motion5–10; SC02-SH01 motion10–11, SH02 lip11–17, SH03 motion17–20; SC03-SH01 I2V20–22, SH02 I2V22–26, SH03 I2V26–30. 225 motion/275 lip/250 I2V frames at25fps. Additional samples EP01-SC05-SH01 motion, EP01-SC05-SH02 I2V, EP01-SC07-SH02 lip, EP01-SC06-SH02 lip. 4 samples per route; all 12 distinct. No images approved.
Pilot audio:
- EP01-SC01-DL01 VOICE-04 0.4–3.86s SHA256 97d6d6d1c4df1a506c68eefe453094f75ce33257883e6bb4c3364db1a0dc80c7
- EP01-SC02-DL01 VOICE-02 11.7595–15.5895s SHA256 5422a1bb8c5b3ae03a2e0993120b61cc4e0199a5410383493c41e966831e1d97
- EP01-SC03-DL01 VOICE-02 22.8–24.5s SHA256 a9e19c1c2a944fb73bbc419d1fe5e276b97a8bc5da2cb8a6b0721f9111bb4144
Total audio8.99s. Original ending EP11-SC18-SH02 175–180s,125frames, exact Unicode ❤️ U+2764 U+FE0F remains. Noto Emoji proposed, asset/revision/hash null, no visual qualification. Existing Noto Serif and OFL hashes recorded, not independently authenticated again.

## Verified CI127
Run47127022253 on measured head bb2dd01. Ubuntu job144326124714: full263 tests in1.288s; post-build29 tests in0.905s. Windows job144326124000: full263 tests in1.882s; post-build29 tests in1.426s. Both40/40 steps successful, all previous tests and protected directories through4H, independent validator errors0,10 reports,460 blocked,459 visual,169 audio links,12 samples,750 pilot frames,0 ready, authorization false. Synthetic manifest b3427f0476eb48c28b054130f52e1458aab0147f0c06186c270f87f1539b6f85; queue33ee6d1fcc04312184298bc348ef6df9fa72cacde4ca0d13a6f7582e0196d484; same registry as local. Fixture actual WAV hashes checked0. Source-derived fixture mutation tests executed post-build. No actual model inference in CI.

## Scope and reservations
All13 candidates remain commercially uncleared, runtime unqualified, unpinned; download sizes/peak RAM/VRAM/benchmark null. SD1.5 CPU stable-diffusion.cpp research priority, IP-Adapter and ControlNet conditional; LTX098 CPU research priority, LTX09 and Wav2Lip public rejected, SadTalker CPU portrait research priority, not general video lip-sync equivalence. Exact weights/dependency rights and actual hardware compatibility remain unresolved. Proposed24GiB RAM cap, C3/D30 floors, single task, I2V3s/3600s proposed ceiling, two-frame lip tolerance are planning targets, not measurements. No live CPU/Vulkan qualification, no new images or media, no emoji asset acquisition, no production throughput estimate. Research acceptance covers documented review plans, not completed visual, phoneme, or runtime tests. BR mapping uses QA ranges; cache design remains conceptual (hash binding, no image generation cache implementation), no actual upscale benchmark. Source URLs not exact revision pins. No external upload or paid service authorization. Production Lock preserved:204 assets,8 voices,169 Final WAV,11 episodes,198 scenes,460 shots,1980s,295 motion/94 I2V/70 lip/1 title. All460 blocked, zero ready, all permission flags false, ETA null. No auto merge, downloads, media generation, technique changes, new costs, Phase4.E.4, Phase4.F.4 or Phase5.

## Closure
qa-checklist.json maps all55 BR and180 QA and30 owner UAT. 54 BR and178 QA accepted within planning scope; BR55, QA179/180 await final acceptance-head CI. All30 UAT accepted on measured code head. Acceptance commits documentation only. Record final CI closure in PR description without creating an untested commit. Keep draft until both OS pass.
