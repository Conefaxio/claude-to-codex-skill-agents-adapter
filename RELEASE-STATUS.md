# CCA public alpha prerelease | 0.1.0-alpha.4
CCA Compatibility Check extends the previous public alpha with a read-only GitHub Action and a deterministic instruction-budget guard.

## Local gates
- Python regression suite includes prior 43 tests plus static Action and instruction-budget tests.
- The actual Action is qualified through GitHub CI for supported and blocked synthetic fixtures across Ubuntu, Windows and macOS. Consult the Actions run for the exact published commit; do not treat local tests as remote qualification.
- Prior alpha.3 bootstrap evidence remains in docs/evidence, including simulated missing-dependency install sequencing, refusal, and rollback; pristine OS downloads and live macOS installation are still unqualified.
- Prior native CLI 0.179.0 qualifications remain historical evidence for the unchanged static compiler and workflow. No paid model is needed for the Action.
- The Action does not generate, install or trust AGENTS.md. In assisted migrations, the explicit instruction-chain budget helper blocks oversized UTF-8 inputs before approval; the caller must provide the applicable chain and any lower limit. See [Codex instruction discovery](https://developers.openai.com/codex/guides/agents-md).

## Scope
Public alpha, literal JSON context-hook subset only, assisted migration elsewhere. No universal conversion or guarantee of native model behavior. Release artifacts preserve Apache-2.0 and third-party provenance. No source-derived report is published automatically.

Prepublication CI identified a Windows containment-test path alias mismatch (resolved vs. unresolved temporary directory). The test now resolves both sides before asserting containment; the production check and the containment requirement are unchanged. The original failing run is https://github.com/Conefaxio/claude-to-codex-skill-agents-adapter/actions/runs/51895207511.
