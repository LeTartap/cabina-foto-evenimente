# Face un ZIP pentru mutarea cabinei pe alt calculator: codul, ramele si evenimentul curent. Fara poze, parole sau jurnale.
param([string]$Iesire = (Join-Path $PSScriptRoot 'Cabina foto - pachet.zip'))
$ErrorActionPreference = 'Stop'
$t = Join-Path $env:TEMP "cabina_pachet_$PID"
$d = Join-Path $t 'Cabina'
New-Item -ItemType Directory -Force $d | Out-Null
try {
    Get-ChildItem $PSScriptRoot -File | Where-Object { $_.Extension -in '.py', '.js', '.html', '.ps1', '.cmd', '.md', '.txt' -or $_.Name -eq 'LICENSE' } | Copy-Item -Destination $d
    foreach ($x in 'docs', 'surse', 'date\userdata\rame') {
        $s = Join-Path $PSScriptRoot $x
        if (Test-Path $s) { New-Item -ItemType Directory -Force (Split-Path (Join-Path $d $x)) | Out-Null; Copy-Item $s (Join-Path $d $x) -Recurse }
    }
    Compress-Archive $d $Iesire -Force
} finally { Remove-Item $t -Recurse -Force }
Write-Host "Gata: $Iesire ($([math]::Round((Get-Item $Iesire).Length / 1MB, 1)) MB)"
