[CmdletBinding()]
param(
    [string]$SearchRoot = (Get-Location).Path,
    [switch]$RequireAuth
)

$ErrorActionPreference = 'Stop'

function Add-GhCandidate {
    param(
        [System.Collections.Generic.List[string]]$Candidates,
        [string]$Path
    )

    if ([string]::IsNullOrWhiteSpace($Path)) {
        return
    }

    try {
        $resolved = (Resolve-Path -LiteralPath $Path -ErrorAction Stop).Path
        if ([System.IO.Path]::GetFileName($resolved) -ieq 'gh.exe' -and -not $Candidates.Contains($resolved)) {
            $Candidates.Add($resolved)
        }
    }
    catch {
        return
    }
}

function Add-VersionedGhCandidates {
    param(
        [System.Collections.Generic.List[string]]$Candidates,
        [string]$Root
    )

    if ([string]::IsNullOrWhiteSpace($Root) -or -not (Test-Path -LiteralPath $Root -PathType Container)) {
        return
    }

    Add-GhCandidate -Candidates $Candidates -Path (Join-Path $Root 'gh.exe')
    Get-ChildItem -LiteralPath $Root -Directory -ErrorAction SilentlyContinue | ForEach-Object {
        Add-GhCandidate -Candidates $Candidates -Path (Join-Path $_.FullName 'bin\gh.exe')
        Add-GhCandidate -Candidates $Candidates -Path (Join-Path $_.FullName 'gh.exe')
    }
}

$candidates = [System.Collections.Generic.List[string]]::new()
Add-GhCandidate -Candidates $candidates -Path $env:GH_PORTABLE_EXE

$pathCommand = Get-Command gh -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if ($pathCommand) {
    Add-GhCandidate -Candidates $candidates -Path $pathCommand.Source
}

if (-not [string]::IsNullOrWhiteSpace($SearchRoot)) {
    $cursor = Get-Item -LiteralPath $SearchRoot -ErrorAction Stop
    if (-not $cursor.PSIsContainer) {
        $cursor = $cursor.Directory
    }

    while ($null -ne $cursor) {
        Add-VersionedGhCandidates -Candidates $candidates -Root (Join-Path $cursor.FullName '.tools\gh')
        $cursor = $cursor.Parent
    }
}

if (-not [string]::IsNullOrWhiteSpace($env:LOCALAPPDATA)) {
    Add-VersionedGhCandidates -Candidates $candidates -Root (Join-Path $env:LOCALAPPDATA 'CodexTools\gh')
    Add-VersionedGhCandidates -Candidates $candidates -Root (Join-Path $env:LOCALAPPDATA 'Programs\GitHub CLI')
}

if (-not [string]::IsNullOrWhiteSpace($env:USERPROFILE)) {
    Add-VersionedGhCandidates -Candidates $candidates -Root (Join-Path $env:USERPROFILE 'Tools\gh')
}

$valid = foreach ($candidate in $candidates) {
    try {
        $versionText = (& $candidate --version 2>$null | Select-Object -First 1)
        if ($versionText -match '^gh version\s+(?<version>\d+(?:\.\d+){1,3})') {
            [pscustomobject]@{
                Path = $candidate
                Version = [version]$Matches.version
            }
        }
    }
    catch {
        continue
    }
}

$selected = $valid | Sort-Object Version -Descending | Select-Object -First 1
if (-not $selected) {
    throw "Portable gh.exe was not found or could not run. Search root: $SearchRoot"
}

if ($RequireAuth) {
    $previousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $authOutput = & $selected.Path auth status 2>&1
    $authExitCode = $LASTEXITCODE
    $ErrorActionPreference = $previousErrorActionPreference
    if ($authExitCode -ne 0) {
        $authDetails = ($authOutput | ForEach-Object { $_.ToString().Trim() } | Where-Object { $_ }) -join ' '
        throw "GitHub CLI is not authenticated. Run: & '$($selected.Path)' auth login. Details: $authDetails"
    }
}

Write-Output $selected.Path

