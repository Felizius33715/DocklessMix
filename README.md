# Dockless Mix

**English** | [Русский](README.ru.md)

**Free your Pro Tools mixer from the main window.**

Dockless is an experimental, independent Windows utility that lets the native Mix window in Pro Tools 12.5 live on another monitor. It does not replace the mixer with a screenshot, patch Pro Tools binaries, inject code, or modify audio/session files directly.

[Download Windows executable](https://github.com/Felizius33715/DocklessMix/releases) • [English setup guide](GUIDE.md) • [Подробная инструкция на русском](GUIDE.ru.md)

![Monitor placement diagram](docs/monitor-layout.svg)

## Features

- Detach and restore the real Mix window; keep the Edit window and main menu in Pro Tools.
- Move Mix to the selected monitor or arrange it yourself.
- Optional GlazeWM integration: native tiling, movement to the selected display’s visible workspace, and release on reattachment.
- Save window placement and optionally restore it after opening another session.
- Protect against unreachable title bars and incorrectly collapsed GlazeWM tiles.
- Optional positioning of supported floating utility panels, without resizing them.
- English/Russian interface, dark/light themes, portable executable, and Ctrl+Alt+F12 to hide or show the controller.

## Download and usage

Download `DocklessMix.exe` from Releases, open Pro Tools, then run the executable. Choose **English** in the language dropdown in Settings (Настройки → Язык / Language). Click **Mix to selected monitor** or **Enable independent Mix**. Use **Disable / restore windows** to restore the original window arrangement before closing your session. GlazeWM is optional and detected through its CLI if present in PATH.

## Compatibility and safety

Preview tested on Windows 11 with Pro Tools 12.5.0 and GlazeWM 3.10.1; other Pro Tools versions, systems and window managers have not been validated. Track List, Groups and Clips inside Mix/Edit cannot be detached independently in this version. Certain window combinations may still behave unexpectedly. Work on a copy of your session and save frequently; restore windows before closing Pro Tools. This is an unofficial project, not affiliated with or endorsed by Avid or GlazeWM. Pro Tools is not included.

## Build from source

Use Python 3.14 with tkinter on Windows. Run `python -m pip install -r requirements-build.txt`, then `python -m PyInstaller --onefile --windowed --name DocklessMix --icon Dockless.ico dockless.py`. The result is in `dist/DocklessMix.exe`. The executable includes its Python runtime. To launch source directly: `python dockless.py`.

Run `python dockless.py --self-test` and `python -m unittest discover -s tests` for non-mutating checks. Live window interactions require a real Pro Tools session; they are not covered by automated CI.
