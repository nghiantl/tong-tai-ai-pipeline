# Phase 4.A — Hardware and encoder qualification

Initial implementation, not accepted. No film inputs. No downloads or paid API. Inventory default; explicit --benchmark required. System free >=15 GiB and output free >=30 GiB required. Use Windows Settings > System > Storage > Temporary files; review categories individually, do not select Downloads or personal files blindly. Move personal files only after verifying backups. Never delete Windows system folders manually.

Run from repository:
```powershell
python production/Phase-4.A/qualify.py --out D:\AI-Models\phase4a-qualification
python -m unittest discover -s tests -p test_hardware_qualification.py -v
```
After resolving disk blocker:
```powershell
python production/Phase-4.A/qualify.py --out D:\AI-Models\phase4a-qualification --benchmark
```
Six synthetic 3-second tests at 25 fps: libx264, QSV, AMF at 720x1280 and 1080x1920, AAC stereo 48kHz. Each run gets unique directory and process-local TEMP/TMP/TMPDIR. FFprobe checks frame count, codecs, dimensions, duration; full decode check. GPU failures are recorded, not silently substituted. CPU profile proposed only if both sizes pass. Send qualification.json, not clips. No automatic deletion or production authorization.

Remaining: CPU utilization/peak RAM/VRAM instrumentation, independent report verifier, detailed evidence mapping and actual runtime UAT. CI unit tests are not hardware benchmarks. Main push CI cannot be verified through PR-only connector. Do not merge before acceptance.
