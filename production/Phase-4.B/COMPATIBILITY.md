# Hardware compatibility matrix
Baseline: main 14b688e10a06ac4bb4b3f6023e3e52427d537266; Phase 4.A accepted six synthetic encoder tests. Windows 10, i7-6700HQ 4C/8T, 31.88 GiB RAM, Intel HD530 1GiB and AMD W5170M 2GiB. Neither supports NVIDIA CUDA. QSV/AMF hardware encoding is not neural inference capability.

| Candidate | CPU/GPU | RAM/VRAM | Disk | Decision |
|---|---|---|---|---|
| FFmpeg motion / text | CPU filters | Working buffers; actual peak unmeasured | No neural weights | Primary candidate; inspect filters/build |
| OpenCV / Pillow | CPU | Unmeasured | Package/native libraries; size unmeasured | Optional fallback |
| Blender | CPU rendering possible | Unmeasured | Installation/add-ons unmeasured | Deferred |
| Wan2.1 I2V 14B | CUDA-oriented upstream | FP16 parameters alone ~28 GB decimal; full pipeline greater | Exact selected artifact size unknown | Blocked hardware |
| LTX 2B v0.9 | CPU feasibility unverified | Full pipeline unmeasured; 2B FP16 parameters ~4GB decimal alone | Exact artifacts unknown | Rejected on rights |
| Wav2Lip | Not evaluated | Not evaluated | No download | Rejected on rights |
| SadTalker | CPU feasibility unverified | Unknown | Unknown | Deferred rights/runtime |
| MuseTalk 1.5 | Upstream V100 benchmark not transferable | Unknown full pipeline | Unknown | Blocked hardware and unresolved rights |

Do not treat parameter estimates as actual disk sizes or minimum RAM requirements. Source-backed research only, no installs or downloads. Existing FFmpeg 9.0.2 encoder benchmark is not filter or renderer qualification. C >=3 GiB, recommend >=5 GiB, D >=30 GiB, sequential, D-local temporary/cache/output; recheck at execution. No price estimate for unselected cloud services. Free software does not imply zero electricity or licensing compliance cost.
