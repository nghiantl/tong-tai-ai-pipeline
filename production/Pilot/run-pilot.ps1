param([switch]$PrepareVoices)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..\..')
function Invoke-Checked {
    param([string]$Exe,[string[]]$ArgList)
    & $Exe @ArgList
    if ($LASTEXITCODE -ne 0) { throw "$Exe failed ($LASTEXITCODE)" }
}
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$font = 'D:\Download\NotoSerif-v2.015\NotoSerif\hinted\ttf\NotoSerif-Regular.ttf'
$license = 'D:\Download\NotoSerif-v2.015\OFL.txt'
if (!(Test-Path $font) -or !(Test-Path $license)) { throw 'Previously approved Noto font and OFL text required' }
Get-Command ffmpeg,ffprobe -ErrorAction Stop | Out-Null
Invoke-Checked 'py' @('-3.11','production/Phase-3.D/build-shot-list.py','--write')
Invoke-Checked 'py' @('-3.11','production/Phase-3.E/build-prompt-packs.py')
Invoke-Checked 'py' @('-3.11','production/Phase-3.F/build-dialogue-registry.py')
if ($PrepareVoices) {
    $config = 'voices.local.json'
    if (!(Test-Path $config)) { throw 'Existing locked voices.local.json required' }
    foreach ($n in @('06','07','08','09')) {
        Invoke-Checked 'py' @('-3.11','production/Phase-3.G/tts.py','--config',$config,'--episode','EP01','--line',"EP01-SC$n-DL01")
    }
}
$root = 'D:\Pilot-UAT'
New-Item -ItemType Directory -Path $root -Force | Out-Null
$out = Join-Path $root ('EP01-Pilot-V1-' + (Get-Date -Format yyyyMMdd-HHmmss))
Invoke-Checked 'py' @('-3.11','production/Pilot/render_pilot.py','--out',$out,'--font',$font,'--license',$license)
Write-Host "VIDEO: $out\EP01-Pilot-V1.mp4"
Write-Host "REPORT: $out\pilot-report.json"
