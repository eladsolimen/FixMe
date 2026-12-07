<p align="center"><img src="fixme.png" width="96" alt="FixMe icon"></p>

<h1 align="center">FixMe</h1>
<p align="center">Fix your typing anywhere in Windows with one shortcut, using <b>your own GitHub Copilot</b>.</p>

---

Write something in any app (Teams, Outlook, a browser, Notepad...), then **tap Tab twice quickly**.
FixMe sends the text to GitHub Copilot and puts the corrected version back in place, usually in about a second.

```
i realy wnat this tool to works good   ->   I really want this tool to work well
```

## Features

- **Works in any app:** select text to fix just that part, or select nothing to fix the whole text box.
- **Three ways to fix:** tap **Tab twice**, use a shortcut, or click the floating ✓ button.
- **One shortcut per style:** **Ctrl+Alt+F** fixes and rephrases, **Ctrl+Alt+G** fixes spelling only.
  Tab Tab and the button use your default style.
- **Wrong keyboard layout:** typed in Hebrew when you meant English (or the other way round)?
  `ךםהק` → `love`, `akuo` → `שלום`
- **Styles:** *Fix + rephrase* (the default: fixes mistakes and makes the text read clearly),
  *Fix spelling only* (keeps your wording), *More professional*, *Shorter*, *Friendlier* and *Translate to English*.
- **Your own styles:** describe what Copilot should do in one line (e.g. `Bullet points: turn it into a short list`)
  and it shows up next to the others, with its own shortcut if you like.
- **Fast:** FixMe keeps one Copilot connection open, so each fix takes about a second.
- **See the changes first (optional):** a small popup shows what's removed and added (Hebrew too), and
  **Enter** replaces your text while **Esc** keeps it.
- **Settings in the tray:** account status, model, shortcut, double-Tab, floating button and start with Windows.
- **Keeps your clipboard:** whatever you had copied (text, images, files, formatted text) is put back after each fix.
- **Stays out of the way:** FixMe is off in terminals and code editors (where Ctrl+A / Ctrl+C mean something else),
  and Tab Tab is off in full-screen apps and games. Both are editable in Settings.
- **Updates in one click:** FixMe checks GitHub Releases once a day and tells you when a new version is out.
  Click *Install update* in Settings (or in the tray menu) and it downloads, installs and restarts itself.

## Install

You need **Windows 10/11** and a **GitHub Copilot** subscription.

1. Download the latest `FixMe-x.y.z-win-x64.zip` from the [Releases](../../releases) page and unzip it.
2. Double-click **`Install.cmd`**. It will:
   - install FixMe for your user only, in `%LOCALAPPDATA%\Programs\FixMe` (no admin rights needed)
   - add FixMe to the Start menu and to Windows startup
   - offer to install the [GitHub Copilot CLI](https://gh.io/copilot-cli) (`winget install GitHub.Copilot`) if you don't have it
   - ask you to sign in with `copilot login` if you aren't signed in yet
3. Optional: **Start** → type `FixMe` → right-click → **Pin to taskbar**.

FixMe uses **whichever GitHub account is signed in to the Copilot CLI on your computer**.
It has no login or server of its own, and each person's fixes count against their own Copilot plan.

## Use

| To... | Do this |
|---|---|
| Fix what you just wrote | Tap **Tab Tab** quickly (default style) |
| Fix and rephrase | **Ctrl+Alt+F** |
| Fix spelling only | **Ctrl+Alt+G** |
| Use another style | Right-click the floating button or the tray icon and pick it, or give it a shortcut in Settings |
| Fix only part of the text | Select it first, then do the above |
| Open settings | Click the FixMe icon in the taskbar's hidden icons (**^**), or open FixMe from the Start menu again |
| Move or hide the floating button | Drag it, or right-click it → *Hide this button* |
| Exit | Right-click the tray icon → *Exit FixMe* |

While FixMe is working, the button turns orange. Green means fixed, and red means something went wrong (a message explains what).

**About Tab:** to tell one Tab from two, FixMe holds a single Tab press for about a third of a second.
Shift+Tab, Ctrl+Tab and Alt+Tab aren't affected. You can turn double-Tab off in Settings.
Tab isn't held at all in apps where FixMe is turned off, or in full-screen apps and games.

## Settings

Click the tray icon:

- **GitHub Copilot:** which account is signed in, whether FixMe is connected, and *Sign in / Switch account* and *Reconnect* buttons.
- **Model:** any model your Copilot plan allows. The default is a fast, small model. If your organization has turned it off, FixMe switches to *Auto* by itself and remembers that.
- **Default style:** what Tab Tab and the floating button do. You can also change it from the floating button's
  right-click menu.
- **Your own styles:** click *Edit…* and write one style per line, as `Name: what Copilot should do with your text`.
- **Show the changes before replacing my text:** off by default. When it's on, a popup appears next to your text after
  each fix: **Enter** (or *Replace*) puts the fix in, and **Esc**, any other key, or clicking somewhere else keeps
  what you wrote.
- **Shortcuts:** pick a style, click *Change…* and press a new key combination (it must include Ctrl, Alt or Win).
  Press Backspace instead to turn that shortcut off. Only the first two styles have shortcuts to start with.
- Turn double-Tab, the floating button, and starting with Windows on or off.
- **Turned off in:** click *Edit list…* to choose the apps FixMe stays out of (one program per line, e.g. `Code.exe`).
  The list starts with common terminals and code editors; *Add …* adds the app you were last using.
  The switch under Tab Tab keeps it off in full-screen apps and games.
- **Updates:** shows whether you have the latest version. *Check now* asks GitHub straight away, and *Install update*
  downloads the new release, checks it isn't damaged, closes FixMe, installs the new version over the old one
  (your settings are kept) and starts it again. Turn off *Check for updates automatically* to only check when you ask.
  When FixMe runs from source, the button opens the release page instead.

Settings are saved in `%USERPROFILE%\.fixme.json`.

## Privacy

The text you fix is sent to GitHub Copilot under your own account, just like a Copilot Chat message,
and follows your organization's Copilot policies. FixMe doesn't keep your text: it runs Copilot in its own folder
(`%LOCALAPPDATA%\FixMe\copilot`), so fixes don't show up in your Copilot session history, and it deletes the
session files Copilot writes there as soon as a session ends and whenever FixMe starts or exits. Session sync to your GitHub account is off.
Its log file (`%TEMP%\fixme.log`) records only errors. Copilot runs with all of its tools turned off, so it can't read files or run commands.
The update check only asks `api.github.com` for the latest FixMe release. It sends nothing about you or your text.

## Troubleshooting

| Problem | Fix |
|---|---|
| "You're not signed in to GitHub Copilot" | Settings → **Sign in…** (or run `copilot login`), then **Reconnect** |
| "GitHub Copilot CLI isn't installed" | `winget install GitHub.Copilot`, then `copilot login` |
| Windows SmartScreen warns about the download | Click **More info → Run anyway** (the app isn't code-signed) |
| Nothing happens on Tab Tab | Check that the FixMe icon is in the tray. Some apps that run as administrator ignore shortcuts from normal apps |
| "Ctrl+Alt+F is taken by another app" | Pick a different shortcut in Settings |
| An update didn't finish | Open FixMe from the Start menu. The installer's log is in `%TEMP%\fixme-update.log`, or download the zip from [Releases](../../releases) and run `Install.cmd` |

## Uninstall

```powershell
powershell -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\Programs\FixMe\install.ps1" -Uninstall
```

## Build from source

`fixme.pyw` is a single Python file that uses only the standard library, plus Windows APIs called through `ctypes`.

```powershell
pythonw fixme.pyw          # run from source (needs Python 3 with tkinter)
python -m unittest discover tests   # run the tests
.\Install.cmd              # install the source version for your user
.\build.ps1                # build dist\FixMe-<version>-win-x64.zip (uses PyInstaller in .build\)
```

The release is built as a folder, not a single exe. Single-file builds unpack Python into `%TEMP%`,
and Windows Application Control policies on managed PCs often block that.

GitHub Actions runs the tests on every push and pull request. To publish a release, set `APP_VERSION`
in `fixme.pyw`, commit, and push a matching tag (for example `git tag v1.3.0; git push origin v1.3.0`).
The workflow builds the zip and attaches it to the GitHub release for that tag.
