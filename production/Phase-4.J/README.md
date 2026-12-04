# Phase 4.J — Stage A preparation UAT (no acquisition or inference)

Baseline: PR24 merge 52cff7db77d80f56e6a0a0b10dcec631224603bd. Main push CI130 succeeded. Full Phase4J plan SI01–64, QA200 and UAT40; current delivery is only preparation tooling, not full Stage A installation or Phase4J qualification. Production460 remains blocked. All download/inference/render flags false.

## Candidate files — NOT an approved download list

SD1.5 repository stable-diffusion-v1-5/stable-diffusion-v1-5, revision f03de327dd89b501a01da37fc5240cf4fdba85a1, v1-5-pruned-emaonly.safetensors, 4265146304 bytes, SHA256 6ce0161689b3853acaa03779ec93eafe75a02f4ced659bee03f50797806fa2fa. Published LFS metadata only, actual bytes not acquired. Candidate URL in download-policy.json. Mirror provenance and exact license text/hash still unresolved. CreativeML OpenRAIL-M conditional commercial use; no clearance granted.
Runtime candidate master-1173-95bb623, sd-master-95bb623-bin-win-cpu-x64.zip. Filename from third-party listing; official asset metadata, full commit, exact archive digest/size, dependencies and rights still missing. Do not download it now. MIT core declaration does not establish all bundled rights.
IP-Adapter, vision encoder, ControlNet, FaceID and upscaler deferred. No automatic downloader, extraction, executable launch, model inference or image creation implemented. Existing-file audits are read-only and cannot authorize execution. Archive structural audit is not publisher authentication. No CUDA.

## UAT on Windows (after both CI jobs pass)

```powershell
cd D:\Download\NgheThuatSong\tong-tai-ai-pipeline
git fetch origin
git switch feat/phase-4j-shot-image-qualification
git pull --ff-only origin feat/phase-4j-shot-image-qualification
git rev-parse HEAD
git status --short
py -3.11 production/Phase-4.J/prepare.py validate
py -3.11 production/Phase-4.J/audit_preparation.py --phase4i phase4i-local
py -3.11 -m unittest discover -s tests -p test_shot_image_qualification.py -v
py -3.11 production/Phase-4.J/prepare.py preflight --path D:\AI-Models
```

Check each exit code immediately. Expected audit errors0, candidate_files2, samples12, pilot_coverage8, visual_requirements459, blocked460, runtime_lock_complete=false and all authorization false. Regression 25 methods; one fixture test may skip locally when phase4i-ci absent; CI repeats after fixture creation. Preflight needs existing D drive directory, AVX2, total RAM >=28GiB, available >=8GiB, system free >=3GiB, D free >=40GiB (30 reserve +10 acquisition budget). These are preflight thresholds, not runtime measurements or proof of fit. If any finding exists, report it; do not bypass it or download anything. Prior 204 image and169 WAV integrity evidence comes from Phase4I measured UAT and inherited CI; this audit is cross-report binding only, not fresh media byte verification.

## Evidence
Send HEAD, git status, complete test output, validation/audit/preflight JSON, and explicit results for the 12 Stage A preparation UAT items in qa-checklist.json. Report skipped tests separately. No model ZIP or image required. Do not claim 40/40 full-phase UAT. No actual runtime archive verification, rights clearance, runtime installation, offline inference or image generation has occurred. Separate approval required after exact metadata/rights and resource budget are reviewed. No auto merge, Phase4E4/F4 or Phase5.
