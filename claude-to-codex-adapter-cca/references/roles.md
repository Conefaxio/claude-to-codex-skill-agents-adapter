# Roles and cost policy

Deterministic scripts perform discovery, hashing, schema checks, tests, regressions and report calculation. No LLM calls for those steps. The orchestrator invokes only the next needed phase; no polling agents or repeated full review when a scoped test is green.

- Analyzer: low effort for inventory reconciliation; high only for ambiguous proprietary APIs, security or licensing. Read-only source and output analysis.
- Planner: medium effort; define immutable capability/acceptance matrix and explicit permissions; escalate high for unmapppable lifecycle or authority boundaries.
- Implementer: low/medium for mechanical ports, high only for complex bridge. Respect approved limits and avoid external data transfers.
- Reviewer: independent medium effort for new evidence; high for conflicting sensitive outcomes; no reapproval based only on implementer's claims.

Configure model and reasoning effort on the installed Codex version's supported per-agent TOML schema. Choose the lowest locally available model sufficient for each phase (do not guess model IDs or costs). Never silently fall back to an expensive model. User may approve a bounded escalation. See official https://learn.chatgpt.com/docs/agent-configuration/subagents. Use local agent definitions only after validation and user approval. If no distinct agents are available use the sequential procedure and disclose that distinction.
