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
