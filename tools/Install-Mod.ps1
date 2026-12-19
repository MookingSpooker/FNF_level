param(
    [string]$GamePath = (Join-Path $env:USERPROFILE 'Downloads\funkin-windows-64bit'),
    [ValidateSet('energize', 'kage')]
    [string]$Mod = 'energize'
)
$ErrorActionPreference = 'Stop'
# On Fighting_Version, the default Kage target is the branch game copy.
# Keep an explicitly supplied installation path available for custom builds.
if ($Mod -eq 'kage' -and -not $PSBoundParameters.ContainsKey('GamePath')) {
    & (Join-Path $PSScriptRoot 'Prepare-Fight.ps1')
    return
}
$projectRoot = Split-Path -Parent $PSScriptRoot
$source = Join-Path $projectRoot "mods\$Mod"
$metadata = Get-Content -LiteralPath (Join-Path $source '_polymod_meta.json') -Raw | ConvertFrom-Json
$gameRoot = (Resolve-Path -LiteralPath $GamePath).Path
if (-not (Test-Path -LiteralPath (Join-Path $gameRoot 'Funkin.exe'))) {
    throw "Funkin.exe is missing from $gameRoot"
}
$modsRoot = Join-Path $gameRoot 'mods'
$target = Join-Path $modsRoot $Mod
if (Test-Path -LiteralPath $target) {
    $manifest = Join-Path $target '_polymod_meta.json'
    if (-not (Test-Path -LiteralPath $manifest)) { throw "An unrelated $Mod folder already exists." }
    $existing = Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json
    if ($existing.id -ne $metadata.id) { throw "An unrelated $Mod mod already exists." }
    $backupRoot = Join-Path $projectRoot 'backups'
    New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
    $backup = Join-Path $backupRoot ("$Mod-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
    Copy-Item -LiteralPath $target -Destination $backup -Recurse
}
New-Item -ItemType Directory -Path $target -Force | Out-Null
Get-ChildItem -LiteralPath $source -Force | Copy-Item -Destination $target -Recurse -Force
Write-Host "Installed $($metadata.title) to $target"
Write-Host "Restart FNF. Open Freeplay and choose $Mod, or find $($metadata.title) in Story Mode."
