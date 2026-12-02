<#
.SYNOPSIS
    Builds the FixMe release zip: dist\FixMe-<version>-win-x64.zip

    Uses a private virtual environment in .build\ (PyInstaller is installed there,
    not into your global Python). Requires Python 3 with tkinter.

    The app is built as a folder (--onedir), not a single exe: one-file builds unpack
    Python into %TEMP%, which Windows Application Control policies often block.
#>
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$version = (Select-String -Path fixme.pyw -Pattern '^APP_VERSION = "(.+)"').Matches[0].Groups[1].Value
$venv = Join-Path $PSScriptRoot '.build\venv'
if (-not (Test-Path "$venv\Scripts\python.exe")) {
    python -m venv $venv
    & "$venv\Scripts\python.exe" -m pip install --quiet --upgrade pip pyinstaller
}

$work = Join-Path $PSScriptRoot '.build'
& "$venv\Scripts\pyinstaller.exe" --noconfirm --onedir --windowed --name FixMe `
    --icon "$PSScriptRoot\fixme.ico" `
    --add-data "$PSScriptRoot\fixme.ico;." --add-data "$PSScriptRoot\fixme.png;." `
    --distpath "$work\dist" --workpath "$work\work" --specpath $work --log-level WARN `
    "$PSScriptRoot\fixme.pyw"
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed' }

$stage = Join-Path $work "FixMe-$version"
Remove-Item $stage -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory $stage | Out-Null
Copy-Item "$work\dist\FixMe" $stage -Recurse
Copy-Item install.ps1, Install.cmd, README.md $stage

New-Item -ItemType Directory dist -Force | Out-Null
$zip = Join-Path $PSScriptRoot "dist\FixMe-$version-win-x64.zip"
Remove-Item $zip -Force -ErrorAction SilentlyContinue
Compress-Archive -Path "$stage\*" -DestinationPath $zip
Write-Host "Built $zip" -ForegroundColor Green
