# CCA public alpha prerelease | 0.1.0-alpha.5
The local CTC CLI has independent text-conversion scope; the earlier literal-hook compiler and Action remain intact.

Local evidence:
- 13 Node regression tests passed, including nested and parent scope, batch preflight, no overwrite, no source execution, exact 32768-byte boundary, UTF-8 splits, reference preservation, unsafe source and unsupported configuration.
- Actual isolated global npm install verified ctc and codex-transfer shims and a real synthetic conversion. See docs/evidence/ctc-demo-transcript.txt.
- Actual Cloud bundle manifest verified against the official Agent Plugins 1.0.0 JSON Schema; source URL https://agent-plugins.org/schemas/1.0.0/plugin.schema.json, retrieved schema SHA-256 0a4aad95ce337878ad38802ebf0daa3fde76abe3f65400c86bcbb1ec0b3ab883. The bundle structure and AGENTS.md plus all numbered parts met the 32 KiB cap. This is schema/structure validation, not native Cloud or Cursor runtime certification.
- The 10-second GIF is rendered from the sanitized real CLI transcript; its bytes are pinned by the public audit.
- Existing Python and installer regressions and real GitHub CI must pass before release. See the Actions run of the exact published commit. Historical alpha.4 Action CI: https://github.com/Conefaxio/claude-to-codex-skill-agents-adapter/actions/runs/51895310347.

Automatic scope remains restricted: text conversion does not prove semantic parity, install arbitrary hooks, transfer permissions or invoke an upstream program. The independent CCA migration workflow handles unsupported client-native capabilities with explicit approval. No sensitive user files were used as fixtures. Apache-2.0.
