# CCA public alpha prerelease | 0.1.0-alpha.3
Claude to Codex Skill/Agents Adapter (CCA)
 
## Reception
- CCA skill name and visual metadata qualified in Codex CLI 0.179.0: native display name, enabled project skill, small/large icons, brand color and default prompt. CCA roles use CCA suffixes; migrated resources keep original names.
- Read-only visual dashboard generated from real plans, static results and rollback state; English, desktop/mobile responsive, no network or independent authorization. Browser checks passed (preview disabled, 390px no overflow, copy-only action, blocked state, zero JS errors).
- Python regression suite 43/43 Linux, 43/43 Windows. Windows first UI regression exposed two test readers using the platform default encoding; corrected to UTF-8, preserved failure summary. Production HTML already used UTF-8.
- Bootstrap: 9/9 simulated POSIX cases and 9/9 simulated Windows cases. Missing Python/Git install sequencing, refusal and failure conditions, no unnecessary reinstallation. Real Windows healthy-prerequisite bootstrap installed and removed the skill in a synthetic home with package-manager calls forbidden. Real missing-dependency download/install on a pristine OS was not executed; macOS live package installation not qualified. Existing dependency managers required. No changes to user's real Python/Git or global Codex configuration.
- Earlier native third-party hook and Alpha.2 user-scope invocation qualifications remain the evidence for the unchanged underlying static compiler and workflow architecture. Alpha.3 renamed the owned skill and verified its new native metadata in project scope. No paid model used.
- All current user-facing instructions, reports and installer prompts in English. Historical Spanish preflight retained unchanged for audit, with English overview.
- Release public hygiene scan, standard library core, approved package-manager plan, no native trust bypass, CI definition with pinned actions, semantic version and changelog. GitHub CI has not yet been executed remotely.

## Scope
PUBLIC ALPHA PRERELEASE: automatic literal context-hook subset and assisted migration workflow only. Not universal conversion, guaranteed LLM compliance, or complete cross-platform lifecycle parity. The approved preflight and specific native runtime controls remain authoritative.
Apache-2.0 is approved for CCA's own code; third-party source licenses preserved. Remote CI results are available in GitHub Actions; see the run for this tag.
