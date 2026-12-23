# Porneste digiCamControl si cabina foto. Cabina se opreste cand se inchide fereastra aceasta.
param([switch]$FaraBrowser, [switch]$Invitati, [switch]$Pregatire)
$cabina = $PSScriptRoot
$dcc = 'C:\Program Files (x86)\digiCamControl\CameraControl.exe'

if (-not (Test-Path (Join-Path $cabina 'venv\Scripts\python.exe')) -or -not (Test-Path $dcc) -or -not (Test-Path (Join-Path $cabina 'date\config\config.json'))) {
    Write-Host 'Cabina nu e instalata complet aici. Ruleaza intai Instaleaza.cmd.'
    exit 1
}

function Test-Port([int]$Port) {
    $c = New-Object Net.Sockets.TcpClient
    try { $c.Connect('127.0.0.1', $Port); return $true } catch { return $false } finally { $c.Close() }
}

$pagina = '-NoProfile -ExecutionPolicy Bypass -File "{0}"' -f (Join-Path $cabina 'deschide_pagina.ps1')
if ($Invitati) { $pagina += ' -Invitati' }
if ($Pregatire) { $pagina += ' -Pregatire' }

if (Test-Port 8000) {
    Write-Host 'Cabina este deja pornita: http://127.0.0.1:8000'
    if (-not $FaraBrowser) { Start-Process powershell.exe -WindowStyle Hidden -ArgumentList $pagina }
    exit 0
}

if (-not (Get-Process CameraControl -ErrorAction SilentlyContinue)) {
    Write-Host 'Pornesc digiCamControl...'
    Start-Process $dcc
}
$limita = (Get-Date).AddSeconds(30)
while (-not (Test-Port 5513)) {
    if ((Get-Date) -gt $limita) { Write-Host 'EROARE: digiCamControl nu raspunde. Verifica aparatul si Settings > Webserver.'; exit 1 }
    Start-Sleep -Milliseconds 500
}
Start-Sleep -Seconds 3   # timp pentru recunoasterea aparatului

if (-not $FaraBrowser) { Start-Process powershell.exe -WindowStyle Hidden -ArgumentList $pagina }

# 127.0.0.1 = cabina e accesibila doar de pe acest calculator
Set-Location (Join-Path $cabina 'date')
& (Join-Path $cabina 'venv\Scripts\python.exe') (Join-Path $cabina 'cabina.py') --host 127.0.0.1 --port 8000
