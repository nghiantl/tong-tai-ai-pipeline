# Acquisition metadata recovery — no binary/model downloads

Pinned model card https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5/raw/f03de327dd89b501a01da37fc5240cf4fdba85a1/README.md declares CreativeML OpenRAIL-M, research intended use and mirror non-affiliation. Its linked license is https://huggingface.co/spaces/CompVis/stable-diffusion-license ; repository listing https://huggingface.co/spaces/CompVis/stable-diffusion-license/tree/main contains license.txt at abbreviated revision 14d42d0. Need full revision, raw bytes, hash, review of intended film use and redistribution conditions; do not infer clearance from declaration. Official runtime release https://github.com/leejet/stable-diffusion.cpp/releases/tag/master-1173-95bb623 shows verified short commit95bb623 and11 assets, but asset list and API inaccessible in research session. Candidate archive name from prior third-party listing is not official verification. Exact runtime source license, bundled DLL/submodule notices and provenance remain unresolved.

## Owner metadata-only evidence (not approval to download binary)

After CI passes, run in PowerShell at repo root. These three requests retrieve JSON metadata only, not assets. No token needed for public API; do not send token or cookies. Stop on errors; do not substitute other releases or checksum.

```powershell
git pull --ff-only origin feat/phase-4j-shot-image-qualification
$out = "D:\Phase4J-UAT\Acquisition-Metadata"
New-Item -ItemType Directory -Force -Path $out
$api = "https://api.github.com/repos/leejet/stable-diffusion.cpp"
$h = @{ Accept = "application/vnd.github+json"; "X-GitHub-Api-Version" = "2022-11-28" }
Invoke-WebRequest -UseBasicParsing -Headers $h -Uri "$api/releases/tags/master-1173-95bb623" -OutFile "$out\release.json"
Invoke-WebRequest -UseBasicParsing -Headers $h -Uri "$api/commits/95bb623" -OutFile "$out\commit.json"
Invoke-WebRequest -UseBasicParsing -Headers $h -Uri "$api/git/ref/tags/master-1173-95bb623" -OutFile "$out\tag.json"
py -3.11 production/Phase-4.J/acquisition_metadata.py --release "$out\release.json" --commit "$out\commit.json" --tag "$out\tag.json"
```

Send the three public metadata JSON files and console output (no credentials). The verifier checks consistency only, not authenticity of arbitrary local JSON. Annotated tag references require additional dereference and review; missing publisher digest blocks acquisition. Total model+runtime bytes reported only when exact metadata passes; license/dependency bytes and total acquisition remain null until reviewed. No download or inference authorization is changed. Do not download checkpoint, ZIP runtime, adapters, or execute any binary. Separate explicit approval after exact file list and rights review. Actual bundled dependency rights may require a separately approved quarantined inspection step before installation; if source/packaging evidence cannot establish dependency inventory, keep execution denied.
