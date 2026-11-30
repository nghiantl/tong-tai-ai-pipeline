# Phase 3.E — Prompts & Continuity
Baseline: PR #10 merged at 46bcd8f, owner UAT 50/50, CI #28 PASS. 460 shots / 198 scenes / 1980 seconds. Generated JSON is reproducible, not checked into Git; CI publishes 11 episode packs per OS.
## Local generation
From repository root, Python 3.11:
```sh
python production/Phase-3.D/build-shot-list.py --write
python production/Phase-3.D/validate-shot-list.py
python production/Phase-3.E/build-prompt-packs.py
python production/Phase-3.E/validate-prompt-packs.py
python -m unittest discover -s tests -p "test_prompt_registry.py"
```
## Reference policy
Identity MASTER and exact wardrobe required for each visible character. Optional expression and angle references are hints, not identity overrides; ambiguous/missing mandatory references fail closed. Location MASTER is mandatory for visual shots, with contextual angle/variant hints. Registry paths and SHA-256 must match; existing asset validator checks actual bytes. Props remain registered codes, not invented image paths. WARN-01–08 remain in force. No requirement to use every reference image. All reference selections require visual review.
## Production instructions
459 visual shots receive image and negative prompts; 94 image-to-video, 295 motion 2.5D, 70 lip-sync instructions; 1 editor-only ending card. EP08 lawyer quote is editor text, not a new character. Original Vietnamese dialogue/timeline are preserved. Cross-episode previous-shot links and source continuity retained. Coffee stain, bedroom distinction, phone-only voice, hand contact, proposal and indoor ceremony constraints are explicit. No actual media generated, no vendor-specific settings or WAV files yet. Shot prompts are mixed English/Vietnamese and rules-based, not individually optimized for a selected AI engine. Offscreen descriptions are context only. Visual fidelity, prop appearance, actual voice timing and overlay readability need production QA.
## UAT
Verify all 11 packs, 460 unique IDs, 1980 seconds, exact technique counts, valid registry references, approved wardrobe, expression fallback, MASTER priority, cross-episode continuity, offscreen characters, correct overlays, negative prompts and both OS artifacts. Review samples from every episode and all flagged shots, especially EP01 coffee, EP04/05 hand contact, EP07 phone, EP08 quote, EP10/11 proposal and indoor wedding. No merge before owner approval. Phase 3.F requires separate approval.

## Phase 3.E.1 — Expression hotfix
CI #30 failed expression fallback on both OS: cold reference returned where no suitable expression was expected. Exact NFC/casefolded labels and filename suffixes replace substring matching. Candidate and ambiguous optional references are rejected, with text-only fallback. Eight-character and negative regression tests added. All prompt records revalidated in CI; actual render remains pending. Original UAT 100/100 applies to pre-hotfix head; targeted recheck required.
