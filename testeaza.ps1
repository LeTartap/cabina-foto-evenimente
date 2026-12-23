# Test rapid: declanseaza prin cabina si asteapta rezultatul de 1800x1200 (sub un minut).
param([ValidateSet('image', 'collage')][string[]]$Actiune = @('image'))
$u = 'http://127.0.0.1:8000'; $d = Join-Path $PSScriptRoot 'date'
Add-Type -AssemblyName System.Drawing
function Get-Dimensiune($cale) {
    try { $i = [Drawing.Image]::FromFile($cale); $r = "$($i.Width)x$($i.Height)"; $i.Dispose(); $r } catch { 'inca se scrie' }
}
$sw = [Diagnostics.Stopwatch]::StartNew(); $ok = $false
while ($sw.Elapsed.TotalSeconds -lt 25 -and -not $ok) {
    try { $null = Invoke-WebRequest "$u/api/mediacollection/" -UseBasicParsing -TimeoutSec 2; $ok = $true } catch { Start-Sleep -Milliseconds 400 }
}
"cabina raspunde: $ok"
if (-not $ok) { exit 1 }
Start-Sleep -Seconds 4
foreach ($a in $Actiune) {
    $start = Get-Date; $sw.Restart(); $gata = $null; $esec = $false
    $limita = if ($a -eq 'collage') { 26 } else { 14 }
    try { $null = Invoke-WebRequest "$u/api/actions/$a/0" -UseBasicParsing -TimeoutSec 5 } catch { "${a}: $($_.Exception.Message)" }
    while ($sw.Elapsed.TotalSeconds -lt $limita -and -not $gata -and -not $esec) {
        Start-Sleep -Milliseconds 300
        $gata = Get-ChildItem "$d\media\processed_full" -Recurse -File | Where-Object { $_.LastWriteTime -gt $start -and (Get-Dimensiune $_.FullName) -eq '1800x1200' } | Select-Object -First 1
        $log = Get-ChildItem "$d\log" | Sort-Object LastWriteTime | Select-Object -Last 1
        $esec = [bool](Get-Content $log.FullName -Tail 80 | Select-String '^(\S+ \S+),.*the job failed' | Where-Object { [datetime]$_.Matches[0].Groups[1].Value -gt $start })
    }
    "=== $a - durata: $([math]::Round($sw.Elapsed.TotalSeconds,1)) s; esec: $esec; rezultat: $($gata.FullName)"
    Get-ChildItem "$d\media" -Recurse -File | Where-Object { $_.LastWriteTime -gt $start } | ForEach-Object { "  $($_.Directory.Name)\$($_.Name) $(Get-Dimensiune $_.FullName)" }
    Start-Sleep -Seconds 2
}
Get-Content $log.FullName -Tail 150 | Select-String 'ERROR|CRITICAL' | Select-Object -Last 8 | ForEach-Object { $_.Line }
