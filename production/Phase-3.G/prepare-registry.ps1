$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '../..')
$py = '.\.venv-tts\Scripts\python.exe'
foreach ($script in @('production/Phase-3.D/build-shot-list.py','production/Phase-3.E/build-prompt-packs.py','production/Phase-3.F/build-dialogue-registry.py','production/Phase-3.F/validate-voice-bible.py')) {
  if ($script -like '*build-shot-list*') { & $py $script --write } else { & $py $script }
  if ($LASTEXITCODE -ne 0) { throw "Failed: $script" }
}
& $py production/Phase-3.G/tts.py --dry-run
if ($LASTEXITCODE -ne 0) { throw 'Dry run failed' }
