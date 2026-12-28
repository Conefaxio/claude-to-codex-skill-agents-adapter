# Windows native requalification — 2026-12-28

This is the follow-up to the [Linux comparison](graphify-three-pilot-comparison.md). CCA's Windows native Graphify regression is [documented separately](graphify-windows-native-regression.md); real Graphify now runs in both the Windows and Linux CI jobs.

| Pilot | Graphify evidence | Native qualification |
|---|---|---|
| Replay Theater | Assisted, source 13 nodes/21 edges; R3 target 43/69 | PASS: two exact edits, one main replay, two distinct tool and turn identifiers, zero unresolved gaps, real Chromium controls |
| Claude Clock | Assisted, source 2/1, target 26/53 | PASS: three prompt contexts, resume of the same session, five Windows zones matching the original Git date oracle |
| Explanatory Output Style | Automatic, source 2/1, target 2/1 | PASS: untrusted baseline 0, startup 1, same-session resume 2 exact developer contexts; original canonical output SHA matched |

All six source/target graph extractions used zero model input/output tokens. The CCA Windows suite passed 74/74 with the real Graphify dependency present, and Node passed 13/13. Replay R2's 45/45 and Explanatory Output's 27/27 historical regression suites were rerun in Windows; R3 adds seven provenance tests (52/52). Clock's exact Windows oracle, source inventory, frozen contract and three fresh native-turn checks passed. All project hook configurations were rolled back and both loopback fixtures stopped.

## Replay R2 finding and R3 proof

The R2 real run captured both edits correctly in one replay but conservatively flagged PROMPT_WHILE_ACTIVE. R3 adds bounded lifecycle evidence (event names and hashed opaque identifiers only) and resolves that warning only after the same worker/turn pair is observed in both SubagentStart and SubagentStop. A different worker, an unrelated prompt, a parent-only start or evidence after the main Stop must retain the warning. Seven deterministic tests cover this behavior. The actual R3 trace identifies the same worker in SubagentStart, UserPromptSubmit, its apply_patch PreToolUse and SubagentStop; the principal has a distinct turn and no agent identifier. The prior warning was attributable to that worker, not a second user action. The run ended with 2 edits, 1 replay and no gaps; Chrome verified next/previous, close and zero JS errors.

The [R3 patch](replay-theater-r3-provenance.patch) was applied only to an isolated assisted pilot, not to the original upstream repository; it is an observational migration example derived from Anthropic's Apache-2.0 Replay Theater. The [machine-readable report](graphify-native-windows-pilots.json) records exact evidence digests, redacted lifecycle identifiers, and actual quota-related token counts. No private transcript or prompt data is included. Each of the six project hooks was individually reviewed; the five unrelated hooks were left untrusted. The two Replay micro-runs used Luna low and consumed real model quota; Clock and Explanatory used synthetic local providers.

## Scope

Replay Theater and Claude Clock still require assisted conversion, and the automatic compiler correctly reports their unsupported subset. Explanatory Output Style was fully converted through the CCA Graphify-enabled automatic workflow. The three native results apply to the exact tested Windows CLI and pilot contracts, not universal Claude/Codex/Cloud/Cursor behavior. Graph structures never certify semantic parity.
