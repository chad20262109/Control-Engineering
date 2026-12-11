---
name: git-stash-by-purpose
description: Inspect and group mixed Git changes by purpose. Create named stashes only when the user requests stashing or authorizes a concrete stash plan; an ordinary commit request does not authorize moving unrelated work.
---

# Git Stash by Purpose

Classify changes by the outcome they implement and explain the proposed groups. A mixed working tree alone authorizes inspection, not stashing. Create recoverable named stashes only within the user's stash authorization. Preserve all user work and never delete a Git lock automatically.

## Inspect before changing state

1. Locate `git`; use an absolute executable path if it is not on PATH.
2. Run `git status -sb`, `git stash list`, `git diff --stat`, and `git diff --numstat`.
3. Read enough diff from every modified file to identify behavior, not merely filenames.
4. Inspect untracked files separately; identify generated or temporary artifacts.
5. Record pre-existing stashes so newly created entries are distinguishable.

## Classify intent

Use the narrowest outcome-oriented intent that explains the change:

- `feature`: new user-visible or domain behavior
- `fix`: correction of incorrect behavior, data, mapping, or output
- `refactor`: structural improvement intended to preserve behavior
- `reliability`: recovery, lifecycle cleanup, failure handling, or robustness
- `diagnostics`: logging, error propagation, tracing, or observability
- `security`: authorization, validation, secret handling, or attack-surface reduction
- `performance`: latency, throughput, memory, or allocation improvement
- `test`: independent test infrastructure or coverage not inseparable from one feature
- `build`: project files, dependencies, compiler, packaging, or local tooling
- `ci`: automation, checks, release, or deployment workflow
- `docs`: standalone documentation-only work
- `config`: runtime configuration or environment policy
- `generated`: generated or temporary artifacts that should remain isolated
- `other`: a clearly named purpose not covered above

Group implementation, tests, docs, and configuration together when they serve the same feature or fix. Do not create separate `docs` or `test` stashes merely because file types differ.

Separate changes when they have independent rollback boundaries, distinct user outcomes, or could become different commits or PRs. If a file contains hunks for multiple intentions, use `git stash push -p` to split selected hunks. Assign an untracked file as a whole because patch mode cannot safely classify its internal hunks.

Design groups for easy reversal:

- Keep one independently restorable outcome in each stash.
- Keep a feature or fix with the tests, docs, and configuration required to make it valid.
- Isolate generated files, experimental changes, and optional tooling so they can be omitted during restore.
- Record dependencies between groups and restore foundational groups before dependent groups.
- Avoid cyclic dependencies; merge inseparable groups into one rollback unit.

When intent remains ambiguous after reading the diff, leave those files unchanged and ask only about them; continue clearly authorized groups.

## Propose the plan

Before mutation, show each group with:

- intent and short outcome summary
- included files or hunks
- why they belong together
- any ambiguous, generated, or cross-intent files

Use stash messages in this format:

```text
purpose(<intent>): <concise outcome>
```

## Create stashes

For path-level groups, invoke `scripts/stash-purpose.ps1` once per authorized group. Explicit permission to split by purpose covers groups whose intent is clear; do not seek another confirmation for each. Create the most foundational group first; remember that the newest stash becomes `stash@{0}`.

For cross-intent files, use interactive patch mode directly:

```powershell
& $gitExe stash push -p -m "purpose(fix): correct valve tag mapping" -- path/to/file
```

Never use `git add -A`, `git reset --hard`, or destructive checkout commands as part of this workflow.

## Handle Git locks safely

If `.git/index.lock` exists:

1. Stop before creating stashes.
2. Inspect its timestamp, file attributes, active Git processes, and repository status.
3. Treat a lock as active unless there is strong evidence it is stale.
4. Explain the evidence and request explicit approval before removing a stale lock.
5. After approved removal, rerun `git status` before any stash operation.

Do not remove, overwrite, rename, or truncate a lock automatically.

## Verify

After every stash, verify the exit code and inspect `git status -sb`. At the end:

- confirm every original change is either in a new stash or intentionally remains in the worktree
- show `git stash list` with the new messages
- report the resulting worktree state
- record each immutable stash commit SHA returned by the helper instead of relying only on moving `stash@{n}` indexes
- provide the helper's exact `ApplyCommand` and `BranchRestoreCommand` without executing them

Restore with `apply`, validate the result, and only then locate the current stash ref by its recorded SHA and drop that ref explicitly. Do not use `pop` as the default because it couples restoration with deletion, and do not assume an old `stash@{n}` index still identifies the same stash.

Prefer an isolated recovery branch when conflicts are likely:

```text
git stash branch restore/<purpose-slug> <stash-commit-sha>
```
