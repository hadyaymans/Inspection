$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$app = New-Object -ComObject PowerPoint.Application
$before = $app.Presentations.Count
$p = $app.Presentations.Open("$dir\deck.pptx", $true, $false, $false)
$i = 1
foreach ($s in $p.Slides) { $s.Export("$dir\png\slide$i.png", "PNG", 1600, 900); $i++ }
$p.Close()
if ($before -eq 0 -and $app.Presentations.Count -eq 0) { $app.Quit() }
"exported $($i-1)"
