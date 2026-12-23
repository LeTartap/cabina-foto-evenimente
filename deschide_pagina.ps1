# Asteapta cabina si deschide pagina ei; -Invitati = ecran complet, in romana, fara conturile utilizatorului.
param([switch]$Invitati, [switch]$Pregatire)
$u = 'http://127.0.0.1:8000'
for ($i = 0; $i -lt 60; $i++) {
    try { $null = Invoke-WebRequest "$u/api/mediacollection/" -UseBasicParsing -TimeoutSec 2; break } catch { Start-Sleep -Seconds 1 }
}
if ($i -eq 60) { exit 1 }
if ($Invitati) {
    $profilEdge = Join-Path $PSScriptRoot 'date\edge_invitati'
    # fara intrebarea "Traduceti pagina?" (doar in profilul cabinei)
    $pref = Join-Path $profilEdge 'Default\Preferences'
    New-Item -ItemType Directory -Force (Split-Path $pref) | Out-Null
    $j = if (Test-Path $pref) { [IO.File]::ReadAllText($pref) | ConvertFrom-Json } else { New-Object PSObject }
    $j | Add-Member -Force translate ([pscustomobject]@{ enabled = $false })
    [IO.File]::WriteAllText($pref, ($j | ConvertTo-Json -Depth 60 -Compress))
    Start-Process msedge.exe -ArgumentList "--kiosk $u/?invitati=1", '--edge-kiosk-type=fullscreen', '--lang=ro', '--no-first-run', '--disable-pinch', '--disable-features=Translate,msEdgeTranslate', '--hide-crash-restore-bubble', "--user-data-dir=`"$profilEdge`""
} elseif ($Pregatire) {
    Start-Process "$u/cabina/pregatire"
} else {
    Start-Process $u
}
