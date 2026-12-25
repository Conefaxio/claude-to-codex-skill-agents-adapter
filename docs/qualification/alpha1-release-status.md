# Release candidate gate | 0.1.0-alpha.1
Date: 2026-12-25.
 
## Technical reception
- Third pilot: 6/6 scoped requirements PASS. Automatic conversion of complete Explanatory Output Style plugin 1.0.1, pinned commit. The output matches the original script literally and was generated identically on Linux and Windows.
- Final deterministic suite: Linux 27/27, Windows 27/27. Total 54 test executions (same suite on two platforms). Earlier pilot regressions are preserved separately.
- Actual Codex CLI 0.179.0 (Windows) received exact 1,018-character developer context on startup and resume; negative control and removal PASS. Local synthetic provider; no real LLM or paid quota.
- Project skill installer dry-run, hash approval, install, uninstall and conflict detection tested in temporary directories. Hook installer tested from a clean project and with unrelated existing hooks. No global installations.
- Public hygiene checks passed on release files. This is a heuristic scan, not a security guarantee; raw Windows paths, session IDs, and private logs are excluded.
- No dependencies outside Python standard library in the automatic path; optional assisted model usage is explicitly out of scope. CI definition included with pinned GitHub actions; CI has not yet been run on GitHub.
- Source license and attribution preserved. Proposed Apache-2.0 for the adapter's own code, subject to owner approval. Third-party licenses remain in their source directories.

## Release decision
TECHNICAL_ALPHA_READY, pending owner approval of publishing, license and repository name. This is not stable release or universal compatibility. Only the declared static heredoc context-hook subset is automated; wider Claude functionality goes through the assisted workflow and must be tested before any parity claim. No live Claude model equivalence, complete lifecycle coverage, or independent third-party security audit claimed.

## Reproduce
From the release root:
python -B -m unittest discover -s tests -p "test_*.py" -v
python -B tools/audit_public.py
See README, CHANGELOG, VERSION, docs/qualification and docs/evidence. The candidate has no Git remote and no publication was performed.
