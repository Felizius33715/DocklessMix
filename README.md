# Dockless Mix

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
- Dark/light themes, portable executable, and Ctrl+Alt+F12 to hide or show the controller.

## Download and usage

Download `DocklessMix.exe` from Releases, open Pro Tools, then run the executable. Click **Mix на выбранный монитор** (Mix to selected monitor) or **Включить независимый Mix** (Enable independent Mix). Use **Выключить / вернуть окна** to restore the original window arrangement before closing your session. GlazeWM is optional and detected through its CLI if present in PATH.

## Compatibility and safety

Preview tested on Windows 11 with Pro Tools 12.5.0 and GlazeWM 3.10.1; other Pro Tools versions, systems and window managers have not been validated. The control panel currently uses Russian labels. Track List, Groups and Clips inside Mix/Edit cannot be detached independently in this version. Certain window combinations may still behave unexpectedly. Work on a copy of your session and save frequently; restore windows before closing Pro Tools. This is an unofficial project, not affiliated with or endorsed by Avid or GlazeWM. Pro Tools is not included.

## Build from source

Use Python 3.14 with tkinter on Windows. Run `python -m pip install -r requirements-build.txt`, then `python -m PyInstaller --onefile --windowed --name DocklessMix --icon Dockless.ico dockless.py`. The result is in `dist/DocklessMix.exe`. The executable includes its Python runtime. To launch source directly: `python dockless.py`.

Run `python dockless.py --self-test` and `python -m unittest discover -s tests` for non-mutating checks. Live window interactions require a real Pro Tools session; they are not covered by automated CI.

## Русский

Dockless переносит настоящее окно Mix Pro Tools 12.5 на другой монитор. Edit и верхнее меню остаются в главном окне. Поддерживается GlazeWM, сохранение раскладки, восстановление потерянных окон и тёмная/светлая тема. Нажмите «Mix на выбранный монитор», либо «Включить независимый Mix»; перед завершением работы нажмите «Выключить / вернуть окна». Ctrl+Alt+F12 скрывает или возвращает панель. Это экспериментальная версия: используйте копию сессии. Неофициальная утилита; Pro Tools не входит в комплект.
