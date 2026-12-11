---
name: portable-gh
description: Discover and run a portable GitHub CLI without requiring a system installation or PATH changes. Use when GitHub workflows need `gh` but the command is unavailable, when a repository keeps `gh.exe` under `.tools/gh`, or when Codex must check GitHub authentication before pushing, opening PRs, reviewing PRs, or managing checks.
---

# Portable GitHub CLI

Resolve the existing portable `gh.exe` with `scripts/resolve-gh.ps1`, then invoke the returned absolute path. Do not modify the machine or user PATH.

## Resolve `gh.exe`

Run from the target repository or pass its root explicitly:

```powershell
$ghExe = & "<skill-dir>\scripts\resolve-gh.ps1" -SearchRoot (Get-Location).Path
& $ghExe --version
```

The resolver checks, in order:

1. `GH_PORTABLE_EXE`
2. `gh` already available on PATH
3. `.tools\gh\<version>\bin\gh.exe` in the search directory and its ancestors
4. user-level portable tool directories

When multiple copies exist, prefer the highest valid semantic version.

## Authentication

Check authentication before any remote mutation:

```powershell
$ghExe = & "<skill-dir>\scripts\resolve-gh.ps1" -SearchRoot (Get-Location).Path -RequireAuth
```

If authentication is missing, run `& $ghExe auth login`, then rerun the resolver with `-RequireAuth`. Do not claim that a push, PR, review, or check operation can proceed until authentication succeeds.

## Use in GitHub workflows

Replace bare `gh` commands with `& $ghExe` for the whole workflow. Continue to use local `git` for branch, staging, commit, and push operations. Keep the resolved executable path in a task-specific variable; do not alter global environment variables.

If no executable is found, report the searched locations and ask the user for the portable installation path. Do not silently download or install software.

