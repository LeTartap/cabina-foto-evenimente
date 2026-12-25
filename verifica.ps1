# Arata ce e in regula si ce lipseste pe calculatorul acesta. Nu schimba nimic si nu tipareste.
$cabina = $PSScriptRoot
$script:lipsuri = 0
function Write-Stare([string]$Ce, [bool]$Bun, [string]$Detalii, [string]$Rezolvare, [switch]$DoarAtentie) {
    if ($Bun) { Write-Host '  [OK]      ' -ForegroundColor Green -NoNewline; Write-Host "$Ce  $Detalii"; return }
    if ($DoarAtentie) { Write-Host '  [ATENTIE] ' -ForegroundColor Yellow -NoNewline } else { $script:lipsuri++; Write-Host '  [LIPSA]   ' -ForegroundColor Red -NoNewline }
    Write-Host "$Ce  $Detalii"
    Write-Host "              -> $Rezolvare"
}

$venv = Join-Path $cabina 'venv\Scripts\python.exe'
$v = if (Test-Path $venv) { try { & $venv -c 'from importlib.metadata import version; print(version(\"photobooth-app\"))' } catch { } }
Write-Stare 'photobooth-app' ($v -eq '9.2.2') "$v" 'ruleaza Instaleaza.cmd'

$edge = "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe" | Where-Object { Test-Path $_ } | Select-Object -First 1
Write-Stare 'Microsoft Edge' ([bool]$edge) '' 'instaleaza Edge; deseneaza ramele si arata ecranul complet'
$f = @('Gabriola.ttf', 'pala.ttf', 'palai.ttf', 'georgia.ttf' | Where-Object { -not (Test-Path "$env:windir\Fonts\$_") })
Write-Stare 'Fonturile sabloanelor' ($f.Count -eq 0) ($f -join ', ') 'copiaza fonturile lipsa de pe un Windows care le are'

$dcc = Test-Path 'C:\Program Files (x86)\digiCamControl\CameraControl.exe'
Write-Stare 'digiCamControl' $dcc '' 'ruleaza Instaleaza.cmd'
$s = 'C:\ProgramData\digiCamControl\settings.json'
if ($dcc) { Write-Stare 'Serverul web digiCamControl' ((Test-Path $s) -and [IO.File]::ReadAllText($s) -match '"UseWebserver":\s*true') '' 'activeaza Settings > Webserver in digiCamControl, apoi reporneste-l' }

$aparat = @(Get-PnpDevice -PresentOnly -Class WPD, Image -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -match 'VID_04B0' })   # 04B0 = Nikon
Write-Stare 'Aparatul Nikon pe USB' ($aparat.Count -gt 0) "$($aparat[0].FriendlyName)" 'porneste aparatul si verifica un cablu USB de date' -DoarAtentie

$cfg = Join-Path $cabina 'date\config\config.json'
$c = if (Test-Path $cfg) { [IO.File]::ReadAllText($cfg, [Text.Encoding]::UTF8) | ConvertFrom-Json }
Write-Stare 'Setarile cabinei' ([bool]$c) '' 'ruleaza Instaleaza.cmd'
if ($c) {
    $print = $c.share.actions[0].processing
    $nume = $print.printer_name
    $legat = $print.share_command -match [regex]::Escape(((Join-Path $cabina 'tipareste.ps1') -replace '\\', '/'))
    $exista = $nume -and [bool](Get-Printer -Name $nume -ErrorAction SilentlyContinue)
    Write-Stare 'Butonul de print' ($legat -and $exista) "$nume" 'conecteaza imprimanta si ruleaza Instaleaza.cmd'
    if ($legat -and $exista) {
        Add-Type -AssemblyName System.Drawing
        $proba = Join-Path $env:TEMP "cabina_proba_$PID.jpg"
        $b = New-Object Drawing.Bitmap 1800, 1200; $b.Save($proba, [Drawing.Imaging.ImageFormat]::Jpeg); $b.Dispose()
        $r = @(powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File (Join-Path $cabina 'tipareste.ps1') -Fisier $proba -Imprimanta $nume -Simulare)
        Write-Stare 'Setarile 10x15 fara chenar' ($LASTEXITCODE -eq 0) '(simulare, fara hartie)' "$(($r | Select-Object -Last 1))"
        $r | Where-Object { $_ -match '^(Hartie|ATENTIE)' } | ForEach-Object { Write-Host "              $_" }
        Remove-Item $proba
    }
    Write-Stare 'Parola de Admin' ($c.common.admin_password -ne '0000') '' 'e inca 0000; schimb-o din Admin' -DoarAtentie
}

$liber = [math]::Round((Get-PSDrive $cabina.Substring(0, 1)).Free / 1GB)
Write-Stare 'Loc liber pe disc' ($liber -ge 20) "$liber GB" 'elibereaza spatiu; o seara poate ocupa cativa GB' -DoarAtentie
$b = @(Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue)
if ($b.Count) { Write-Stare 'Alimentare' ($b[0].BatteryStatus -ne 1) '' 'laptopul merge pe baterie; pune-l la priza' -DoarAtentie }
Write-Stare 'Firewall Windows' ((Get-Service mpssvc).Status -eq 'Running') '' 'nu ruleaza; foloseste doar o retea de incredere si verifica Windows Security' -DoarAtentie

if ($script:lipsuri) { Write-Host "`nMai sunt $script:lipsuri lucruri de rezolvat." -ForegroundColor Red; exit 1 }
Write-Host "`nGata. Porneste cu 'Pregateste evenimentul.cmd'." -ForegroundColor Green
exit 0
