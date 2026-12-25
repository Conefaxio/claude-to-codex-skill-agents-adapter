# Deterministic tests with mocked dependency probes and package calls. Never modifies the machine.
$ErrorActionPreference='Stop'
. (Join-Path (Split-Path -Parent $PSScriptRoot) 'install.ps1')
$script:Ops = [System.Collections.Generic.List[string]]::new()
$script:State = $null
$script:Approve = $false
$script:FailPackage = $false
function Reset-State([bool]$Python=$false,[bool]$Git=$false,[bool]$Codex=$true,[bool]$Manager=$true,[bool]$Existing=$false) {
    $script:Ops.Clear();$script:Approve=$false;$script:FailPackage=$false
    $script:State=@{Python=if($Python){@{Path='C:\fixture\python.exe';Version='3.12.5'}}else{$null};Git=if($Git){@{Path='C:\fixture\git.exe';Version='git version 2.54.0'}}else{$null};CodexPresent=$Codex;Winget=if($Manager){'C:\fixture\winget.exe'}else{$null};Target='C:\fixture\user\.agents\skills\claude-to-codex-adapter-cca';TargetExists=$Existing}
}
function Get-CCAReadiness { return $script:State }
function Confirm-CCAPlan { param($Plan) return $script:Approve }
function Invoke-CCAPackage { param($Manager,$Id)
    $script:Ops.Add($Id)
    if($script:FailPackage){throw 'Simulated package failure'}
    if($Id -eq 'Python.Python.3.12'){$script:State.Python=@{Path='C:\fixture\python.exe';Version='3.12.5'}}
    elseif($Id -eq 'Git.Git'){$script:State.Git=@{Path='C:\fixture\git.exe';Version='git version 2.54.0'}}
}
function Update-CCAProcessPath {}
function Invoke-CCASetup { param($PythonPath) $script:Ops.Add('skill') }
function Assert-Ops([string]$expected,[string]$label){
    if(($script:Ops -join ',') -ne $expected){throw "FAIL $label : $($script:Ops -join ',')"}
    Write-Output "PASS_$label"
}
Reset-State;Invoke-CCABootstrap -Preview;Assert-Ops '' 'PLAN_NO_ACTIONS'
Reset-State;Invoke-CCABootstrap;Assert-Ops '' 'DECLINE_NO_ACTIONS'
Reset-State;$script:Approve=$true;Invoke-CCABootstrap;Assert-Ops 'Python.Python.3.12,Git.Git,skill' 'INSTALL_MISSING_IN_ORDER'
Reset-State $true $true;$script:Approve=$true;Invoke-CCABootstrap;Assert-Ops 'skill' 'NO_REINSTALL'
Reset-State $false $true;$script:Approve=$true;Invoke-CCABootstrap;Assert-Ops 'Python.Python.3.12,skill' 'PYTHON_ONLY'
Reset-State $false $false $true $false;$script:Approve=$true;Invoke-CCABootstrap;Assert-Ops '' 'MISSING_MANAGER'
Reset-State $false $false $false $true;$script:Approve=$true;Invoke-CCABootstrap;Assert-Ops '' 'MISSING_CODEX'
Reset-State $true $true $true $true $true;$script:Approve=$true;Invoke-CCABootstrap;Assert-Ops '' 'EXISTING_SKILL_REFUSED'
Reset-State;$script:Approve=$true;$script:FailPackage=$true
try{Invoke-CCABootstrap;throw 'Expected simulated failure'}catch{if($_.Exception.Message -ne 'Simulated package failure'){throw}}
Assert-Ops 'Python.Python.3.12' 'MANAGER_FAILURE_STOPS'
Write-Output 'WINDOWS_BOOTSTRAP_FIXTURE_9_PASS'
