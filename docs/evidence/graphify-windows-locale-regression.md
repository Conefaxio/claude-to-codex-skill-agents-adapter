# Graphify Windows compatibility regression

GitHub Actions [Windows 3.12 job 161479881076](https://github.com/Conefaxio/claude-to-codex-skill-agents-adapter/actions/runs/52218887530/job/161479881076) on commit `2bc185afa37a84fd147fd421e577d8e8589f42d3` ran 69 Python tests; one was skipped because the optional real Graphify interpreter was not configured in that matrix job. The only error was `test_two_graphs_hash_bound_apply_rollback`: its test-side `Path.read_text()` selected Windows CP1252 and rejected UTF-8 byte `0x8f` in the HTML report. Production rendering already writes UTF-8; the separate Graphify Linux integration job succeeded.

Reproduced on Linux by emulating the CP1252 default for `Path.read_text` while leaving explicit encodings unchanged: the exact test failed with the same `UnicodeDecodeError`. Fixed the test reader to require explicit UTF-8, retained all apply/rollback assertions, and added a dedicated regression exercising report generation and reading under that emulated default. The failed test now passes under the same emulation. No production acceptance, guard, or Graphify behavior was modified.

New local complete regression: 70/70 Python including the real Graphify extraction, 13/13 Node, 9/9 POSIX installer fixtures. New Windows qualification requires the fresh GitHub Actions run against the fix; Linux locale emulation is not a Windows runtime result.
