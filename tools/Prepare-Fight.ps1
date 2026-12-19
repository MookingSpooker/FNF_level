param([string]$GamePath = (Join-Path $env:USERPROFILE 'Downloads\funkin-windows-64bit'))
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$target = Join-Path $root 'dist\Fighting_Version'
$mod = Join-Path $root 'mods\kage'
if (-not (Test-Path -LiteralPath (Join-Path $target 'Funkin.exe'))) {
    $source = (Resolve-Path -LiteralPath $GamePath).Path
    if (-not (Test-Path -LiteralPath (Join-Path $source 'Funkin.exe'))) {
        throw "Funkin.exe is missing from $source"
    }
    # Keep this branch's assets independent of the Downloads installation.
    New-Item -ItemType Directory -Path $target -Force | Out-Null
    foreach ($item in 'assets', 'manifest', 'plugins', 'lime.ndll', 'libvlc.dll', 'libvlccore.dll', 'LICENSE.md', 'Funkin.exe') {
        Copy-Item -LiteralPath (Join-Path $source $item) -Destination $target -Recurse -Force
    }
}
$destination = Join-Path $target 'mods\kage'
New-Item -ItemType Directory -Path $destination -Force | Out-Null
Get-ChildItem -LiteralPath $mod -Force | Copy-Item -Destination $destination -Recurse -Force
Write-Host "Fighting Version ready at $target"
