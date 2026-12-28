# Graphify local integration qualification (experimental branch)

- CCA base: `f415a2e9cb969af161c811fa1ca982ab2ff2ae73`.
- Upstream Graphify: `graphifyy==0.9.136`, inspected repository commit `422a14e288d63f53c623c2fa937d54a068842e7a`; installed only into an isolated virtual environment.
- Runtime: Linux, Python 3.12.16, Node 24.24.0. No model requests, hosted MCP, global hook or agent installation.
- Local regression: 68 Python tests (including 13 new Graphify tests and the real extraction test), 13 Node tests, 9 POSIX installer fixture tests. Public hygiene scan passed.
- Real CLI: fetched Anthropic's Explanatory Output Style fixture at pinned commit `c9308d8f85c0dd11919e9c9620743e5246980241`; ran the Graphify-enabled `prepare`, parsed the exact approval SHA from JSON, ran `apply` only against a temporary project, then `rollback`. Observed `REAL_CLI_E2E_PASS` and absence of the installed hook afterward.

| Graph | Nodes | Edges | Extracted relations | Input/output model tokens | SHA-256 |
|---|---:|---:|---:|---|---|
| Claude source | 2 | 1 | 1 | 0/0 | `86eb764962a8faff0e825280079c8de8c47e63bbc093176440234f6abbf66e54` |
| Codex candidate preview | 2 | 1 | 1 | 0/0 | `2019ed7f94f93ef688233b7cd3bcf6c66dc55232e5262d2a3ecc6fb634e239ca` |

H001 mapped `hooks-handlers/session-start.sh` to `H001.py`; both observed. Candidate bytes matched preview exactly. The generated handler independently matched its expected JSON SHA-256 `9cd16637e08db5d38ce84df8fe4e35da9638f4e8160da5aafdac8517391f7a6c`. No native hook trust was granted. Rollback passed.

This evidence proves the narrow tested local workflow, not universal migration parity. Graphify skipped documentation and manifest semantics, which remain separately inventoried. The tests do not establish a token-saving ratio, native Codex runtime behavior, or Windows/macOS Graphify compatibility.
