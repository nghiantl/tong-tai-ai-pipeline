# Hardware and resource planning — PR-18

Owner-reported baseline (not fresh probe): Windows 10 Pro, Intel i7-6700HQ 4 cores/8 threads, RAM about 32 GiB, Intel HD 530 1 GB and AMD FirePro W5170M 2 GB, C: previously 5.30 GB free and D: 84.78 GB free. Recheck before rendering. CPU-based motion 2.5D and overlays are the first candidates for Phase 4; GPU support, codecs, drivers and actual throughput are not qualified. Do not assume CUDA on AMD/Intel. No provider, model download, purchase or API call authorized in Phase 3.I. I2V and lip-sync remain blocked until a compatible, rights-cleared renderer is tested; CPU fallback may be slow.

Storage planning: final 33-minute output at assumed 8–12 Mbit/s video is approximately 1.98–2.97 GB before audio/container overhead; intermediates and retries can be much larger. At 1080x1920 RGB8, one uncompressed frame is 6,220,800 bytes; 30 fps uncompressed for 1980 seconds is about 369.5 GB. Do not retain full raw frame sequences; use bounded per-shot staging, then validated encoded outputs. No measured render speed, cost or minimum free-space guarantee yet.

Local PowerShell inventory (read-only):
```powershell
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors
Get-CimInstance Win32_ComputerSystem | Select-Object TotalPhysicalMemory
Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM,DriverVersion
Get-PSDrive -PSProvider FileSystem | Select-Object Name,Used,Free
Get-Command ffmpeg,ffprobe -ErrorAction SilentlyContinue | Select-Object Name,Source
```
Phase 4 gate: select renderer, verify license and hardware compatibility, test representative short shots for all four techniques, measure wall-clock time, RAM/VRAM, disk and visual quality. No automatic transition from blocked to runnable in this phase.
