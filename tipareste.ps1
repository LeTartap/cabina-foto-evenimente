# Tipareste o poza 1800x1200 pe hartie 10x15, fara chenar. Nu schimba setarile implicite ale imprimantei.
param(
    [Parameter(Mandatory = $true)][string]$Fisier,
    [ValidateSet('OtherPhotoPaper3', 'GlossyPaperStandard', 'PhotoPaperPlusGlossy2', 'SuperPhotoSilky', 'PhotoPaperProLuster', 'MattePhoto')]
    [string]$Hartie = 'OtherPhotoPaper3',
    [string]$Imprimanta = 'Canon G600 series HTTP',
    [switch]$Simulare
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
$canon = $x.DocumentElement.GetNamespaceOfPrefix('ns0000') -match 'canon'   # si alte drivere folosesc prefixul ns0000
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
    # alta imprimanta sau driverul generic Windows: doar setarile standard (netestat pe hartie)
    $cerut = New-Object System.Printing.PrintTicket
    $cerut.PageMediaSize = New-Object System.Printing.PageMediaSize ([System.Printing.PageMediaSizeName]::NorthAmerica4x6), 384, 576
    $cerut.PageBorderless = [System.Printing.PageBorderless]::Borderless
    $cerut.PageMediaType = [System.Printing.PageMediaType]::Photographic
    $cerut.OutputQuality = [System.Printing.OutputQuality]::High
}
$bilet = $q.MergeAndValidatePrintTicket($q.UserPrintTicket, $cerut).ValidatedPrintTicket

$v = New-Object Xml
$v.Load($bilet.GetXmlStream())
$rez = @{}
foreach ($f in $v.SelectNodes("//*[local-name()='Feature']")) { $rez[($f.name -replace '^.*:')] = ($f.SelectSingleNode("*[local-name()='Option']").name -replace '^.*:') }
foreach ($k in 'PageMediaSize', 'PageOutputMediaSize', 'PageMediaType', 'PageOutputQuality', 'PageBorderless', 'PageBorderlessExpandLevel') { Write-Output "$k = $($rez[$k])" }
if ($rez.PageMediaSize -notmatch '4x6' -or $rez.PageBorderless -ne 'Borderless' -or ($canon -and $rez.PageMediaType -ne $Hartie)) { Write-Output 'EROARE: driverul nu a acceptat setarile; nu am tiparit.'; exit 1 }

$bmp = New-Object Windows.Media.Imaging.BitmapImage
$bmp.BeginInit(); $bmp.CacheOption = 'OnLoad'; $bmp.UriSource = New-Object Uri $cale; $bmp.EndInit()
$raport = $bmp.PixelWidth / $bmp.PixelHeight
$vertical = [math]::Abs($raport - 2/3) -le 0.01
if (-not $vertical -and [math]::Abs($raport - 1.5) -gt 0.02) { Write-Output "EROARE: imaginea nu e 3:2 ($($bmp.PixelWidth)x$($bmp.PixelHeight))"; exit 1 }
# pagina e pe verticala (4x6 inch = 384x576), deci o imagine pe orizontala se roteste cu 90 de grade
$vis = New-Object Windows.Media.DrawingVisual
$dc = $vis.RenderOpen()
if ($vertical) {
    $dc.DrawImage($bmp, (New-Object Windows.Rect 0, 0, 384, 576))
} else {
    $dc.PushTransform((New-Object Windows.Media.MatrixTransform 0, 1, -1, 0, 384, 0))
    $dc.DrawImage($bmp, (New-Object Windows.Rect 0, 0, 576, 384))
    $dc.Pop()
}
$dc.Close()
if ($Simulare -or $env:CABINA_SIMULARE) { Write-Output 'Simulare: nimic trimis.'; exit 0 }
$q.CurrentJobSettings.Description = 'Cabina foto 10x15'
[System.Printing.PrintQueue]::CreateXpsDocumentWriter($q).Write($vis, $bilet)
Write-Output 'Trimis la imprimanta.'
