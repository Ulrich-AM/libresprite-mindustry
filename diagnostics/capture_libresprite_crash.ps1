# Enable Windows Error Reporting dumps for LibreSprite.
# Run in PowerShell with normal user permissions, not as administrator.
# You can disable later with: .\capture_libresprite_crash.ps1 -Disable
param([switch]$Disable)

$ErrorActionPreference = 'Stop'
$path = 'HKCU:\Software\Microsoft\Windows\Windows Error Reporting\LocalDumps\libresprite.exe'
$dumps = Join-Path $env:LOCALAPPDATA 'LibreSpriteMindustry\CrashDumps'
if ($Disable) {
  if (Test-Path $path) {
    Remove-Item $path -Recurse -Force
  }
  Write-Host 'Disabled LibreSprite-specific crash dumps.'
  exit 0
}
New-Item -ItemType Directory -Force -Path $dumps | Out-Null
New-Item -Path $path -Force | Out-Null
New-ItemProperty -Path $path -Name DumpFolder -PropertyType ExpandString -Value $dumps -Force | Out-Null
New-ItemProperty -Path $path -Name DumpCount -PropertyType DWord -Value 5 -Force | Out-Null
New-ItemProperty -Path $path -Name DumpType -PropertyType DWord -Value 2 -Force | Out-Null
Write-Host ''
Write-Host 'Crash dumps enabled for libresprite.exe.'
Write-Host "If it crashes without warning, inspect: $dumps"
Write-Host 'Crash dumps may contain opened artwork, file paths, and other private data.'
Write-Host 'Do not post full dumps publicly. Compress them and share only if comfortable.'
Write-Host ''
Write-Host 'Windows Error Reporting may not capture deliberate process termination.'
