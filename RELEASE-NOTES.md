# Release notes — CCA v0.1.0-alpha.5
Public experimental alpha. New primary CLI: ctc (alias codex-transfer), installable globally with npm from the tagged GitHub source.

- List, initialize, convert a single skill, batch convert, project and parent-relative scope, and a read-only preview.
- Creates Codex-native SKILL.md discovery metadata plus AGENTS.md; preserves original YAML and instructions, copies supporting resources without executing scripts, and relocates explicitly titled verbose agent sections without discarding rules.
- Enforces a 32768-byte UTF-8 AGENTS.md budget. The Cloud mode keeps the complete body in numbered reference parts when needed and creates a local Agent Plugins 1.0.0-format package directory. No live Cloud upload or arbitrary skill runtime parity is claimed.
- No runtime npm dependencies. Windows, Linux and macOS CLI and isolated npm installation smoke checks run in CI; see the exact release commit.
- Includes the existing CCA Compatibility Check Action, local approval/rollback workflow, new deterministic CLI regression tests and a 10-second synthetic demo recorded from actual commands.

Independent project, Apache-2.0 for CCA code; source licenses remain applicable. Cursor runtime and Cloud deployment are not certified.
