# User reception | 0.1.0-alpha.2 | 2026-12-25

## Intended customer journey
1. One installation for the current user: python -I -B tools/setup_skill.py --user --interactive. No Codex global hooks or unrelated settings are configured.
2. Start Codex in any project and explicitly select codex-adapter-from-claude (for example with the $ shortcut); give it the repository URL.
3. The skill prepares a pinned compatibility and permission report, requests one consolidated implementation approval, then runs the deterministic workflow (or assisted plan for unsupported cases). No repeated routine command handoff. Native Codex trust/approval prompts remain under user control and cannot be automatically bypassed.
 
## Results
- Alpha.2 final deterministic suite: 38/38 Linux, 38/38 Windows. Includes one-command interactive installer and cancellation, scope denial, unsafe URLs and paths, changed source/target detection, one approved plan, installed handler output equality and exact rollback.
- Real URL acquisition: the official pinned Anthropic plugin was fetched and extracted through Git objects without checkout, inventory matched the prior qualification, one outer approval performed build, candidate QA and project-scope installation. Rollback removed the test hooks. Unsupported public example (Claude Code Message Timestamps) was blocked before installation.
- In the first user-scope isolation attempt, native Codex did not discover the synthetic home despite Python resolving it correctly. Project-local skill discovery succeeded, proving the skill format. The synthetic skill was removed.
- Owner-authorized actual user installation test: Codex CLI 0.179.0 native app-server skills/list observed 0 occurrences before installation, one enabled user-scope instance at the expected path in each of two separate projects after a single installation, and 0 in both after removal.
- Explicit native SkillUserInput invocation completed against a loopback deterministic fixture. The fixture observed the full installed SKILL.md body in the actual Codex model input, plus the synthetic user prompt. No real LLM response or actual AI decision was measured; the deterministic URL/apply workflow was verified separately. No account or quota used.
- Actual personal skill removed, no active test hook or server. No other user's skill content was exported.

## Qualification scope
PASS for installation/discovery/explicit injection, URL preflight, single approved static implementation, unsupported detection and rollback. Alpha.1 static compiler and native hook qualification are unchanged. This Alpha is not an unrestricted universal porting engine. The LLM-assisted branch requires interpretation and per-repository validation; the actual model's autonomous task execution is distinct from the observed deterministic workflow and native prompt injection. Private/more complex repos require authorized local checkout/assisted analysis. 
