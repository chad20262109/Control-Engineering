---
name: autocad-filedia-appautoload-secureload
description: Guard AutoCAD FILEDIA and APPAUTOLOAD and enforce the SECURELOAD security preflight during plugin development, debugging, NETLOAD, command or GUI automation, real E2E/LiveE2E, bundle isolation, deployment, and CAD tool execution. Classify the scenario before changing variables; suppress dialogs only when needed, isolate plugin autoload only when needed, require SECURELOAD before explicit plugin loading, and require verified restoration before completion or deployment.
---

# AutoCAD FILEDIA, APPAUTOLOAD, and SECURELOAD Guards

Classify the work before controlling AutoCAD. Treat the variables independently: changing `FILEDIA` never implies changing `APPAUTOLOAD`, and `SECURELOAD` is a persistent security prerequisite rather than a temporary isolation variable.

## Scenario matrix

| Scenario | FILEDIA | APPAUTOLOAD | SECURELOAD |
| --- | --- | --- | --- |
| Source edits, builds, unit tests, static checks, logs | Leave unchanged | Leave unchanged | Leave unchanged |
| AutoCAD is closed for normal bundle deployment | Leave unchanged | Leave unchanged | Leave unchanged |
| Already-loaded plugin calls deterministic APIs with no dialog | Leave unchanged | Leave unchanged | Leave unchanged |
| Automated command may open a file dialog | Temporarily set `0` | Leave unchanged | Leave unchanged |
| NETLOAD of a specified build with installed-version collision risk | Temporarily set `0` | Temporarily set `0` only when isolation is required | Require `>=1` before loading; leave unchanged |
| Real E2E/LiveE2E with explicit test-plugin loading | Temporarily set `0` | Temporarily set `0` | Require `>=1` before loading; leave unchanged |
| User-driven AutoCAD work | Leave unchanged unless explicitly required | Leave unchanged unless the user explicitly requests a persistent change | Leave unchanged unless the user explicitly authorizes a persistent security change |

## FILEDIA rules

1. Set `FILEDIA=0` before the first automated AutoCAD action only when dialog suppression is required.
2. Use a `try/finally`-equivalent cleanup path.
3. Set `FILEDIA=1` in cleanup and read it back.
4. Do not declare completion unless the readback is exactly `1`.

For headless `.scr`, AutoLISP, COM, NETLOAD, or GUI automation, provide a failure cleanup path; never rely on process exit to restore the value.

## APPAUTOLOAD rules

Use `APPAUTOLOAD=0` only to prevent installed or stale bundles from loading while a specific test build is loaded explicitly. Do not change it merely because AutoCAD, a plugin, or a CAD tool is used.

Before changing it:

1. Read and validate the current value.
2. Preserve the exact original value; do not assume it is `14`.
3. Persist a recovery record before setting `0` when automation could be interrupted.
4. Set `0` and require an exact readback of `0` before loading the isolated test plugin.

In cleanup:

1. Restore the exact original value before completing the automation.
2. Require an exact readback matching the original value.
3. Remove any recovery record only after verified restoration.

Read [references/appautoload-values.md](references/appautoload-values.md) when interpreting bitcodes or explaining user-visible behavior.

## SECURELOAD rules

Treat `SECURELOAD` as an independent, persistent security prerequisite for explicit plugin loading. It is not part of the temporary FILEDIA/APPAUTOLOAD isolation transaction.

1. Before NETLOAD, Real E2E, LiveE2E, or another explicit test-plugin load, read `SECURELOAD` through AutoCAD and require a readback of at least `1`.
2. When practical, run this preflight before changing `FILEDIA` or `APPAUTOLOAD` and before lengthy verification work.
3. If the value is below `1`, stop before plugin loading. Do not enable it merely to make a test pass.
4. Only after explicit user authorization, enable it persistently through AutoCAD's supported system-variable path and require a readback of at least `1`; never use a direct registry edit.
5. Do not restore an authorized secure value to `0` after testing. Record the exact preflight value and verify that scoped automation did not change it.

## Combined automation order

When both variables require temporary changes:

1. For explicit plugin loading, read `SECURELOAD`, require at least `1`, and preserve the exact readback for the unchanged-value check.
2. Capture the original `APPAUTOLOAD` value and make its recovery record durable.
3. Set `FILEDIA=0` and read back `0`.
4. Set `APPAUTOLOAD=0` and read back `0`.
5. Run only the explicitly scoped automation on a disposable or user-approved drawing.
6. Restore the original `APPAUTOLOAD` value and verify its readback.
7. Set `FILEDIA=1` and verify its readback.
8. Complete or remove recovery records only after both restoration checks pass.
9. Verify `SECURELOAD` still equals its exact preflight value; a mismatch independently blocks completion or deployment.

Use repository-owned isolation and recovery workflows when available. Do not replace them with ad hoc registry edits.

## Failure handling

- If the original value cannot be read or validated, do not change the variable.
- If a post-change readback fails, stop the requested operation and enter cleanup.
- If `APPAUTOLOAD` is neither the recorded original value nor the controlled isolation value, treat it as a newer user change and do not overwrite it.
- If restoration fails, keep the recovery record, stop deployment, report the current and expected values, and request manual recovery when necessary.
- If `SECURELOAD` is below `1`, block explicit plugin loading and request authorization before any persistent change.
- If `SECURELOAD` changes during scoped automation, do not overwrite it blindly; finish required FILEDIA/APPAUTOLOAD cleanup, then block and report the preflight and current values.
- Never delete a recovery marker to make a gate pass.
- Never claim success while a controlled AutoCAD process remains open or either required readback is unverified.

Never leave a controlled AutoCAD session in `FILEDIA=0`, leave plugin isolation in `APPAUTOLOAD=0`, or weaken `SECURELOAD` without an explicit unresolved-state report.
