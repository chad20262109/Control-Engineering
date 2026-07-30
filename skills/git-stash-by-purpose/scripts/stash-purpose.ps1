[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory = $true)]
    [string]$Repository,

    [Parameter(Mandatory = $true)]
    [ValidateSet('feature', 'fix', 'refactor', 'reliability', 'diagnostics', 'security', 'performance', 'test', 'build', 'ci', 'docs', 'config', 'generated', 'other')]
    [string]$Intent,

    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$Summary,

    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string[]]$Paths,

    [switch]$IncludeUntracked
)

$ErrorActionPreference = 'Stop'

function Resolve-GitExecutable {
    $command = Get-Command git -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($command) {
        return $command.Source
    }

    if (-not [string]::IsNullOrWhiteSpace($env:LOCALAPPDATA)) {
        $candidate = Join-Path $env:LOCALAPPDATA 'Programs\Git\cmd\git.exe'
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            return (Resolve-Path -LiteralPath $candidate).Path
        }
    }

    throw 'git.exe was not found on PATH or in the standard per-user installation directory.'
}

$gitExe = Resolve-GitExecutable
$repoPath = (Resolve-Path -LiteralPath $Repository).Path
$gitDirOutput = & $gitExe -C $repoPath rev-parse --absolute-git-dir 2>&1
$gitDirExitCode = $LASTEXITCODE
$gitDirText = ($gitDirOutput | Select-Object -First 1).ToString().Trim()
if ($gitDirExitCode -ne 0 -or [string]::IsNullOrWhiteSpace($gitDirText)) {
    throw "Not a Git repository: $repoPath"
}

$indexLock = Join-Path $gitDirText 'index.lock'
if (Test-Path -LiteralPath $indexLock -PathType Leaf) {
    $lock = Get-Item -LiteralPath $indexLock -Force
    throw "Git index lock exists; no stash was created. Path: $($lock.FullName); LastWriteTime: $($lock.LastWriteTime.ToString('s')); Length: $($lock.Length). Inspect active Git processes and request approval before removing a stale lock."
}

$statusArgs = @('-C', $repoPath, 'status', '--porcelain=v1', '--') + $Paths
$scopeStatus = & $gitExe @statusArgs
if ($LASTEXITCODE -ne 0) {
    throw 'Unable to inspect the requested stash paths.'
}

if (-not $scopeStatus) {
    throw 'None of the requested paths contain working-tree changes.'
}

$message = "purpose($Intent): $($Summary.Trim())"
$stashArgs = @('-C', $repoPath, 'stash', 'push')
if ($IncludeUntracked) {
    $stashArgs += '-u'
}
$stashArgs += @('-m', $message, '--')
$stashArgs += $Paths

$targetDescription = "$message :: $($Paths -join ', ')"
if ($PSCmdlet.ShouldProcess($repoPath, "Create stash $targetDescription")) {
    $previousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $output = & $gitExe @stashArgs 2>&1
    $stashExitCode = $LASTEXITCODE
    $ErrorActionPreference = $previousErrorActionPreference
    if ($stashExitCode -ne 0) {
        throw "git stash failed: $($output -join [Environment]::NewLine)"
    }

    $remaining = & $gitExe @statusArgs
    if ($LASTEXITCODE -ne 0) {
        throw 'The stash was created, but verification of the requested paths failed.'
    }

    $stashCommitOutput = & $gitExe -C $repoPath rev-parse 'stash@{0}' 2>&1
    $stashCommitExitCode = $LASTEXITCODE
    if ($stashCommitExitCode -ne 0) {
        throw "The stash was created, but its immutable commit could not be resolved: $($stashCommitOutput -join [Environment]::NewLine)"
    }

    $stashCommit = ($stashCommitOutput | Select-Object -First 1).ToString().Trim()
    $branchOutput = & $gitExe -C $repoPath branch --show-current 2>$null
    $branchName = if ($branchOutput) { ($branchOutput | Select-Object -First 1).ToString().Trim() } else { '(detached)' }
    $restoreSlug = (($Intent + '-' + $Summary.Trim().ToLowerInvariant()) -replace '[^a-z0-9]+', '-').Trim('-')
    if ($restoreSlug.Length -gt 48) {
        $restoreSlug = $restoreSlug.Substring(0, 48).Trim('-')
    }

    [pscustomobject]@{
        Message = $message
        StashCommit = $stashCommit
        SourceBranch = $branchName
        Paths = $Paths
        Output = ($output -join [Environment]::NewLine)
        RemainingChanges = @($remaining)
        ApplyCommand = "git stash apply $stashCommit"
        BranchRestoreCommand = "git stash branch restore/$restoreSlug $stashCommit"
    }
}
