# Execute the source arm from a prepared data directory or the public NIH ZIP.
param([switch]$Fetch)
$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $PSScriptRoot '..')
try {
    function Invoke-Stage([string[]]$Arguments) {
        & uv run --locked python -u -m medshift @Arguments
        if ($LASTEXITCODE -ne 0) { throw "MedShift stage failed: $Arguments" }
    }
    if ($Fetch) { & (Join-Path $PSScriptRoot 'fetch-nih.ps1') }
    Invoke-Stage -Arguments @('prepare','--cohort','nih')
    Invoke-Stage -Arguments @('train','--pilot')
    Invoke-Stage -Arguments @('train','--seed','17','--through-epoch','1')
    $first = Import-Csv 'runs/study/17/history.csv' | Select-Object -First 1
    Write-Output ("First epoch took {0:N1} minutes. The 36-epoch upper estimate is {1:N1} GPU-hours at that pace." -f ([double]$first.seconds/60),([double]$first.seconds/100))
    Invoke-Stage -Arguments @('train')
    Invoke-Stage -Arguments @('calibrate')
    Invoke-Stage -Arguments @('evaluate','--cohort','nih')
    Invoke-Stage -Arguments @('report','--cohort','nih')
} finally {
    Pop-Location
}

