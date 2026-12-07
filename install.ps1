<#
.SYNOPSIS
    Installs (or uninstalls) FixMe for the current user. No admin rights needed.

.DESCRIPTION
    Double-click Install.cmd, or run:
        powershell -ExecutionPolicy Bypass -File install.ps1             # install / update
        powershell -ExecutionPolicy Bypass -File install.ps1 -Uninstall  # remove

    Works from the release zip (uses FixMe\FixMe.exe, no Python needed) or from a
    source checkout (uses fixme.pyw with your installed Python).

    -Update is used by FixMe's "Install update" button: no questions, waits for FixMe
    to close, and writes a log to %TEMP%\fixme-update.log.
#>
param([switch]$Uninstall, [switch]$NoLaunch, [switch]$Update)

$ErrorActionPreference = 'Stop'
$AppDir   = Join-Path $env:LOCALAPPDATA 'Programs\FixMe'
$MenuLink = Join-Path ([Environment]::GetFolderPath('Programs')) 'FixMe.lnk'
$BootLink = Join-Path ([Environment]::GetFolderPath('Startup')) 'FixMe.lnk'
if ($Update) { Start-Transcript (Join-Path $env:TEMP 'fixme-update.log') -Force | Out-Null }

function Say($text, $color = 'Gray') { Write-Host $text -ForegroundColor $color }

function Get-FixMe {
    Get-CimInstance Win32_Process | Where-Object {
        $_.Name -eq 'FixMe.exe' -or ($_.Name -like 'python*.exe' -and $_.CommandLine -like '*fixme.pyw*')
    }
}

function Stop-FixMe {
    if ($Update) {  # FixMe closes itself after starting the update: give it time to clean up
        for ($i = 0; $i -lt 40 -and (Get-FixMe); $i++) { Start-Sleep -Milliseconds 250 }
    }
    Get-FixMe | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Milliseconds 700
}

function New-Shortcut($path, $target, $arguments, $icon) {
    $s = (New-Object -ComObject WScript.Shell).CreateShortcut($path)
    $s.TargetPath = $target
    $s.Arguments = $arguments
    $s.WorkingDirectory = $AppDir
    $s.IconLocation = "$icon,0"
    $s.Description = 'FixMe - fix your typing with GitHub Copilot'
    $s.Save()
}

function Get-CopilotLogin {
    $home_ = if ($env:COPILOT_HOME) { $env:COPILOT_HOME } else { Join-Path $HOME '.copilot' }
    $cfg = Join-Path $home_ 'config.json'
    if (-not (Test-Path $cfg)) { return $null }
    try {
        $json = (Get-Content $cfg -Raw) -replace '(?m)^\s*//.*$', '' | ConvertFrom-Json
        if ($json.lastLoggedInUser.login) { return $json.lastLoggedInUser.login }
        if ($json.loggedInUsers) { return $json.loggedInUsers[0].login }
    } catch { }
    return $null
}

# ------------------------------------------------------------------ uninstall
if ($Uninstall) {
    Say 'Removing FixMe...' Cyan
    Stop-FixMe
    Remove-Item $MenuLink, $BootLink -Force -ErrorAction SilentlyContinue
    Remove-Item $AppDir -Recurse -Force -ErrorAction SilentlyContinue
    Say 'FixMe was removed. (Your settings file ~\.fixme.json was kept.)' Green
    Say 'If you pinned FixMe to the taskbar, right-click it and choose "Unpin from taskbar".'
    return
}

# ------------------------------------------------------------------ install
Say "`nInstalling FixMe..." Cyan
$here = $PSScriptRoot
$exeSource = Join-Path $here 'FixMe\FixMe.exe'
$pywSource = Join-Path $here 'fixme.pyw'
if ((Resolve-Path $here).Path.TrimEnd('\') -ieq $AppDir.TrimEnd('\')) {
    Say 'Run this from the unzipped release folder (this copy is only for -Uninstall).' Red
    exit 1
}

Stop-FixMe
Remove-Item $AppDir -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory $AppDir -Force | Out-Null

if (Test-Path $exeSource) {
    Copy-Item (Join-Path $here 'FixMe\*') $AppDir -Recurse -Force
    $target = Join-Path $AppDir 'FixMe.exe'; $arguments = ''; $icon = $target
} elseif (Test-Path $pywSource) {
    $python = Get-Command pythonw.exe -ErrorAction SilentlyContinue
    if (-not $python) {
        Say 'Python was not found. Install Python 3 from python.org, or use the FixMe release zip (no Python needed).' Red
        exit 1
    }
    & ($python.Source -replace 'pythonw\.exe$', 'python.exe') -c 'import tkinter' 2>$null
    if ($LASTEXITCODE -ne 0) { Say 'Your Python is missing tkinter (Tcl/Tk). Reinstall Python with "tcl/tk" enabled.' Red; exit 1 }
    Copy-Item $pywSource, (Join-Path $here 'fixme.ico'), (Join-Path $here 'fixme.png') $AppDir -Force
    $target = $python.Source; $arguments = '"' + (Join-Path $AppDir 'fixme.pyw') + '"'; $icon = Join-Path $AppDir 'fixme.ico'
} else {
    Say "Can't find FixMe next to this script. Run install.ps1 from the unzipped release folder." Red
    exit 1
}
Get-ChildItem $AppDir -Recurse -File | Unblock-File -ErrorAction SilentlyContinue
Copy-Item $PSCommandPath $AppDir -Force  # kept for: install.ps1 -Uninstall

New-Shortcut $MenuLink $target $arguments $icon
New-Shortcut $BootLink $target $arguments $icon
$PinLink = Join-Path $env:APPDATA 'Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar\FixMe.lnk'
if (Test-Path $PinLink) { New-Shortcut $PinLink $target $arguments $icon }  # keep an existing taskbar pin working
Say "  Installed to $AppDir"
Say '  Added FixMe to the Start menu and to Windows startup'

# ------------------------------------------------------------------ GitHub Copilot CLI
$env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
if ($Update) {
    # nothing to ask: FixMe was already set up, and it handles sign-in itself
} elseif (-not (Get-Command copilot -ErrorAction SilentlyContinue)) {
    Say "`nFixMe uses the GitHub Copilot CLI, which isn't installed yet." Yellow
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        $answer = Read-Host 'Install it now with winget? [Y/n]'
        if ($answer -notmatch '^[nN]') {
            winget install --id GitHub.Copilot -e --accept-source-agreements --accept-package-agreements
            $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
        }
    }
    if (-not (Get-Command copilot -ErrorAction SilentlyContinue)) {
        Say 'Install it later with:  winget install GitHub.Copilot   (or see https://gh.io/copilot-cli)' Yellow
    }
}

if (-not $Update -and (Get-Command copilot -ErrorAction SilentlyContinue)) {
    $login = Get-CopilotLogin
    if ($login) {
        Say "  GitHub Copilot: signed in as $login" Green
    } else {
        Say "`nSign in to GitHub Copilot (a browser window will open)..." Yellow
        copilot login
        $login = Get-CopilotLogin
        if ($login) { Say "  GitHub Copilot: signed in as $login" Green }
        else { Say '  Not signed in yet. You can sign in later from FixMe > Settings > Sign in.' Yellow }
    }
}

# ------------------------------------------------------------------ start
if (-not $NoLaunch) {
    Start-Process explorer.exe -ArgumentList "`"$MenuLink`""
    Say "`nFixMe is running. Look for its icon in the taskbar's hidden icons (^) - click it for settings." Green
}
if ($Update) { Stop-Transcript | Out-Null; return }
Say @'

How to use: write some text, then tap Tab twice quickly or click the floating button.
Shortcuts: Ctrl+Alt+F = fix + rephrase, Ctrl+Alt+G = fix spelling only.
Select text first to fix only that part.

Tip: Start > type "FixMe" > right-click > "Pin to taskbar".
'@
