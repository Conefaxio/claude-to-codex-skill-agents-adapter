# CCA Windows bootstrap. Runs in Windows PowerShell 5.1+ or PowerShell 7.
# Read-only plan before approval; never bypass an OS installer or UAC prompt.
[CmdletBinding()]
param([switch]$PlanOnly)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
$script:Root = $PSScriptRoot
$script:SkillName = 'claude-to-codex-adapter-cca'

function Get-AppPath([string]$Name) {
    $cmd = Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($cmd) { return $cmd.Source }
    return $null
}
function Find-CompatiblePython {
    $candidates = @()
    foreach ($name in @('python.exe','python3.exe')) {
        $candidates += @(Get-Command $name -CommandType Application -All -ErrorAction SilentlyContinue | ForEach-Object { $_.Source })
    }
    foreach ($root in @($env:LOCALAPPDATA, $env:ProgramFiles)) {
        if (-not $root) { continue }
        foreach ($v in @('Python314','Python313','Python312','Python311','Python310')) {
            $candidates += (Join-Path $root "Programs\Python\$v\python.exe")
            $candidates += (Join-Path $root "$v\python.exe")
        }
    }
    foreach ($candidate in ($candidates | Select-Object -Unique)) {
        if (-not $candidate -or $candidate -match '(?i)\\WindowsApps\\' -or -not (Test-Path -LiteralPath $candidate -PathType Leaf)) { continue }
        try {
            $version = & $candidate -I -B -c 'import sys; print(".".join(map(str,sys.version_info[:3]))); sys.exit(0 if sys.version_info >= (3,10) else 1)' 2>$null
            if ($LASTEXITCODE -eq 0 -and "$version" -match '^3\.\d+\.\d+$') { return @{Path=$candidate;Version="$version"} }
        } catch { continue }
    }
    return $null
}
function Find-CompatibleGit {
    $p = Get-AppPath 'git.exe'
    $paths = @($p)
    foreach ($root in @($env:ProgramFiles,$env:LOCALAPPDATA)) {
        if ($root) { $paths += (Join-Path $root 'Git\cmd\git.exe'); $paths += (Join-Path $root 'Programs\Git\cmd\git.exe') }
    }
    foreach ($candidate in ($paths | Select-Object -Unique)) {
        if ($candidate -and (Test-Path -LiteralPath $candidate -PathType Leaf)) {
            try { $version = & $candidate --version 2>$null; if ($LASTEXITCODE -eq 0 -and "$version" -match '^git version ') { return @{Path=$candidate;Version="$version"} } } catch { continue }
        }
    }
    return $null
}
function Get-CCAReadiness {
    $python = Find-CompatiblePython
    $git = Find-CompatibleGit
    $codex = Get-Command codex -ErrorAction SilentlyContinue | Select-Object -First 1
    return @{
        Python=$python
        Git=$git
        CodexPresent=($null -ne $codex)
        Winget=(Get-AppPath 'winget.exe')
        Target=(Join-Path $HOME ".agents\skills\$script:SkillName")
        TargetExists=(Test-Path -LiteralPath (Join-Path $HOME ".agents\skills\$script:SkillName"))
    }
}
function New-CCAPlan([hashtable]$State) {
    $actions = @()
    $blockers = @()
    if (-not $State.CodexPresent) { $blockers += 'Codex is required. Install Codex from https://developers.openai.com/codex/cli first.' }
    if ($State.TargetExists) { $blockers += 'CCA is already present. This installer never overwrites an existing skill.' }
    if (-not $State.Python) { $actions += 'Python.Python.3.12' }
    if (-not $State.Git) { $actions += 'Git.Git' }
    if ($actions.Count -gt 0 -and -not $State.Winget) { $blockers += 'Windows Package Manager (WinGet) is missing. Automatic dependency installation is unavailable.' }
    return @{
        Version=(Get-Content -Raw -LiteralPath (Join-Path $script:Root 'VERSION')).Trim()
        Python=if($State.Python){$State.Python.Version}else{'MISSING or incompatible'}
        Git=if($State.Git){$State.Git.Version}else{'MISSING'}
        CodexPresent=$State.CodexPresent
        PackageInstaller='Microsoft WinGet community source; exact IDs; user scope only; no upgrade'
        Packages=@($actions)
        PackageCommands=@($actions | ForEach-Object { "winget install --id $_ --exact --source winget --scope user --no-upgrade --accept-source-agreements --accept-package-agreements --disable-interactivity" })
        AgreementNotice='Approving accepts the selected package and WinGet source agreements. Python and Git license links: https://docs.python.org/3/license.html ; https://git-scm.com/about/free-and-open-source'
        Scope='Only missing prerequisites and the CCA skill. Package manager may configure user PATH; refresh current process only. No manual machine PATH edits. No existing application upgrades, no automatic UAC approval.'
        SkillTarget=$State.Target
        Blockers=@($blockers)
    }
}
function Confirm-CCAPlan { param($Plan)
    $answer = Read-Host 'Approve this exact installation plan? [y/N]'
    return ($answer.Trim().ToLowerInvariant() -in @('y','yes'))
}
function Invoke-CCAPackage { param([string]$Manager,[string]$Id)
    if ($Id -notin @('Python.Python.3.12','Git.Git')) { throw 'Package not in allowlist.' }
    & $Manager install --id $Id --exact --source winget --scope user --no-upgrade --accept-source-agreements --accept-package-agreements --disable-interactivity
    if ($LASTEXITCODE -ne 0) { throw "Package manager failed for $Id (exit $LASTEXITCODE). No further installation performed. Review the package manager output." }
}
function Update-CCAProcessPath {
    $parts = @($env:Path, [Environment]::GetEnvironmentVariable('Path','Machine'), [Environment]::GetEnvironmentVariable('Path','User'))
    $env:Path = (($parts -join ';').Split(';') | Where-Object { $_ } | Select-Object -Unique) -join ';'
}
function Invoke-CCASetup { param([string]$PythonPath)
    $setup = Join-Path $script:Root 'tools\setup_skill.py'
    if (-not (Test-Path -LiteralPath $setup -PathType Leaf)) { throw 'Missing skill setup script.' }
    $text = & $PythonPath -I -B $setup --user | Out-String
    if ($LASTEXITCODE -ne 0) { throw 'Skill setup preflight failed.' }
    $plan = $text | ConvertFrom-Json
    $expected = Join-Path $HOME ".agents\skills\$script:SkillName"
    if ($plan.plan.target -ne $expected -or $plan.plan_sha256 -notmatch '^[0-9a-f]{64}$') { throw 'Unexpected skill plan.' }
    & $PythonPath -I -B $setup --user --apply --approve-sha $plan.plan_sha256
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath (Join-Path $expected 'SKILL.md'))) { throw 'Skill installation could not be verified.' }
    Write-Host 'CCA installed. Restart Codex if it does not appear, then select $claude-to-codex-adapter-cca.'
}
function Invoke-CCABootstrap { param([switch]$Preview)
    $state = Get-CCAReadiness
    $plan = New-CCAPlan $state
    $plan | ConvertTo-Json -Depth 7 | Write-Host
    if ($plan.Blockers.Count -gt 0) { Write-Host 'BLOCKED: no changes made.'; return }
    if ($Preview) { Write-Host 'PLAN_ONLY: no changes made.'; return }
    if (-not (Confirm-CCAPlan $plan)) { Write-Host 'DECLINED: no changes made.'; return }
    # Only the two allowlisted package IDs in the exact plan may be installed.
    foreach ($id in $plan.Packages) { Invoke-CCAPackage $state.Winget $id }
    Update-CCAProcessPath
    $ready = Get-CCAReadiness
    if (-not $ready.Python -or -not $ready.Git -or -not $ready.CodexPresent -or $ready.TargetExists) {
        throw 'Prerequisites are still unavailable or target changed. No skill installed; restart the shell and review the installer result.'
    }
    # Refresh current process visibility without editing persistent PATH ourselves.
    $env:Path = ((@((Split-Path -Parent $ready.Python.Path),(Split-Path -Parent $ready.Git.Path),$env:Path) -join ';').Split(';') | Where-Object { $_ } | Select-Object -Unique) -join ';'
    Invoke-CCASetup $ready.Python.Path
}
if ($MyInvocation.InvocationName -ne '.') { Invoke-CCABootstrap -Preview:$PlanOnly }
