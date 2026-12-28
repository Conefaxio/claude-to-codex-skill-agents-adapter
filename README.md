# Claude to Codex Skill/Agents Adapter (CCA)

<img src="claude-to-codex-adapter-cca/assets/adapter-icon-large.png" alt="CCA logo" width="96">

[![QA](https://github.com/Conefaxio/claude-to-codex-skill-agents-adapter/actions/workflows/qa.yml/badge.svg)](https://github.com/Conefaxio/claude-to-codex-skill-agents-adapter/actions/workflows/qa.yml) [![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

[Download the prerelease](https://github.com/Conefaxio/claude-to-codex-skill-agents-adapter/releases) · [Release status](RELEASE-STATUS.md) · [Security](SECURITY.md)
**0.1.0-alpha.6 | Experimental alpha prerelease** · Windows / Linux / macOS · independent project (not affiliated with Anthropic or OpenAI)

A guarded migration workflow for Claude Code extensions. It separates analysis, a hash-pinned acceptance contract, construction, explicit permission, runtime testing and rollback. It aims for observable parity, not a universal code translator or guaranteed identical model output.

## Quick Start: ctc CLI

Install globally from the versioned GitHub source (Node.js 18+; no runtime npm dependencies):

~~~bash
npm install -g git+https://github.com/Conefaxio/claude-to-codex-skill-agents-adapter.git#v0.1.0-alpha.6
ctc --version
ctc list
ctc convert my-skill --dry-run
ctc convert my-skill
ctc convert --all
ctc convert my-skill --cloud
ctc init
codex-transfer list
~~~

**User scope:** reads ~/.claude/skills/ and writes ~/.agents/skills/<skill>/AGENTS.md, preserving nested skill paths. Add --project to list or convert the current project's .claude/skills into its .agents/skills. Use ctc convert .. +team/my-skill to explicitly select the parent project's scope and preserve team/my-skill. ctc init creates .agents/skills in the current directory. If --cloud is used without a skill name, exactly one skill must be discoverable; otherwise supply a name or --all.

**Native discovery:** Codex and other Agent Skills clients discover SKILL.md, not AGENTS.md by itself. CTC writes both: a valid SKILL.md discovery wrapper and the transformed AGENTS.md, with source provenance. Original frontmatter and instructions are preserved under references/ctc-original.md. Only specifically titled long agent-description sections are relocated verbatim into references, never silently deleted. Supporting resources retain relative paths; unsupported client-specific settings, hooks, configuration and ambiguous cases are blocked for separate CCA review.

**Cloud:** a normal conversion that exceeds 32768 UTF-8 bytes is blocked before writing. --cloud preserves the full original body as numbered bounded reference parts when needed; it does not summarize or truncate rules. It additionally prepares an Agent Plugins 1.0.0-format local package directory at ~/.agents/ctc-cloud/<skill>/ (or the selected project's equivalent), with plugin.json and skills/<skill>/SKILL.md. This is a local package, not a remote upload or a proven Cloud activation. Review licenses and tool dependencies before sharing or enabling it. Existing outputs are never overwritten. A disk failure can leave a partial new output and requires manual review rather than automatic deletion.

**Compatibility:** [Agent Plugins 1.0.0 schema target](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json); [Agent Skills specification](https://agentskills.io/specification). Claude Code is the source format; Codex is the primary target and Cursor supports the portable skill format. Native Cursor and Codex Cloud sessions for arbitrary converted skills have not been certified, and the CLI does not assert universal parity.

![Agent Plugins 1.0.0 manifest schema validated](https://img.shields.io/badge/Agent%20Plugins%201.0.0-manifest%20schema%20validated-brightgreen) ![Claude Code to Codex, Cursor package target](https://img.shields.io/badge/Claude%20Code%20%E2%86%92%20Codex-Cursor%20package%20target-blue)

![Synthetic ctc convert demonstration](docs/demo-ctc.gif)

## Experimental Graphify integration (feature branch; not in the published alpha)

[Graphify](https://github.com/Graphify-Labs/graphify) can add local, traceable code-structure evidence to the existing acceptance plan. CCA compares the exact Claude source with a deterministic Codex candidate preview **before** approval; it never compares graph sizes as a substitute for parity.

- Opt in explicitly. CCA still works without Graphify; no installation is triggered automatically.
- Graphify 0.9.136 requires Python 3.11.5 or newer (below 3.15). Install only into a trusted isolated environment after authorizing this dependency, not a source checkout.
- Run the usual CCA workflow with an absolute path to that environment's interpreter. The graph-enabled path fails closed on missing, malformed or stale evidence. It retains the existing literal-output tests, native review and rollback.

```bash
# Optional, after approval of the dependency installation:
python -m venv /absolute/path/cca-graphify-venv
/absolute/path/cca-graphify-venv/bin/python -m pip install graphifyy==0.9.136
# Windows: use the venv's Scripts/python.exe instead of bin/python.
python -I -B claude-to-codex-adapter-cca/scripts/workflow.py prepare \
  <public-pinned-GitHub-URL> <existing-project> <new-work-directory> \
  --graphify-python /absolute/path/cca-graphify-venv/bin/python
```

The [Windows native requalification report](docs/evidence/graphify-native-windows-pilots.md) documents all three bounded pilots, including the Replay R3 worker provenance fix. The local HTML report now presents source/preview node and edge counts, hashes, explicit source-to-target mappings, graph-observation gaps and separate component review items. Raw code-only graphs are retained under `graphify-source/output/graphify-out/graph.json` and `graphify-target/output/graphify-out/graph.json`; use them to investigate exact relationships with the local Graphify query tools; consult the pinned upstream documentation for syntax. The preflight seals each graph and its input files; the apply step checks those seals and verifies that the generated candidate is byte-identical to the preview before any project installation.

For assisted migrations, use the same evidence engine directly on explicitly selected local source and target scopes (200 files / 10 MB maximum each):
```bash
python -I -B claude-to-codex-adapter-cca/scripts/graphify_evidence.py inspect \
  <source> <new-output-directory> --graphify-python <absolute-venv-python>
python -I -B claude-to-codex-adapter-cca/scripts/graphify_evidence.py compare \
  <source> <target> <mapping.json> <new-output-directory> --graphify-python <absolute-venv-python>
```
The mapping JSON is a list of explicit file relationships, e.g. `[{"id":"H001","source":"hooks/handler.sh","target":"hooks/H001.py"}]`. Cross-file relations absent from the target graph are review leads, not proof of lost behavior. Neither command executes or installs source files.

Only an allowlisted subset of code bytes is copied into isolated extraction directories. Documentation, configurations, manifests and other excluded files remain visible in the separately hashed inventory; semantic document extraction is intentionally disabled. Graphify runs with `GRAPHIFY_BACKEND=none`, no inherited provider credentials, code-only mode, and Python audit guards against sockets and child processes. This is a defense-in-depth process guard, not an OS sandbox for hostile installed packages. Both graph token counters must be zero. Unsupported Claude functionality stays blocked. Graphify provides structural context; it does not certify native lifecycle, arbitrary skills/agents, functional equivalence, or token savings in a real Codex session.

## Automatic support in this Alpha
- Claude plugin manifests with a strictly classified source tree, license file and `hooks/hooks.json`.
- Synchronous command hooks for `SessionStart` and `UserPromptSubmit`, where the source is a quoted, literal JSON heredoc emitted by Bash. The generated Python hook reproduces the JSON without running upstream code.
- Exact allowed SessionStart matcher values; when upstream has no matcher, map to startup, resume, clear, compact rather than fabricate support for unrelated events.
- Everything outside this narrow grammar is **BLOCKED for review**. The agent skill provides an assisted migration workflow; no claim that complex UI, arbitrary scripts, MCP or agents are translated automatically. The two earlier demonstrations (Replay Theater and Claude Clock) were assisted adaptations, not evidence of universal automation.

## Install from a clean machine
Download the release archive or clone this repository, then run the platform bootstrap. It works before Python is installed.

**Windows (PowerShell):**
```powershell
.\install.ps1
```

**Linux / macOS (Bash):**
```bash
bash install.sh
```

The bootstrap detects Codex, Python 3.10+ and Git, shows exact missing package IDs/actions and asks once before installing. Windows uses existing WinGet, user scope only. Linux uses existing apt-get or dnf (may require sudo); macOS uses existing Homebrew. No package manager is installed silently. If a supported manager is missing, a dependency cannot be installed, or the OS blocks access, it stops before installing the skill. Native package installers configure supported PATH settings; the bootstrap refreshes the running shell and verifies the tools. Restart the terminal/Codex if necessary. Preview only: `.\install.ps1 -PlanOnly` or `bash install.sh --plan-only`.

No administrator permissions are requested by CCA itself on Windows; mandatory OS prompts remain with the user. CCA never silently upgrades an existing working Python or Git, never installs Codex, and does not remove those shared dependencies on uninstall. Package manager actions can include required dependencies. See [Microsoft WinGet install](https://learn.microsoft.com/en-us/windows/package-manager/winget/install) and [Git for Windows install](https://git-scm.com/install/windows) for package-manager context.

## Normal usage: one installation, one URL, one approval
The bootstrap above is the recommended installation. If all prerequisites are present, you can also install only the skill with `python -I -B tools/setup_skill.py --user --interactive` (or use python3 on Unix) and answer the displayed approval. For automation, preview without `--interactive` and apply using `--apply --approve-sha <skill-plan-sha>`. Uninstall with `python -I -B tools/setup_skill.py --user --uninstall --interactive`. This puts the files under the official user skill directory `~/.agents/skills/claude-to-codex-adapter-cca`. No global hooks or agents are registered. A project-local alternative is below. 
After installation, start Codex in the project you want to adapt into and say:

> Use $claude-to-codex-adapter-cca to adapt https://github.com/owner/repository to Codex.

The skill performs source pinning, an English visual compatibility report, one implementation approval, conversion, verification and rollback preparation. CCA has its own native skill name, logo, and agent-profile names; adapted resources retain their original names. The local dashboard is a read-only report generated at every state, not a separate install or authority surface. Its glass-style journey shows six evidence-backed stations (Analyze, Approve, Build, Static QA, Install, Native QA), with explicit blocked, pending and rollback states. Select a station to inspect its recorded evidence; opening a new report updates the snapshot. The dashboard never simulates completion or grants approval. You should not need to run the plumbing commands yourself. Codex may require a specific native project/hook trust review; this cannot be bypassed and is disclosed before approval.
The automatic path supports public GitHub HTTPS repository URLs (or commit-pinned tree URLs for a plugin directory). Unsupported repositories trigger a gap report and assisted planning, not a false success. An authorized local checkout remains supported. No claim of identical LLM behavior.

## Install the skill (project scope)
Preview a non-destructive skill installation:
```sh
python -I -B tools/setup_skill.py path/to/test-project
```
Apply only with the returned SHA:
```sh
python -I -B tools/setup_skill.py path/to/test-project --apply --approve-sha <skill-plan-sha>
```
The files are placed in the project-local `.agents/skills/claude-to-codex-adapter-cca` directory. No global configuration or hooks are changed. In Codex, use `$claude-to-codex-adapter-cca` when available; reload your project/session if needed. To remove the exact installed version (only unchanged files):
```sh
python -I -B tools/setup_skill.py path/to/test-project --uninstall --approve-sha <skill-plan-sha>
```
If the user edited or added any files, removal refuses; review changes manually.

## Advanced: static hook compiler
From this repository, with a local checkout of a plugin in a separate source directory:

```sh
python -I -B claude-to-codex-adapter-cca/scripts/adapter.py --version
python -I -B claude-to-codex-adapter-cca/scripts/adapter.py analyze path/to/plugin
python -I -B claude-to-codex-adapter-cca/scripts/adapter.py build path/to/plugin path/to/new-candidate --approve-sha <plan-sha>
python -I -B claude-to-codex-adapter-cca/scripts/install.py path/to/new-candidate path/to/test-project
```

Review the exact installation plan; apply only after approving its SHA:
```sh
python -I -B claude-to-codex-adapter-cca/scripts/install.py path/to/new-candidate path/to/test-project --apply --approve-sha <install-plan-sha>
```
Open Codex in the isolated project and review the individual generated hook via /hooks. Restart if needed for SessionStart. This tool never trusts anything automatically. Do not move the candidate while active. 
```sh
python -I -B claude-to-codex-adapter-cca/scripts/install.py path/to/new-candidate path/to/test-project --rollback --approve-sha <same-install-plan-sha>
```
If config changed after install, rollback refuses to overwrite. Retain the receipt for manual reconciliation. Hooks may run outside the host sandbox once trusted; only review and enable trusted candidate code. The receipt contains the original project configuration and is not intended for publication.

Open [the local CCA dashboard preview](examples/report-preview.html) by downloading it and viewing it in a browser. Native Codex chooses the actual skill through its built-in UI; the local view is read-only and approval remains in Codex.

## Test
```sh
python -B -m unittest discover -s tests -p 'test_*.py' -v
```
Bootstrap QA: `powershell -NoProfile -File tests/test_bootstrap.ps1` (Windows) or `bash tests/test_bootstrap.sh` (POSIX), using mocked package managers. No dependency is actually installed by those tests. Tests use synthetic files and isolated temp folders; no Codex account, API key or network is needed. Real CLI verification requires a trusted test project and a local synthetic provider or separately authorized model access. Version qualified for runtime must be stated in evidence.

## License and provenance
CCA's own code is licensed under [Apache-2.0](LICENSE). Third-party original works keep their license and attribution; do not assume a repository license applies to every embedded asset. See THIRD_PARTY.md. No personal logs, proprietary code, machine identifiers, or credentials belong in public issues or releases.

## GitHub Actions: CCA Compatibility Check
In a repository containing a Claude Code plugin, check out a reviewed revision before using the static check. It runs without Codex, a model API key, upstream execution, or hook installation. The action fails closed on unsupported inputs (including arbitrary hooks or agents), emits a JSON report on the runner and exposes its status and plan SHA. Treat the report as source-derived data: it is not automatically uploaded or written into the repository.

~~~yaml
name: CCA compatibility
on: [pull_request]
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262
        with:
          persist-credentials: false
      - uses: Conefaxio/claude-to-codex-skill-agents-adapter@v0.1.0-alpha.6
        id: cca
        with:
          source-dir: .
~~~

Use the exact release commit SHA instead of a movable tag when stricter supply-chain pinning is needed. Use ordinary pull_request workflows with read-only permissions; do not run untrusted checkouts with privileged pull_request_target credentials. The action's SUPPORTED_STATIC result is not a guarantee of subsequent native Codex behavior. The local skill remains the tool for approved installation and migration.

The automatic compiler does not create AGENTS.md. The assisted workflow must enforce a conservative combined 32 KiB (32768-byte) UTF-8 instruction-chain gate before approving any proposed AGENTS.md changes, honoring lower configured limits. No automatic truncation is allowed.
