# Pregateste cabina pe calculatorul acesta. Se poate rula oricand din nou: pune doar ce lipseste.
# -Automat: fara intrebari; nu instaleaza programe, ia imprimanta gasita singur.
param([switch]$Automat, [string]$Imprimanta)
$ErrorActionPreference = 'Stop'
$cabina = $PSScriptRoot
$date = Join-Path $cabina 'date'
$dcc = 'C:\Program Files (x86)\digiCamControl\CameraControl.exe'
$dccSetari = 'C:\ProgramData\digiCamControl\settings.json'
# exact versiunea cu care a fost testata cabina
$dccAdresa = 'https://sourceforge.net/projects/digicamcontrol/files/digiCamControlsetup_2.1.7.0.exe/download'
$dccAmprenta = 'E1F47E28C5073FE190A77353AF1496508CDCE48F7390F516C666AD1BA365AECF'
$env:PYTHONIOENCODING = 'utf-8'

function Write-Pas([string]$t) { Write-Host "`n== $t" -ForegroundColor Cyan }
function Stop-Instalare([string]$t) { Write-Host "`nOPRIT: $t" -ForegroundColor Red; exit 1 }
function Confirm-Pas([string]$t) {
    if ($Automat) { return $false }
    return (Read-Host "$t [D/n]") -notmatch '^\s*n'
}
function Find-Python {
    foreach ($p in "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe", "$env:ProgramFiles\Python313\python.exe") { if (Test-Path $p) { return $p } }
    if (Get-Command py.exe -ErrorAction SilentlyContinue) {
        $p = & py.exe -3.13 -c 'import sys; print(sys.executable)' 2>$null
        if ($LASTEXITCODE -eq 0 -and $p) { return $p }
    }
}
function Find-Edge {
    "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe" | Where-Object { Test-Path $_ } | Select-Object -First 1
}
# digiCamControl isi rescrie setarile la inchidere, deci intai trebuie inchis
function Close-Dcc([int]$Secunde = 180) {
    $p = Get-Process CameraControl -ErrorAction SilentlyContinue
    if (-not $p) { return }
    $p | ForEach-Object { [void]$_.CloseMainWindow() }
    $p | Wait-Process -Timeout 15 -ErrorAction SilentlyContinue
    if (Get-Process CameraControl -ErrorAction SilentlyContinue) {
        Write-Host '>> Inchide tu fereastra digiCamControl (si mesajele ei). Astept...' -ForegroundColor Yellow
        for ($i = 0; $i -lt $Secunde -and (Get-Process CameraControl -ErrorAction SilentlyContinue); $i++) { Start-Sleep 1 }
    }
    if (Get-Process CameraControl -ErrorAction SilentlyContinue) { Stop-Instalare 'digiCamControl e inca deschis. Inchide-l si ruleaza din nou.' }
}
function Invoke-Cabina([string[]]$Argumente) {
    Push-Location $date
    try { & $venv @Argumente } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { Stop-Instalare "a esuat $($Argumente[0])" }
}

if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) {
    if (-not $Automat) { Stop-Instalare 'cabina e pornita. Inchide fereastra ei neagra si incearca din nou.' }
}
if ($cabina -match 'OneDrive|\\Temp\\' -and -not $Automat) { Stop-Instalare 'muta folderul intr-un loc obisnuit, de exemplu C:\Cabina (nu in OneDrive si nu direct din ZIP).' }
Get-ChildItem $cabina -File | Unblock-File   # fisierele luate din ZIP sunt marcate ca descarcate

New-Item -ItemType Directory -Force $date | Out-Null
try { Start-Transcript (Join-Path $date 'instalare.log') -Force | Out-Null } catch { }   # ca sa se vada dupa aceea unde s-a oprit

Write-Pas '1/6 Microsoft Edge si Python 3.13'
# fara Edge nu se pot desena ramele, deci se verifica inaintea oricarei setari
if (-not (Find-Edge)) {
    if (-not (Get-Command winget.exe -ErrorAction SilentlyContinue)) { Stop-Instalare 'instaleaza Microsoft Edge de pe microsoft.com/edge, apoi ruleaza din nou.' }
    if (-not (Confirm-Pas 'Microsoft Edge lipseste. Il instalez?')) { Stop-Instalare 'cabina are nevoie de Microsoft Edge pentru rame si ecranul complet.' }
    winget install --id Microsoft.Edge -e --source winget --silent --accept-package-agreements --accept-source-agreements
    if (-not (Find-Edge)) { Stop-Instalare 'Edge nu s-a instalat. Ia-l de pe microsoft.com/edge, apoi ruleaza din nou.' }
}
$python = Find-Python
if (-not $python) {
    if (-not (Get-Command winget.exe -ErrorAction SilentlyContinue)) { Stop-Instalare 'instaleaza Python 3.13 de pe python.org, apoi ruleaza din nou.' }
    if (-not (Confirm-Pas 'Python 3.13 lipseste. Il instalez?')) { Stop-Instalare 'cabina are nevoie de Python 3.13.' }
    winget install --id Python.Python.3.13 -e --source winget --scope user --silent --accept-package-agreements --accept-source-agreements
    $python = Find-Python
    if (-not $python) { Stop-Instalare 'Python nu s-a instalat. Incearca de pe python.org.' }
}
Write-Host "gasit: $python"

Write-Pas '2/6 Aplicatia cabinei (cateva minute la prima instalare)'
$venv = Join-Path $cabina 'venv\Scripts\python.exe'
$bun = $false
if (Test-Path $venv) { try { $bun = (& $venv -c 'import sys; print(sys.prefix)') -eq (Join-Path $cabina 'venv') } catch { } }
# un venv copiat de pe alt calculator nu merge; se reface
if (-not $bun) { & $python -m venv --clear (Join-Path $cabina 'venv'); if ($LASTEXITCODE -ne 0) { Stop-Instalare 'nu am putut crea folderul venv.' } }
& $venv -m pip install --disable-pip-version-check -q -r (Join-Path $cabina 'requirements.txt')
if ($LASTEXITCODE -ne 0) { Stop-Instalare 'photobooth-app nu s-a instalat. Verifica internetul.' }
# cu un Visual C++ vechi sau lipsa, onnxruntime opreste Python fara mesaj (vazut cu 14.24)
function Test-Onnx { try { & $venv -c 'import onnxruntime' 2>$null | Out-Null } catch { }; return $LASTEXITCODE -eq 0 }
if (-not (Test-Onnx)) {
    if (-not (Get-Command winget.exe -ErrorAction SilentlyContinue)) { Stop-Instalare 'instaleaza Microsoft Visual C++ Redistributable x64 de pe microsoft.com, apoi ruleaza din nou.' }
    if (-not (Confirm-Pas 'Microsoft Visual C++ lipseste sau e prea vechi. Il instalez?')) { Stop-Instalare 'cabina are nevoie de Microsoft Visual C++ Redistributable x64 la zi.' }
    winget install --id Microsoft.VCRedist.2015+.x64 -e --source winget --silent --accept-package-agreements --accept-source-agreements
    if (-not (Test-Onnx)) { Stop-Instalare 'aplicatia tot nu porneste. Reporneste calculatorul si ruleaza din nou.' }
}
Write-Host 'instalata'

Write-Pas '3/6 digiCamControl (legatura cu aparatul)'
if (-not (Test-Path $dcc)) {
    if (Confirm-Pas 'digiCamControl 2.1.7 lipseste. Il descarc de pe SourceForge si il instalez?') {
        $kit = Join-Path $env:TEMP 'digiCamControlsetup_2.1.7.0.exe'
        [Net.ServicePointManager]::SecurityProtocol = 'Tls12'
        $ProgressPreference = 'SilentlyContinue'
        # cu numele unui browser, SourceForge trimite o pagina in loc de fisier
        Invoke-WebRequest $dccAdresa -OutFile $kit -UseBasicParsing -UserAgent 'curl/8'
        if ((Get-FileHash $kit -Algorithm SHA256).Hash -ne $dccAmprenta) { Remove-Item $kit; Stop-Instalare 'fisierul descarcat nu e cel testat; nu l-am pornit.' }
        Write-Host 'Fisier verificat. Urmeaza fereastra de instalare: pastreaza folderul propus.'
        Start-Process $kit -Wait
        Remove-Item $kit -ErrorAction SilentlyContinue
    }
}
if (Test-Path $dcc) {
    if (-not (Test-Path $dccSetari)) {
        Write-Host 'Pornesc digiCamControl o data, ca sa isi creeze setarile...'
        Start-Process $dcc
        for ($i = 0; $i -lt 40 -and -not (Test-Path $dccSetari); $i++) {
            Start-Sleep 1
            if ($i -eq 15) { Get-Process CameraControl -ErrorAction SilentlyContinue | ForEach-Object { [void]$_.CloseMainWindow() } }   # le poate scrie abia la inchidere
        }
    }
    if (Test-Path $dccSetari) {
        $t = [IO.File]::ReadAllText($dccSetari)
        if ($t -match '"UseWebserver":\s*false') {
            Close-Dcc
            $t = [IO.File]::ReadAllText($dccSetari) -replace '("UseWebserver":\s*)false', '${1}true'
            [IO.File]::WriteAllText($dccSetari, $t)
        }
        Write-Host "server web pornit in setari: $($t -match '"UseWebserver":\s*true')"
    } else { Write-Host 'ATENTIE: activeaza manual Settings > Webserver in digiCamControl.' -ForegroundColor Yellow }
} else { Write-Host 'ATENTIE: fara digiCamControl, cabina nu poate face poze.' -ForegroundColor Yellow }

Write-Pas '4/6 Imprimanta'
$lista = @(Get-Printer | Where-Object { $_.Name -notmatch 'PDF|XPS|OneNote|Fax' } | Sort-Object { $_.Name -notmatch 'Canon' }, Name)
if (-not $Imprimanta -and $lista.Count) {
    $Imprimanta = $lista[0].Name
    if (-not $Automat -and $lista.Count -gt 1) {
        for ($i = 0; $i -lt $lista.Count; $i++) { Write-Host "  $($i + 1). $($lista[$i].Name)" }
        $n = Read-Host "Pe care tiparim? [1-$($lista.Count), Enter = 1]"
        if ($n -match '^\d+$' -and [int]$n -ge 1 -and [int]$n -le $lista.Count) { $Imprimanta = $lista[[int]$n - 1].Name }
    }
}
if ($Imprimanta) { Write-Host "aleasa: $Imprimanta" } else { Write-Host 'ATENTIE: nicio imprimanta. Instaleaz-o cu driverul producatorului, apoi ruleaza din nou.' -ForegroundColor Yellow }

Write-Pas '5/6 Setarile cabinei'
# semnul ramane daca setarile se opresc la mijloc; la rularea urmatoare se iau de la capat
$neterminat = Join-Path $date 'setari_neterminate'
if (-not (Test-Path (Join-Path $date 'config\config.json')) -or (Test-Path $neterminat)) {
    Set-Content $neterminat 'instalare intrerupta'
    Invoke-Cabina (Join-Path $cabina 'configureaza.py')
    if (Test-Path (Join-Path $date 'userdata\rame\eveniment.json')) { Invoke-Cabina (Join-Path $cabina 'alegere.py'), '--din-nou' }
    else { Invoke-Cabina (Join-Path $cabina 'alegere.py'), '--nume', 'Numele vostru', '--data', (Get-Date -Format 'dd.MM.yyyy'), '--stiluri', 'nunta_eucalipt', 'nunta_trandafiri', 'nunta_monogram' }
    Invoke-Cabina (Join-Path $cabina 'invitati.py')
    Remove-Item $neterminat
} else { Write-Host 'pastrez setarile existente' }
# comanda de print contine calea folderului, deci se reface mereu
if ($Imprimanta) { Invoke-Cabina (Join-Path $cabina 'leaga_printul.py'), '--imprimanta', $Imprimanta }

Write-Pas '6/6 Verificare'
& (Join-Path $cabina 'verifica.ps1')
