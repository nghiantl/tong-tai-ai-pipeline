# Screenplay validator

Install: `python -m pip install -r production/Phase-3.B/requirements.txt`.
Run `python production/Phase-3.B/validate-screenplays.py --episode EP01` or `--all`. Add `--require-complete` only when all 11 episodes exist. `--report qa/screenplay-report.json` writes results. Exit 1 on validation failure. Default validates all existing episodes. MD must match canonical renderer (newline normalization only). Fixed 18 × 10s remains the approved planning template; actual speech timing and semantic continuity remain later/manual QA. No new screenplay authored.

EP02–EP04 use generic Markdown header; EP01 retains approved header. All four episodes validated with --all. Complete gate must fail until EP11 exists.
