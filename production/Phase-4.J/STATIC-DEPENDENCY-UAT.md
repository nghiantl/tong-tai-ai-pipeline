# Static PE dependency audit — local UAT

Scope: DEP-01 through DEP-15. A1 quarantine archive only. No extraction, installation, executable launch, additional downloads, inference or production render. All460 remain blocked.

Run after latest PR CI succeeds, from repository root:

```powershell
git pull --ff-only origin feat/phase-4j-shot-image-qualification
git rev-parse HEAD
$file = "D:\AI-Models\StableDiffusion\Downloads\Quarantine\sd-master-95bb623-bin-win-cpu-x64.zip"
py -3.11 -m unittest discover -s tests -p test_runtime_dependency_audit.py -v
py -3.11 production/Phase-4.J/runtime_dependency_audit.py --path "$file"
```

Expected: binary_count19 (17 DLL,2 EXE), all AMD64 PE32+, four normalized notice matches. Import lists may be empty for particular files; inspect actual results, do not predeclare no GPU or missing libraries. Unknown imports, MSVC and OpenMP are findings to review, not an automatic install approval. CLI closure is static only; CPU plugin dynamic loads and statically linked vendored code are not captured. System candidate classification is not evidence of OS availability. A1 raw notice hash mismatches remain preserved.

| ID | Acceptance for audit tooling (not runtime clearance) |
|---|---|
| DEP-01 | Exact pinned archive verified |
| DEP-02 | All 19 PE headers parsed, malformed fixture rejected |
| DEP-03 | All 19 AMD64 PE32+ |
| DEP-04 | Normal imports reported per binary |
| DEP-05 | Delay imports reported per binary and fixture |
| DEP-06 | Internal edges and closure computed |
| DEP-07 | System candidates classified, actual OS availability pending |
| DEP-08 | MSVC imports listed, prerequisites pending |
| DEP-09 | OpenMP imports listed, prerequisites pending |
| DEP-10 | GPU imports listed; findings explicitly reviewed |
| DEP-11 | CLI closure reported |
| DEP-12 | Separate server closure reported, no execution |
| DEP-13 | Vendored evidence and unresolved notices documented; rights not cleared |
| DEP-14 | Four raw and normalized bundled notice hashes rechecked |
| DEP-15 | Readiness report denies installation, inference and render; 460 blocked |

Export JSON using Out-File UTF8. Send full JSON and regression output, not the runtime ZIP. Do not mark actual commercial clearance, dependency availability, dynamic backend qualification or A2 acceptance as PASS. If parser errors, send exact traceback and stop. No manual alteration of archive or validator.
