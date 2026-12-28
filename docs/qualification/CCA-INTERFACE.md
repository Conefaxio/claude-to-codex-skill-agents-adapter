# CCA interface and naming
Product: **Claude to Codex Skill/Agents Adapter (CCA)**.
CCA-owned skill display name carries (CCA); the Codex-compatible technical ID is claude-to-codex-adapter-cca. Optional role profiles: Project Analyzer (CCA), Planner (CCA), Implementer (CCA), Reviewer (CCA), using technical role suffix _cca. Adapted third-party names are preserved.
 
The native skill card uses agents/openai.yaml and original teal/violet bridge icons. The optional local HTML report uses the actual immutable compatibility plan and implementation/rollback receipt. It contains no remote dependencies or backend, never runs code or grants trust, and only offers a copyable approval request to paste in Codex. A blocked result hides approval. The public preview is sanitized and cannot be used as an executable approval. Estimated handler coverage is distinguished from native qualification.
 
UI QA: desktop and 390px mobile Chromium rendering, no horizontal viewport overflow, public preview approval disabled, live copy interaction, blocked state suppresses approval and no JavaScript errors. Python regression checks source plan SHA, safe escaping and demo redaction; installer includes icon, metadata and report resources. 

## Glass journey (development branch)
The local report now renders six evidence-derived stations, with completed, awaiting-action, blocked, pending and rolled-back states. Clicking stations only inspects the snapshot, never changes the current stage, grants permission, or advances the workflow. Native QA cannot be marked passed by static evidence. The visual design uses local CSS glass layers and brief blur transitions, with reduced-motion support and responsive layouts. A new report must be opened after each operation; no simulated live progress or external resources.

Optional Chromium UI regression (separate QA dependency, not required by CCA): install Playwright and its Chromium browser in an isolated QA environment, then run `python tests/browser_report_qa.py <optional-existing-screenshot-directory>`. The test executes the real local prepare/apply/rollback path against the bundled fixture, checks blocked/preview states, and inspects navigation and approval copy behavior at 1440, 390 and 320 pixels.
