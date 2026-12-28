# Graphify-assisted requalification of the three original CCA pilots

Comparison date: 2026-12-28. Graphify 0.9.136, local Linux, Python 3.12.16, Node 24.24.0, Chromium 158.0.1. Exact prior packages recovered and byte-verified; no original artifact overwritten. No remote model, hosted MCP, native Codex session or global hook trust was invoked.

## Results

| Original pilot | Upstream revision | Path exercised | New local functional regressions | Source graph nodes / edges | Target graph nodes / edges | Code files observed (source, target) |
|---|---|---|---:|---:|---:|---|
| Replay Theater R2 | `569c5283d9a0a7ee7938df85bb32e4f48cbb8c86` | Graphify assisted comparison of the exact qualified R2 implementation | **45/45** | 13 / 21 | 43 / 69 | 1/1, 4/4 |
| Claude Clock R3 | `6266829a360bb16a0f17912f69f7de3cc6b70958` | Graphify assisted comparison of the exact qualified R3 implementation | **22/22 Linux** | 2 / 1 | 26 / 53 | 1/1, 2/2 |
| Explanatory Output Style 1.0.1 | `c9308d8f85c0dd11919e9c9620743e5246980241` | Actual CCA automatic Graphify prepare/apply/rollback using pinned URL | **27/27 Linux** + original-script oracle + end-to-end workflow | 2 / 1 | 2 / 1 | 1/1, 1/1 |

**94/94 original local tests passed.** The six graphs reported zero input/output model tokens; all 146 observed edges were EXTRACTED, none inferred. These are structural observations, not a percentage of functionality; graph size changes do not establish improvement or regression. A real before/after Codex token-consumption benefit was not measured.

## What was repeated

### 1. Replay Theater R2
- Official [Anthropic scope](https://github.com/anthropics/claude-code-playground/tree/569c5283d9a0a7ee7938df85bb32e4f48cbb8c86/claude-code/mods/replay-theater); 9/9 source inventory files matched the original. The recovered R2 package had 54/54 manifest entries verified before tests. Package SHA-256 `b4b2ac354326d1b8b166e45254cedf4343c75f1cd5a400da3c4fea295ae28a09`.
- The exact old comparison suite returned 21/21; subprocess / rollback suite 7/7; R2 grouping suite 5/5; actual Chromium Playwright suite 12/12. Only seven new screenshots changed in the disposable test copy. Code and test hashes did not change; the original archive remained intact.
- Graphify observed the original JS code and the three mapped runtime files (engine, bridge and hook), as well as the installer. The original JSON hook configuration mapped to the installer is intentionally UNOBSERVED by AST; the plugin manifest and skill are separately inventoried. No assertion of functionality loss follows from their exclusion.
- The new automatic CCA Graphify-enabled URL preflight correctly returned BLOCKED: `license missing` at the scoped plugin directory (the upstream repository has an Apache-2.0 root license; the earlier assisted package retained it). The source graph was present and matched the assisted source SHA; no project hook was applied. The dynamic JS is outside the literal compiler subset. The adapted runtime was reused, not blindly regenerated or promoted to automatic support.
- Not repeated: Windows Codex 0.179.0 actual main + worker edits grouped into one replay, native two-step Chrome navigation and per-hook trust/rollback. Historical R2 evidence verified, not newly observed. Alternative slash command/UI placement, retention, native Write/multihunk and other tool mappings remain declared gaps.

### 2. Claude Clock R3
- Official [source](https://github.com/adrianR84/claude-code-clock/tree/6266829a360bb16a0f17912f69f7de3cc6b70958); 9/9 inventory files and 35/35 R3 package manifest entries verified. R3 package SHA-256 `d0f616d5bfaa007f28d49c6cc8112320db48e013e154262f5c598ee965f0b486`.
- Exact original Linux test suite: all 22 passed, including zones, DST boundaries, original Bash date oracle, native JSON projection, prompt-data non-echo, installer conflict and exact rollback. Original R3 code and evidence hashes remained unchanged.
- Graphify observed the exact Bash timestamp script and Python hook. The JSON hook configuration to installer mapping is independently reviewed, not AST-observed; marketplace/plugin manifests and AGENTS/CLAUDE instructions are separately inventoried. The pilot prompted the explicit marketplace-manifest and hooks-handlers classifier regression test in CCA.
- The actual automatic CCA Graphify URL preflight correctly returned BLOCKED: `script not in static quoted-heredoc subset`. Source graph and input file hashes match the assisted comparison; no installation. The existing R3 adaptation was reused without modification.
- Not repeated: 14 historical Windows tests (6 native / Windows qualification + 8 regression), including automatic developer-context delivery on successive prompts and after resuming the same session via a local fake provider, exact Windows zone label formatting, and trust/rollback. The old 6/6 interactive requirement verdict is historical, not a new universal claim. Internal Claude lifecycle parity and Windows without Git date remain unqualified.

### 3. Explanatory Output Style
- Pinned [scope](https://github.com/anthropics/claude-plugins-official/tree/c9308d8f85c0dd11919e9c9620743e5246980241/plugins/explanatory-output-style). 54/54 alpha.1 package manifest entries verified; package SHA-256 `de97c3d7e437ff6623531d9d795859c1949370453d99b3d1d410efb4f38739e9`.
- Actual Graphify-enabled CCA CLI acquired the pinned source, built an isolated deterministic preview, extracted both graphs, sealed the plan, applied it to a disposable project, and rolled back exactly. Five source and ten candidate file hashes matched the original alpha.1 artifacts. H001 original Bash JSON and generated Python JSON were independently rerun and matched canonical SHA-256 `9cd16637e08db5d38ce84df8fe4e35da9638f4e8160da5aafdac8517391f7a6c`. The 27 original Linux tests all passed, including historical receipt verification; native Codex was not run now.
- Not repeated: 27 historical Windows regressions and actual Codex SessionStart/resume developer-context delivery (1,018 characters, synthetic local provider, prompt untouched). Native clear/compact matcher behavior remains unclassified.
- This is a genuinely new automatic conversion of the original fixture, unlike the two earlier assisted pilots.

## Evidence integrity and limits
See the accompanying [machine-readable comparison](graphify-three-pilot-comparison.json) for exact input manifests, six graph SHA-256 values, mapping rows, source/target relationship provenance, separate component inventory and local regression log digests. The graph extraction is code-only. It deliberately excludes Markdown, JSON configuration/manifest semantics and images. UNOBSERVED is a review signal, not a failing functional test or proof of lost features. Native case results were not copied into the new test totals. The original acceptance contracts were not changed. CCA v0.1.0-alpha.5 and its published GitHub Marketplace Action are unaffected; these changes remain on a draft branch.
