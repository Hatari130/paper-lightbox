param(
  [Parameter(Mandatory=$true)][string]$HtmlPath,
  [Parameter(Mandatory=$true)][string]$OutPng,
  [int]$Width = 1460,
  [int]$Height = 920
)

$ErrorActionPreference = "Stop"
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$tmp = Join-Path $env:TEMP ("paper_lightbox_" + [Guid]::NewGuid().ToString("N") + ".png")
$profile = Join-Path $env:TEMP ("edge_pl_" + [Guid]::NewGuid().ToString("N"))
$uri = [System.Uri]::new((Resolve-Path $HtmlPath).Path).AbsoluteUri

Start-Process -FilePath $edge -ArgumentList `
  "--headless=new", `
  "--disable-gpu", `
  "--user-data-dir=$profile", `
  "--window-size=$Width,$Height", `
  "--virtual-time-budget=3500", `
  "--screenshot=$tmp", `
  $uri -Wait

if (-not (Test-Path $tmp)) {
  throw "Edge failed to generate screenshot at $tmp"
}
Copy-Item $tmp $OutPng -Force
Remove-Item $tmp -Force -ErrorAction SilentlyContinue
Remove-Item $profile -Recurse -Force -ErrorAction SilentlyContinue
Write-Output "OK: $OutPng ($((Get-Item $OutPng).Length) bytes)"
