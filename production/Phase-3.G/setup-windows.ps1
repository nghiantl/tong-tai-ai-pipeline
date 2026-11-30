param([Parameter(Mandatory=$true)][string]$Version)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '../..')
py -3.11 -m venv .venv-tts
if ($LASTEXITCODE -ne 0) { throw 'venv failed' }
& .\.venv-tts\Scripts\python.exe -m pip install "vieneu==$Version"
if ($LASTEXITCODE -ne 0) { throw 'install failed' }
& .\.venv-tts\Scripts\python.exe -m pip freeze | Set-Content .venv-tts\installed.txt
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores
