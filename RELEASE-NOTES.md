# Release notes — CCA v0.1.0-alpha.4
Public experimental alpha; not a stable release and not a universal translator.

- New CCA Compatibility Check composite GitHub Action: analyze a checked-out Claude Code plugin directory without running upstream code, invoking Codex, installing hooks, or changing the source.
- Fail-closed JSON report, static plan SHA and explicit supported/blocked status. Reports remain on the runner unless the caller deliberately uploads them.
- New deterministic 32 KiB UTF-8 instruction-chain guard for assisted AGENTS.md migration. It counts bytes, includes separators and blocks rather than truncates. Current automatic hook compiler does not create AGENTS.md.
- Existing local installation, review and rollback workflow is preserved.
- Release gate: local regression, public hygiene and actual GitHub Actions CI checks. See repository Actions for exact results and platform coverage. Earlier native Codex CLI 0.179.0 evidence applies to the unchanged core.

The existing scope limits remain: automatic literal context-hook subset only; no guarantee of identical model behavior or universal compatibility. Apache-2.0; independent of Anthropic and OpenAI.
