param(
  [string]$Destination = "$HOME\.codex\skills\xhs-topic-organizer-skill",
  [switch]$SkipBootstrap
)

$ErrorActionPreference = 'Stop'
$source = Split-Path -Parent $MyInvocation.MyCommand.Path
$sourceResolved = (Resolve-Path -LiteralPath $source).Path
$sameLocation = $false
if (Test-Path -LiteralPath $Destination) {
  $sameLocation = $sourceResolved -eq (Resolve-Path -LiteralPath $Destination).Path
}
if (-not $sameLocation) {
  New-Item -ItemType Directory -Force -Path $Destination | Out-Null
  Get-ChildItem -LiteralPath $source -Force |
    Where-Object { $_.Name -notin @('.runtime', '.git') } |
    Copy-Item -Destination $Destination -Recurse -Force
}
Write-Output "Installed: $Destination"

if (-not $SkipBootstrap) {
  $python = Get-Command python -ErrorAction SilentlyContinue
  if (-not $python) { $python = Get-Command py -ErrorAction SilentlyContinue }
  if (-not $python) {
    throw 'Python 3 is required for the one-time bootstrap.'
  }
  & $python.Source "$Destination\scripts\bootstrap.py" install
  if ($LASTEXITCODE -ne 0) { throw "Bootstrap failed with exit code $LASTEXITCODE" }
}

Write-Output 'Open a new task and invoke: /xhs-topic-organizer-skill <material folders> 按我们流程走'
