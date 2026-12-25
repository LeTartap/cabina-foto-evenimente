# Tipareste o poza 1800x1200 pe hartie 10x15, fara chenar. Nu schimba setarile implicite ale imprimantei.
param(
    [Parameter(Mandatory = $true)][string]$Fisier,
    [ValidateSet('OtherPhotoPaper3', 'GlossyPaperStandard', 'PhotoPaperPlusGlossy2', 'SuperPhotoSilky', 'PhotoPaperProLuster', 'MattePhoto')]
    [string]$Hartie = 'OtherPhotoPaper3',
    [string]$Imprimanta = 'Canon G600 series HTTP',
    [switch]$Simulare,
    [switch]$Standard   # sare peste setarile speciale Canon; util la probe
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Printing, ReachFramework, PresentationCore, PresentationFramework, WindowsBase
$cale = (Resolve-Path $Fisier).Path
$q = (New-Object System.Printing.LocalPrintServer).GetPrintQueue($Imprimanta)
$q.Refresh()
if ($q.IsOffline -or $q.IsOutOfPaper -or $q.IsPaperJammed -or $q.IsInError) { Write-Output "EROARE imprimanta: $($q.QueueStatus)"; exit 1 }

# porneste de la setarile existente si schimba doar ce tine de 10x15
$x = New-Object Xml
$x.Load($q.UserPrintTicket.GetXmlStream())
# si alte drivere folosesc prefixul ns0000, iar alte modele Canon (SELPHY) nu au aceleasi setari
$canon = -not $Standard -and $x.DocumentElement.GetNamespaceOfPrefix('ns0000') -match 'canon' -and
    $x.SelectSingleNode("//*[local-name()='Feature' and @name='ns0000:PageBorderlessExpandLevel']")
$lat = 384.0; $inalt = 576.0   # 4x6 inch, in 1/96 inch
function Set-Optiune([string]$feature, [string]$optiune) {
    $f = $x.SelectSingleNode("//*[local-name()='Feature' and @name='$feature']")
    if (-not $f) { throw "Lipseste setarea $feature" }
    foreach ($o in @($f.SelectNodes("*[local-name()='Option']"))) { [void]$f.RemoveChild($o) }
    $o = $x.CreateElement($x.DocumentElement.Prefix, 'Option', $x.DocumentElement.NamespaceURI)
    $o.SetAttribute('name', $optiune)
    [void]$f.AppendChild($o)
}
if ($canon) {
    Set-Optiune 'psk:PageMediaSize' 'psk:NorthAmerica4x6'
    Set-Optiune 'ns0000:PageOutputMediaSize' 'psk:NorthAmerica4x6'
    Set-Optiune 'psk:PageMediaType' "ns0000:$Hartie"
    Set-Optiune 'psk:PageOutputQuality' 'psk:High'
    Set-Optiune 'psk:PageBorderless' 'psk:Borderless'
    Set-Optiune 'ns0000:PageBorderlessExpandLevel' 'ns0000:Level_1'
    $ms = New-Object IO.MemoryStream
    $x.Save($ms); $ms.Position = 0
    $cerut = New-Object System.Printing.PrintTicket $ms
} else {
    # alta imprimanta sau driverul generic Windows: marimea cea mai apropiata de 10x15 din ce ofera driverul (SELPHY: 100x148 mm)
    $poate = $q.GetPrintCapabilities($q.UserPrintTicket)
    $marime = $poate.PageMediaSizeCapability |
        Where-Object { $_.Width -and $_.Height -and [math]::Abs($_.Width - 384) -le 12 -and [math]::Abs($_.Height - 576) -le 20 } |
        Sort-Object { [math]::Abs($_.Width - 384) + [math]::Abs($_.Height - 576) } | Select-Object -First 1
    if ($marime) {
        $lat = [double]$marime.Width; $inalt = [double]$marime.Height
        $cerut = New-Object System.Printing.PrintTicket
        $cerut.PageMediaSize = $marime
        $cerut.PageOrientation = [System.Printing.PageOrientation]::Portrait
        if ($poate.PageBorderlessCapability -contains [System.Printing.PageBorderless]::Borderless) { $cerut.PageBorderless = [System.Printing.PageBorderless]::Borderless }
        if ($poate.PageMediaTypeCapability -contains [System.Printing.PageMediaType]::Photographic) { $cerut.PageMediaType = [System.Printing.PageMediaType]::Photographic }
        if ($poate.OutputQualityCapability -contains [System.Printing.OutputQuality]::High) { $cerut.OutputQuality = [System.Printing.OutputQuality]::High }
    } else {
        # driverul Canon SELPHY isi numeste singur hartiile ("P borderless 4x6..."), deci se cauta in lista lui, dupa marime (microni)
        $lista = New-Object Xml
        $lista.Load($q.GetPrintCapabilitiesAsXml($q.UserPrintTicket))
        $gasite = foreach ($o in $lista.SelectNodes("//*[local-name()='Feature' and @name='psk:PageMediaSize']/*[local-name()='Option' and @name]")) {
            $w = $o.SelectSingleNode("*[@name='psk:MediaSizeWidth']/*[local-name()='Value']")
            $h = $o.SelectSingleNode("*[@name='psk:MediaSizeHeight']/*[local-name()='Value']")
            if (-not $w -or -not $h) { continue }
            $w = [double]$w.InnerText * 96 / 25400; $h = [double]$h.InnerText * 96 / 25400
            if ([math]::Abs($w - 384) -gt 12 -or [math]::Abs($h - 576) -gt 20) { continue }
            $d = $o.SelectSingleNode("*[@name='psk:DisplayName']/*[local-name()='Value']")
            $d = if ($d) { $d.InnerText } else { '' }
            [pscustomobject]@{ Nume = $o.GetAttribute('name'); Lat = $w; Inalt = $h; Text = $d
                Chenar = $(if ($d -match 'borderless') { 0 } elseif ($d -match 'border') { 2 } else { 1 })
                Diferenta = [math]::Abs($w - 384) + [math]::Abs($h - 576) }
        }
        $ales = $gasite | Sort-Object Chenar, Diferenta | Select-Object -First 1
        if (-not $ales) { Write-Output 'EROARE: driverul nu ofera hartie 10x15; nu am tiparit.'; exit 1 }
        Write-Output "Hartia driverului: $($ales.Text)"
        $lat = $ales.Lat; $inalt = $ales.Inalt
        # acelasi spatiu de nume poate avea alt prefix in tichet
        $pre, $scurt = $ales.Nume -split ':', 2
        $spatiu = $lista.DocumentElement.GetNamespaceOfPrefix($pre)
        $preTichet = $x.DocumentElement.GetPrefixOfNamespace($spatiu)
        if (-not $preTichet) { $preTichet = 'cabina'; $x.DocumentElement.SetAttribute("xmlns:$preTichet", $spatiu) }
        Set-Optiune 'psk:PageMediaSize' "${preTichet}:$scurt"
        # desenul e pe verticala, iar tichetul utilizatorului poate fi Landscape
        if ($x.SelectSingleNode("//*[local-name()='Feature' and @name='psk:PageOrientation']")) { Set-Optiune 'psk:PageOrientation' 'psk:Portrait' }
        $ms = New-Object IO.MemoryStream
        $x.Save($ms); $ms.Position = 0
        $cerut = New-Object System.Printing.PrintTicket $ms
    }
}
$bilet = $q.MergeAndValidatePrintTicket($q.UserPrintTicket, $cerut).ValidatedPrintTicket

$v = New-Object Xml
$v.Load($bilet.GetXmlStream())
$rez = @{}
foreach ($f in $v.SelectNodes("//*[local-name()='Feature']")) { $rez[($f.name -replace '^.*:')] = ($f.SelectSingleNode("*[local-name()='Option']").name -replace '^.*:') }
foreach ($k in 'PageMediaSize', 'PageOrientation', 'PageOutputMediaSize', 'PageMediaType', 'PageOutputQuality', 'PageBorderless', 'PageBorderlessExpandLevel') { Write-Output "$k = $($rez[$k])" }
if ($canon) { $acceptat = $rez.PageMediaSize -match '4x6' -and $rez.PageBorderless -eq 'Borderless' -and $rez.PageMediaType -eq $Hartie }
elseif ($ales) { $acceptat = $rez.PageMediaSize -eq $scurt -and $rez.PageOrientation -in $null, 'Portrait' }
else { $acceptat = $bilet.PageMediaSize.Width -and [math]::Abs($bilet.PageMediaSize.Width - $lat) -lt 1 -and [math]::Abs($bilet.PageMediaSize.Height - $inalt) -lt 1 }
if (-not $acceptat) { Write-Output 'EROARE: driverul nu a acceptat setarile; nu am tiparit.'; exit 1 }
if (-not $canon) {
    Write-Output ('Hartie = {0:0} x {1:0} mm' -f ($lat * 25.4 / 96), ($inalt * 25.4 / 96))
    # unele drivere raporteaza margini desi imprimanta tipareste pana la margine; se vede abia pe hartie
    $zona = $q.GetPrintCapabilities($bilet).PageImageableArea
    if ($bilet.PageBorderless -ne 'Borderless' -and (-not $zona -or $zona.ExtentWidth -lt $lat - 1 -or $zona.ExtentHeight -lt $inalt - 1)) {
        Write-Output 'ATENTIE: driverul nu confirma printul fara chenar; verifica pe o foaie de proba.'
    }
}

$bmp = New-Object Windows.Media.Imaging.BitmapImage
$bmp.BeginInit(); $bmp.CacheOption = 'OnLoad'; $bmp.UriSource = New-Object Uri $cale; $bmp.EndInit()
$raport = $bmp.PixelWidth / $bmp.PixelHeight
$vertical = [math]::Abs($raport - 2/3) -le 0.01
if (-not $vertical -and [math]::Abs($raport - 1.5) -gt 0.02) { Write-Output "EROARE: imaginea nu e 3:2 ($($bmp.PixelWidth)x$($bmp.PixelHeight))"; exit 1 }
# desenul e pe verticala (384x576), deci o imagine pe orizontala se roteste cu 90 de grade.
# Pe alta marime umple toata foaia, centrat; la 100x148 mm se pierde cam 1 mm la capete.
$vis = New-Object Windows.Media.DrawingVisual
$dc = $vis.RenderOpen()
$sc = [math]::Max($lat / 384, $inalt / 576)
$dc.PushTransform((New-Object Windows.Media.MatrixTransform $sc, 0, 0, $sc, (($lat - 384 * $sc) / 2), (($inalt - 576 * $sc) / 2)))
if ($vertical) {
    $dc.DrawImage($bmp, (New-Object Windows.Rect 0, 0, 384, 576))
} else {
    $dc.PushTransform((New-Object Windows.Media.MatrixTransform 0, 1, -1, 0, 384, 0))
    $dc.DrawImage($bmp, (New-Object Windows.Rect 0, 0, 576, 384))
    $dc.Pop()
}
$dc.Pop()
$dc.Close()
if ($Simulare -or $env:CABINA_SIMULARE) { Write-Output 'Simulare: nimic trimis.'; exit 0 }
$q.CurrentJobSettings.Description = 'Cabina foto 10x15'
[System.Printing.PrintQueue]::CreateXpsDocumentWriter($q).Write($vis, $bilet)
Write-Output 'Trimis la imprimanta.'
