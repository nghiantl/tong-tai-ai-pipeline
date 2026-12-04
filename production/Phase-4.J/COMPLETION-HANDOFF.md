# Phase 4.J completion handoff (current, supersedes historical preparation README status)

Owner accepted Stage A 12/12, A1 15/15, normalized bundled notices 4/4, static dependency UAT 15/15 and Windows prerequisites 5/5. Runtime archive remains quarantined. No actual installation, checkpoint acquisition, inference, image generation or production render has occurred. All460 blocked. PR remains Draft.

## Implemented tools
- commercial_rights_gate.py: exact base64 bytes, SHA256 and Git blob SHA1 checks for 14 pinned files; normalized oniguruma and utf8proc comparison; immutable Comfy archive pointer corroboration; independent frontend 36-package dependency closure.
- raw-rights-evidence.json / vendored-notice-excerpts.json / vendored-lineage-review.json: preserve notices and exact source identity; do not claim modified vendored headers match original when blobs differ.
- runtime_acquisition.py: A2 safe new-directory staging, exact archive and file hashes, CLI help/version smoke, A3 pinned model path and metadata. A2 approval digest null; rights gate denies.
- prepare.py verify-existing-model: existing safetensors only, exact size/hash/header verification. No downloader added.
- qualification_plan.py / benchmark_runner.py / windows_resource_guard.py: locked six cases, eight runs, CPU-only arguments, Windows job-object memory/timeout/disk guard, durable run evidence. Actual benchmark approval digest null.
- reference_trial_runner.py: separate explicit img2img trial selection, two initial strengths and optional reviewed correction. No adapter/inpainting or identity guarantee. Approval digest null.
- shot_candidate_runner.py: exact 12-shot measured plan, locked prompt/references, candidate budgets, cache identity, guarded CPU execution and approved FFmpeg Lanczos upscale. Shot approval digest null.
- qualification_evidence.py / final_review.py: measured benchmark and candidate byte/QA checks, offline owner review HTML, all SI64/QA200/UAT40 evidence verification. Never grant production or merge automatically.

## Next consolidated local action (metadata only)
After CI on the final head succeeds, run from repository root. No runtime launch, archive extraction, model or npm package acquisition. The public npm version API was unavailable through reviewer web access; direct CodeMirror release tags could not be resolved. One batch collects the 36 exact package manifests, checks their integrity fields against the locked pnpm file, and tries pinned source license text via gitHead. It does not prove shipped npm artifacts or actual embedded server payload. Missing source licenses remain visible.
```powershell
git pull --ff-only origin feat/phase-4j-shot-image-qualification
git rev-parse HEAD
py -3.11 production/Phase-4.J/commercial_rights_gate.py
$out = "D:\Phase4J-UAT\Final-Rights-" + (Get-Date -Format yyyyMMdd-HHmmss)
New-Item -ItemType Directory -Path $out
py -3.11 production/Phase-4.J/collect_frontend_rights.py --out "$out\frontend-rights-metadata.json"
if ($LASTEXITCODE -ne 0) { throw "Metadata collection failed" }
py -3.11 production/Phase-4.J/collect_frontend_rights.py --verify "$out\frontend-rights-metadata.json"
if ($LASTEXITCODE -ne 0) { throw "Metadata consistency verification failed" }
Get-FileHash "$out\frontend-rights-metadata.json" -Algorithm SHA256
```
Send only the resulting JSON. The offline verifier checks all 36 identities and lock integrities, embedded metadata and license bytes/hashes, source repository/revision/path binding, exact summary counts and denied authority flags. It checks consistency only, not publisher authenticity, legal clearance or actual embedded payload. Existing UAT need not be repeated. Owner confirmation of rights to the locked reference images and intended conditional model use is separate; do not infer it from previous UAT. Review exact remaining source and embedded payload uncertainties before requesting separately scoped A2 approval. A3, non-film benchmark, reference trials, 12-shot generation, and final acceptance each require distinct owner approval/evidence. No auto merge.

A2 proposed target D:\AI-Models\StableDiffusion\Runtime\master-1173-95bb623; only existing CPU ZIP 19,133,970 bytes and 25 files. Offline help/version only, no model. A3 only existing approved pinned 4,265,146,304-byte checkpoint on D. No CUDA, adapters or paid services. A2/benchmark/reference/shot command runners are deliberately locked until approval records and reviewed gates are committed. Synthetic tests do not establish actual Windows SD runtime behavior or visual quality.

## Owner-approved frontend artifact review — 2026-12-04
Metadata collection at dd75a0c is complete: 36/36 registry metadata entries match the lock, 10 pinned source notices independently corroborated, 15 further packages have release-tag corroboration only. See FRONTEND-METADATA-ACCEPTANCE.json. Do not repeat metadata collection. Owner explicitly approved only 36 exact npm artifacts, maximum 128 MiB, in-memory SHA-512 and notice review; no installation or execution. The approval is hash-bound in FRONTEND-ARTIFACT-APPROVAL.json. Neither reference rights nor model use acceptance was granted. On a network-enabled Windows machine, after CI succeeds, run from repo root:

```powershell
git pull --ff-only origin feat/phase-4j-shot-image-qualification
$evidence = "D:\Phase4J-UAT\Final-Rights-20261204-171522"
py -3.11 production/Phase-4.J/audit_frontend_artifacts.py --report "$evidence\frontend-rights-metadata.json" --out "$evidence\frontend-artifact-notices.json"
if ($LASTEXITCODE -ne 0) { throw "Frontend artifact audit failed" }
Get-FileHash "$evidence\frontend-artifact-notices.json" -Algorithm SHA256
```

Submit only frontend-artifact-notices.json. This report records actual package integrity, notice contents, root-license presence and download byte count. It is not proof of embedded frontend payload or commercial clearance. No runtime extraction, launch, model acquisition or inference authorized; all 460 remain blocked.

## Owner npm root-license audit accepted — 2026-12-04
Owner report frontend-artifact-notices.json (SHA256 734ddca2672218331cde5d9b3b7d306abc8ddad9888428b3d5f7fc6c7c2699f7) at d12bbca: 36/36 root licenses, 8,551,714 archive bytes, zero installed or executed packages. Reviewer checked all reported SRI strings against the pinned lock, decoded and checked all 36 notice SHA256 values; original archive bytes not retained for independent rehash. CI #196 passed both operating systems. See FRONTEND-ARTIFACT-ACCEPTANCE.json. Do not repeat completed metadata or root-license acquisition. TypeScript ThirdPartyNoticeText was missed by the original filename matcher; exact pinned source notice and Babel parser AUTHORS/LICENSE source records have now been retained, with package-byte correspondence still open. Matcher corrected for future use. Embedded server payload, unresolved vendored lineage, reference rights, and model-use acceptance remain open. No new authority inferred. Consider a separately approved CLI-only internal runtime scope (exclude server, no redistribution) to reduce unnecessary frontend execution exposure; this is a proposal, not clearance. No A2, A3 or inference authorized. All 460 remain blocked.

## CPU CLI-only scope approved — 2026-12-04
The owner approved internal CPU CLI-only use, no WebUI Server and no runtime redistribution. CLI-SCOPE-APPROVAL.json records this scope only, not A2 installation/execution, model or reference rights. cli_scope.py verifies the exact 25-member pinned archive, selects a prospective 22-member subset (sd-cli.exe, 17 DLLs including dynamic CPU variants, four bundled license notices), excludes sd-server.exe and both server startup scripts, rejects unexpected members/GPU imports and verifies the selected static dependency closure. A2 staging and all later existing-runtime checks now reject the server-containing installation. The original archive remains unchanged in quarantine. The actual selected list requires the owner's existing archive, not synthetic CI. The following read-only command produces a single JSON without downloading, extracting or launching anything:

```powershell
git pull --ff-only origin feat/phase-4j-shot-image-qualification
$archive = "D:\AI-Models\StableDiffusion\Downloads\Quarantine\sd-master-95bb623-bin-win-cpu-x64.zip"
$evidence = "D:\Phase4J-UAT\Final-Rights-20261204-171522"
py -3.11 production/Phase-4.J/cli_scope.py --archive "$archive" --out "$evidence\cli-only-subset.json"
if ($LASTEXITCODE -ne 0) { throw "CLI scope audit failed" }
Get-FileHash "$evidence\cli-only-subset.json" -Algorithm SHA256

```
Submit cli-only-subset.json after current CI succeeds; do not repeat the 36 npm package audit. CLI-only exclusion limits exposure, not proof that shared DLLs lack embedded frontend or other static code. Modified native source lineage and notices, owner reference and conditional model-use rights, and separate A2 approval still remain. No new execution or download authority. Production Lock 460 blocked, no auto merge.

## CLI subset audit accepted — 2026-12-04
Owner report CLI-SUBSET-ACCEPTANCE.json records the successful local read-only audit on eb170f3 (report SHA256 c77c07cdb7175c62b0cbb472ffae95a84cd687b86a2695524e22d667a12ee04c). CI #208 succeeded on Ubuntu and Windows, 44 steps each. The reviewer verified the uploaded report digest and recalculated the 9-binary CLI static closure, 19 external imports, zero excluded-member imports, 18 included binary hashes matching report rows, 4 notice matches, 22 selected files totaling 49,538,673 bytes and 3 excluded files. Original ZIP bytes were not independently rehashed by the reviewer. The exact 25-member inventory is now enforced by the CLI plan and downstream runtime verifier. Do not repeat npm or CLI subset audit. CLI-NATIVE-SOURCE-REVIEW.json preserves pinned target definitions and vendor attribution: generated frontend header is server-private at source level; ZIP objects, onig and utf8proc are included in native target definitions. Modified headers differ from upstream even after newline normalization. Source comparison is not a release linker map or exact ancestry proof. Remaining gates: complete native notice/rights review, owner reference rights and conditional model provenance acceptance, separately approved A2 installation and offline smoke. No install/model download/inference/render performed or authorized. Production Lock remains 460 blocked. No automatic merge.

## Reference commercial rights confirmed — 2026-12-04
Owner explicitly confirmed commercial use rights for the 204 locked reference images only. model-provenance-review.json records the affirmation and immutable Phase 3.A asset registry Git blob 590a103dbcf10c0fae0f10b43a330367a604670e, verified identical to main base 52cff7db77d80f56e6a0a0b10dcec631224603bd. The gate checks normalized registry bytes, unique asset IDs and paths, and exact approval scope. This is owner attestation, not independent legal-title verification. Historical CLI scope approval remains unchanged. CI #213 on b122f99 passed 44/44 steps on both Ubuntu and Windows. No new local UAT required for this confirmation. Model provenance/use acceptance and A2 install/offline smoke authorization are still absent, native source/notice limitations remain, and A3 and all later inference/render steps remain blocked. No changes to the 204 assets or Production Lock. Do not request the reference rights confirmation again for this unchanged registry. No auto merge.

## Conditional SD1.5 owner acceptance — 2026-12-04
Owner accepted the pinned SD1.5 checkpoint provenance, SHA256 corroboration, original publisher authentication limitation and CreativeML OpenRAIL-M conditions for the internal fictional film. Recorded separately from reference rights and A2 authorization. CI #217 on cb34f88 succeeded. No checkpoint bytes acquired or independently verified locally; no model download, installation, inference, rendering or redistribution authorized. Native runtime notice and lineage limitations and separate A2 approval remain outstanding. Production Lock remains 460 blocked; no auto merge.

## A2 owner requested completion — 2026-12-04
Owner request "Hoàn thiện bước A2 luôn" follows the explicit A2 scope in the preceding turn. A2-APPROVAL.json is bound to the exact CPU archive and CLI. A2-NATIVE-NOTICES.json preserves six pinned core and codec license/patent texts; audit_a2_native validates these and five pinned target/source files, existing raw rights evidence, and the exact CLI subset. This is a limited internal installation and help/version smoke assessment, NOT a finding of full commercial clearance, a complete binary SBOM, or exact modified source ancestry. Preserve all notices in the repository and the original quarantine archive; no redistribution. No server, model download, inference or render. The benchmark gate separately requires full commercial clearance and later acceptance records. The A2 code is ready for CI and local validation, not an assertion of a successful real install. After final CI passes, pull and physically disconnect the network; run:

```powershell
$out = "D:\Phase4J-UAT\A2-" + (Get-Date -Format yyyyMMdd-HHmmss)
New-Item -ItemType Directory -Path $out
py -3.11 production/Phase-4.J/runtime_acquisition.py install --out "$out\a2-install.json"
if ($LASTEXITCODE -ne 0) { throw "A2 installation failed" }
py -3.11 production/Phase-4.J/runtime_acquisition.py smoke --offline-confirmed --out "$out\a2-smoke.json"
if ($LASTEXITCODE -ne 0) { throw "A2 offline smoke failed" }
Get-FileHash "$out\a2-install.json","$out\a2-smoke.json" -Algorithm SHA256

```
Submit the two JSON reports after reconnecting. Installation must never overwrite a target; if the target already exists, report the error rather than delete it. CI #220 on 91fe617 passed 44/44 steps per OS. All 460 remain blocked; no automatic merge.

## A2 preflight hotfix — 2026-12-04
Owner installation attempt at 70d81d9 stopped before extraction at fresh hardware preflight. Exact failed resource was not included in the old error. A2 now has a dedicated conservative policy: x64 Windows with AVX2, system disk reserve 3 GiB, D drive free at least 1 GiB plus 49,538,673 bytes, total RAM 4 GiB, available RAM 2 GiB. These thresholds are engineering limits for CLI extraction and help/version only, not measured inference suitability. The read-only `runtime_acquisition.py preflight` mode reports actual bytes, minimums, stage-specific findings and the original full-pipeline findings, and install/smoke retain fresh checks and include preflight evidence. All later full-pipeline thresholds remain unchanged. CI #226 passed on the preceding commit. The new tests cover boundaries and the separation of A2 from full pipeline checks. No approval escalation or auto merge. Retry only after CI of the hotfix passes and physically disconnect the network before installation and smoke. If any A2 threshold still fails, report the new findings rather than bypassing them.

## A2 measured acceptance — 2026-12-04
A2-ACCEPTANCE.json records the two actual owner-uploaded reports, their exact SHA256 and byte sizes, verified 22 installed members, three excluded server members, successful offline help/version exits, expected runtime commit 95bb623, and CI #229 (44/44 steps each OS). The prior resource error was due to available RAM below 8 GiB; A2-specific preflight passed both runs. A2 is accepted, no reinstall or repeat smoke needed. Full pipeline resource check remains unmet until available RAM reaches 8 GiB, and later inference gates remain closed. Owner attests offline status; reviewer did not independently inspect the local machine. Next A3 requires separate explicit authorization for one pinned 4,265,146,304-byte safetensors checkpoint from the approved mirror, stored on D drive, verified by exact SHA256 and header, no loading/inference or render. Existing prepare.py verify-existing-model is read-only. No model download authorized or performed; no full commercial clearance claim. All 460 shots remain blocked; no auto merge.

## A3 owner-approved acquisition — 2026-12-04
A3-APPROVAL.json binds the explicit owner approval to the exact single checkpoint revision, size, SHA256 and D destination. model_acquisition.py checks A2 acceptance and owner rights records, preserves the original full pipeline policy, reserves 3 GiB system disk and at least 40 GiB D before a new download, 30 GiB D after acquisition. No inference RAM requirement for the streaming download. Uses HTTPS with constrained Hugging Face redirect destinations, no credentials, no external upload, no third-party package installation; streams at most the exact approved file size, validates SHA256 and the safetensors header/offsets before moving into the model directory. Existing correct file can be verified without redownload; existing incorrect file or failed staging directory is not overwritten. A failed transfer leaves .a3-staging for diagnosis; report the error before retrying. No model loading, inference, production rendering or redistribution authorized. After CI passes, while connected to the Internet:

```powershell
git pull --ff-only origin feat/phase-4j-shot-image-qualification
git rev-parse HEAD
$out = "D:\Phase4J-UAT\A3-" + (Get-Date -Format yyyyMMdd-HHmmss)
New-Item -ItemType Directory -Path $out
py -3.11 production/Phase-4.J/model_acquisition.py download --out "$out\a3-checkpoint.json"
if ($LASTEXITCODE -ne 0) { throw "A3 acquisition failed" }
Get-FileHash "$out\a3-checkpoint.json" -Algorithm SHA256

```
Submit only the JSON report, not the checkpoint. A3 acceptance awaits actual owner-machine evidence. Full commercial rights review and later inference/resource qualification remain separate. Production Lock 460 blocked; no automatic merge.

## A3 measured acceptance — 2026-12-04
A3-ACCEPTANCE.json records the actual owner-uploaded 1034-byte report SHA256 bc8bc4806969d6ea15413e64a79e4646db35b07be599b8f415c0fd617788498a, exact approved checkpoint bytes and digest, 1145 validated tensors, measured download and verification 250.016 seconds, and CI #236 (44/44 per OS). System and D disk reserves passed before and after acquisition. No need to download again. Report integrity was independently checked, not the checkpoint itself or owner machine. The model was not loaded. A3 acceptance does not permit inference or rendering. Before benchmark, retain the original 8 GiB available RAM minimum and resource guard; close unnecessary programs and recheck. Benchmark requires separate owner authorization for 6 cases / 8 runs of a neutral non-film ceramic cup test, offline CPU, no reference images or film shots, and completion of the scoped runtime rights assessment. Native exact modified source lineage and complete binary SBOM limitations remain; do not claim full commercial clearance. Production Lock 460 blocked; no auto merge.

## CPU benchmark owner approval and scoped review — 2026-12-04
CI #240 passed both operating systems on accepted A3 head. BENCHMARK-RIGHTS-REVIEW.json records the limited internal neutral cup-image assessment, exact evidence Git blobs and unresolved provenance/SBOM limitations. BENCHMARK-APPROVAL.json binds the owner's 6 cases / 8 runs, offline CPU, 24 GiB job memory and 1800 seconds per run. Benchmark gate verifies pinned rights review, A2/A3 evidence and notices, and uses explicit --backend cpu. Full commercial clearance remains false; reference and film candidate gates independently require full rights review. A persistent attempt marker prevents starting another full eight-run attempt without review. The runner verifies local model and runtime again, checks full resource preflight before every run, reports progress and saves measured results. No model loading has been performed by CI. Before executing, close unnecessary programs to obtain at least 8 GiB available RAM. After the latest CI passes, pull while connected:

```powershell
git pull --ff-only origin feat/phase-4j-shot-image-qualification
git rev-parse HEAD
py -3.11 production/Phase-4.J/prepare.py preflight --path D:\AI-Models

```
Only after preflight passes, physically disconnect Internet and run:
```powershell
$out = "D:\Phase4J-UAT\Benchmark-" + (Get-Date -Format yyyyMMdd-HHmmss)
py -3.11 production/Phase-4.J/benchmark_runner.py run --out "$out" --offline-confirmed
if ($LASTEXITCODE -ne 0) { throw "Benchmark failed; preserve evidence and report error" }
Compress-Archive -Path "$out\*" -DestinationPath "$out.zip"
Get-FileHash "$out.zip" -Algorithm SHA256

```
Submit the ZIP of the report, 8 logs and 8 neutral benchmark images only, not the runtime, reference assets or model. On failure, retain report/logs and attempt marker, do not delete or automatically rerun. No production or reference inference, no auto merge, all 460 shots blocked. Measured runtime acceptance awaits actual evidence and target checks.

## Benchmark Windows environment hotfix
Owner preflight at 48a9251 passed (available RAM 10,439,962,624 bytes), but runner failed at env["SystemRoot"] before creation of attempt marker or launch. Python Windows os.environ is case-insensitive, unlike a copied dict. Normalize and validate SYSTEMROOT and SYSTEMDRIVE, use shared offline_env in benchmark/reference/shot runners, preserve offline flags, D temp, restricted PATH and resource guard. Regression fixtures cover uppercase, mixed case, missing/conflicting values. CI #246 passed on prior head; hotfix CI required before retry. No benchmark run consumed by this error; retain existing approval and do not delete any attempt marker. Retry the existing instructions after pulling and fresh preflight. All production/reference gates remain unchanged.

## Benchmark interruption at B04 — 2026-12-04
Owner console at 81b05f2: B01-1 completed 98.59 s, B02-1 695.38 s, B03-1 497.7 s. B04-1 returned from process/resource checks but failed strict PNG IHDR format validation. Exact actual dimensions/color type are not yet available. Do not assume a width rounding cause, relax image dimensions, fabricate measurements, or repeat already consumed runs. Keep the original workspace, report, PNGs/logs and persistent attempt marker. Collect the failed workspace as a ZIP for independent review. Later B05 and three B06 repetitions remain unstarted. Improve PNG format error detail while preserving strict validation. CI #250 passed on 81b05f2; no production or reference inference and no merge. A continuation must bind the existing measured prefix, preserve actual artifacts and stay within approved eight-run scope; any changed benchmark settings or additional run requires explicit review and authorization. Performance targets may be unmet even if processes and PNGs eventually validate.

## B04 measured evidence and bounded continuation
Owner archive Benchmark-20261204-221913-partial.zip, 1589092 bytes, SHA256 d1f3b8cbae02758b0315eb96f3b00ce3b1463be3fb358865e0bd42ef8425f461: four logs hash-match report; all four PNGs decode successfully; B04 is 448x768 RGB8 instead of requested 432x768, exit zero, 976.094 seconds, exceeding 600-second target. B02/B03 PNGs have identical SHA256. B04 image hash was absent in original failed report; new prefix acceptance binds actual uploaded bytes without claiming original report contained that hash. Resource checks passed all four. Full qualification remains failed; measurement completion is not qualification. Original settings and eight-run budget unchanged; no cropping or resampling to disguise mismatch. BENCHMARK-PARTIAL-ACCEPTANCE.json pins report and artifacts. Resume mode verifies exact original attempt marker, report bytes, all four artifact pairs and existing workspace; preserves original report in benchmark-interrupted.json and claims exclusive resume marker before running only B05-1 and B06-1/2/3. Explicit observed 448x768 for requested 432x768 is recorded as dimension_target_met=false, with full PNG validation at actual dimensions; other unexpected dimensions still rejected. Combined targets_met remains false if either time or dimensions fail. Strict production PNG checks remain unchanged. After latest CI passes, pull, check preflight, disconnect Internet and run:

```powershell
$out = "D:\Phase4J-UAT\Benchmark-20261204-221913"
py -3.11 production/Phase-4.J/benchmark_runner.py resume --out "$out" --offline-confirmed
if ($LASTEXITCODE -ne 0) { throw "Benchmark continuation failed; retain artifacts" }
Compress-Archive -Path "$out\*" -DestinationPath "$out-complete.zip"
Get-FileHash "$out-complete.zip" -Algorithm SHA256

```
Submit ZIP even if targets_met=false. If execution interrupts again, preserve logs and both markers; no automatic repeated resume. No film/reference generation, no merge, all 460 production shots blocked.
