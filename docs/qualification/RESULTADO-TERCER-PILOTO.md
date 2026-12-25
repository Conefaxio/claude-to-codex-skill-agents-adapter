# Qualification report | Third pilot | 2026-12-25
Release candidate: 0.1.0-alpha.1. Upstream: Anthropic Explanatory Output Style 1.0.1, commit c9308d8f85c0dd11919e9c9620743e5246980241, Apache-2.0.
Preflight acceptance contract retained verbatim; SHA-256 34a3d45f3dc7336ca746d42ed2f4bd72eccc59d2d60eb43446f2a8d869b6c627.
Analyzer plan SHA-256 bbbdd41b0e5fc8bfae8529b15255f65f1815c7cee000c737c02c5262e9e2eb82.
The generated handler was never manually edited. Two Linux builds and one Windows build matched the manifest. The Windows analyzer initially failed to print a Unicode star to a legacy console; the console JSON rendering was made ASCII-safe, preserving the exact plan and generated candidate. The failure is retained in evidence.
 
| Requirement | Result | Evidence |
|---|---|---|
| A1 | PASS | Pinned five-file inventory, manifest integrity |
| A2 | PASS | Original Bash output and generated Python output identical as JSON in Linux & Windows |
| A3 | PASS | Deterministic output manifests match across hosts and reruns |
| A4 | PASS | SHA-bound project install/rollback, unrelated hooks left intact, per-hook trust review, conflict tests |
| A5 | PASS | Actual Codex CLI 0.179.0, startup + resume in same synthetic session. SHA-256 of developer context 15db23026af0a713ebea6dde0e24134f68756681ffe0ed8e317e1a773abe6093; 1,018 characters. Baseline 0 occurrences, startup 1, resumed request 2 (history + fresh context). Plain synthetic user prompts unchanged. |
| A6 | PASS | Unsupported event, unknown fields, extra operations, unquoted heredoc, traversal, source change, tampering and config conflict refused |

**6/6 contracted requirements PASS, 100% of the scoped qualification.** No real Claude runtime or remote model was used; the original script was executed as the reference. A loopback HTTP fixture received actual Codex requests and returned fixed answers. This verifies context delivery, not identical educational response quality. The clear/compact matchers are mapped but their live behavior is not certified by this trial. No new access to global Codex settings, no quota used, hook removed and fixture stopped afterward. 

Previous pilot adaptations (Replay Theater and Claude Clock) were assisted conversions. This third pilot proves the fixed static conversion workflow for its documented subset, not automatic migration of every Claude exclusive feature. A release user must receive an explicit unsupported/gap report for a wider source.
