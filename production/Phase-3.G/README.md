# Phase 3.G — Offline TTS
SDK reference: https://github.com/pnnbao97/VieNeu-TTS/blob/main/README.vi.md
Use documented v3nano CPU ONNX mode, 24 kHz. Preview model; quality and actual SDK version must be verified locally. Do not assume eight suitable presets or commercial rights. No automatic substitution.
## Windows
Run from repo root in PowerShell; select a published SDK version supporting v3nano:
```powershell
.\production\Phase-3.G\setup-windows.ps1 -Version YOUR_VERSION
python production/Phase-3.D/build-shot-list.py --write
python production/Phase-3.E/build-prompt-packs.py
python production/Phase-3.F/build-dialogue-registry.py
.\.venv-tts\Scripts\python.exe production/Phase-3.G/audition.py --prepare-online
.\.venv-tts\Scripts\python.exe production/Phase-3.G/audition.py --character CHAR-01 --preset "Minh Quân"
```
First command with prepare-online permits model download; disconnect network for subsequent audition and synthesis to independently verify offline operation. Audition two original lines per candidate; compare all eight voices, confirm licensing, then fill a local config copied from voices.example.json with distinct preset names, approved=true, rights_confirmed=true, installed SDK version in engine_revision, optional speed 0.85–1.15. Do not commit local configs or audio. 
```powershell
.\.venv-tts\Scripts\python.exe production/Phase-3.G/tts.py --dry-run
.\.venv-tts\Scripts\python.exe production/Phase-3.G/tts.py --config voices.local.json --episode EP01
```
Omit episode for full batch, use --line for one line, --force to regenerate. Run one process at a time. Cache verifies WAV hash and config key. WAV must be PCM16 mono 24kHz. Speed uses documented Nano parameter; emotion is metadata only; no invented emotion control or injected tags. Timing overshoot is reported, never truncates. CI tests synthetic WAV validation and dry-run only, not actual synthesis. Model weights are not hash-locked yet. Local audition, offline smoke test, model license, CPU performance and actual emotion evaluation remain mandatory before production.

## Approved production voice mapping (2026-11-30)
Owner approved eight distinct presets in voices.approved.json and confirmed 32 audition WAVs generated while disconnected. SDK 3.8.4 and snapshot aba295eb96a6fa6003ebe417cc1f2802a7adc1dc are the tested baseline. Publisher's model card explicitly permits monetized/commercial generated audio and states consent for shipped presets: https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Nano/blob/a239fbfe19ca572f1d5f4316521806ddacc0b279/README.md . This is publisher evidence, not independent rights-holder verification. Preserve notices when redistributing licensed artifacts. No custom voice cloning.
Copy voices.approved.json to voices.local.json, then run lock-model.py --config voices.local.json --model-folder <actual snapshot folder>. The local manifest is not a proof of which model files the SDK opened; verify SDK model resolution separately. Do not commit machine paths or audio. Generate registries with installed Python 3.11 (venv not required when SDK already installed). Run tts.py --config voices.local.json --episode EP01 twice; expect 16 generated then 16 cached on a clean output directory. Test corruption recovery with backup of one WAV. Emotion remains metadata only. UAT G5-G10 pending. Do not merge.
