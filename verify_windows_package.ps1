param(
    [Parameter(Mandatory=$true)][string]$Folder,
    [Parameter(Mandatory=$true)][string]$ExeName,
    [string[]]$AppArgs = @()
)
$ErrorActionPreference = 'Stop'
$folderPath = (Resolve-Path $Folder).Path
$exe = Join-Path $folderPath $ExeName
foreach ($name in @($ExeName, 'SDL3.dll', 'SDL2.dll', 'libpixman-1-0.dll')) {
    if (-not (Test-Path (Join-Path $folderPath $name) -PathType Leaf)) {
        throw "Missing packaged file: $name"
    }
}
# Load SDL from the package, not from the MSYS2 installation.
$env:LIBRESPRITE_SMOKE_FOLDER = $folderPath
@'
import ctypes, os
from pathlib import Path
folder = Path(os.environ["LIBRESPRITE_SMOKE_FOLDER"])
with os.add_dll_directory(str(folder)):
    sdl = ctypes.WinDLL(str(folder / "SDL3.dll"))
    sdl.SDL_GetVersion.restype = ctypes.c_int
    version = sdl.SDL_GetVersion()
    print("Bundled SDL3 version:", version // 1000000, (version // 1000) % 1000, version % 1000)
    assert version >= 3002012, "SDL3 runtime too old"
'@ | python -
if ($LASTEXITCODE -ne 0) { throw 'SDL runtime check failed' }

$oldPath = $env:PATH
try {
    $env:PATH = "$folderPath;$env:SystemRoot\System32;$env:SystemRoot"
    $start = @{
        FilePath = $exe
        WorkingDirectory = $folderPath
        PassThru = $true
        NoNewWindow = $true
    }
    if ($AppArgs.Count -gt 0) { $start.ArgumentList = $AppArgs }
    $p = Start-Process @start
    if (-not $p.WaitForExit(30000)) {
        $p.Kill()
        throw "$ExeName failed to exit within the smoke test timeout"
    }
    if ($p.ExitCode -ne 0) {
        $status = '{0:X8}' -f $p.ExitCode
        throw "$ExeName exited with $($p.ExitCode) (0x$status)"
    }
    Write-Host "$ExeName startup check passed."
} finally {
    $env:PATH = $oldPath
}
