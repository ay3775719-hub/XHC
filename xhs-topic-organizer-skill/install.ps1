param([string]$Destination = "$HOME\.codex\skills\xhs-topic-organizer-skill")
$source = Split-Path -Parent $MyInvocation.MyCommand.Path
if ((Test-Path -LiteralPath $Destination) -and
    ((Resolve-Path -LiteralPath $source).Path -eq (Resolve-Path -LiteralPath $Destination).Path)) {
  Write-Output "Already installed: $Destination"
  exit 0
}
New-Item -ItemType Directory -Force -Path $Destination | Out-Null
Get-ChildItem -LiteralPath $source -Force | Copy-Item -Destination $Destination -Recurse -Force
Write-Output "Installed: $Destination"
