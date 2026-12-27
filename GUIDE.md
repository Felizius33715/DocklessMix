# Dockless Mix: beginner-friendly user guide

[Русская инструкция](GUIDE.ru.md) · [Download](https://github.com/Felizius33715/DocklessMix/releases)

## 1. Before you start

Dockless Mix is an unofficial portable Windows utility. It detaches the **real native Mix window** of Pro Tools so you can place it on another monitor. The Edit window and main menu stay in Pro Tools. Tested with Windows 11, Pro Tools 12.5.0 and optional GlazeWM 3.10.1. Other versions are unverified. You do not need GlazeWM or a separate Python installation to use the EXE. This is a preview: make a copy of your project with File → Save As… before using the experimental independent-window mode.

## 2. Download and start

1. Open Releases on GitHub and expand **Assets** for the latest release.
2. Download `DocklessMix.exe`, not the source-code ZIP unless you are a developer.
3. Put the executable in its own writable folder, such as Documents/DocklessMix. No installer is required.
4. Start Pro Tools and open a copied session. Bring both Edit and Mix into view via the **Window** menu.
5. Double-click the executable. The controller opens in a small window. The current interface has Russian labels; the exact labels are listed below. Verify the origin of any unsigned executable and do not disable Windows security to run an untrusted copy.

## 3. Move the mixer to another screen

![Monitor layout diagram](docs/monitor-layout.svg)

1. In **Настройки** (Settings), find **Монитор для Mix** (Mix monitor). Choose your desired monitor from the dropdown. Monitor numbers are ordered by position from left to right, then top to bottom; the primary display and resolutions are labeled. These numbers may differ from Windows Display Settings.
2. Choose **Автоматически (соседний монитор)** to use the adjacent monitor; the automatic mode also handles a single display.
3. Click **Mix на выбранный монитор** (Mix to selected monitor) to detach and move the mixer in one step. Or click **Включить независимый Mix** (Enable independent Mix) to enable the independent-window mode.
4. Verify that Mix is separate and Edit and the top menu are still in the Pro Tools main window. You can move Mix via its title bar; the faders and other controls still belong to real Pro Tools.
5. When you are finished, click **Выключить / вернуть окна** (Disable / restore windows). This reattaches Mix instead of closing your session.

## 4. Save your layout

Arrange Mix where you like. If maximized, restore its normal size before saving. Click **Запомнить раскладку** (Remember layout). Dockless saves window coordinates in `window_layout.json`; theme and monitor selection are stored in `dockless_settings.json`, both beside the executable. Enable **Восстанавливать раскладку при открытии сессии** if you want the running helper to reapply the arrangement when a compatible session opens. With GlazeWM, the tiling manager controls final tile geometry. If monitors are disconnected or rearranged, reselect the target display and use the recovery button when necessary.

## 5. Every setting explained

| Russian label | Meaning / recommended use |
|---|---|
| Монитор для Mix | Target display for transfers. Choose manually if automatic does not match your desk. |
| GlazeWM — управление микшером | Optional native tiling integration. Enable before detaching if the manager and its CLI are available. |
| Защита от потери и схлопывания окон | Recovers inaccessible title bars and a collapsed large GlazeWM tile. Keep enabled for normal use. |
| Перемещать дополнительные панели влево | Positions supported existing floating panels, such as System Usage and Transport, on the left without resizing them. Optional, intended for three displays. |
| Восстанавливать раскладку при открытии сессии | Automatically attempts to reapply the arrangement while Dockless runs. |
| Разрешить все открытые сессии | Allows ordinary Pro Tools sessions instead of restricting to a session named Dockless Test. On by default; use copies. |

## 6. Optional GlazeWM integration

If you do not use GlazeWM, leave the option unchecked. If you already use it, ensure it is running and `glazewm` is on your PATH. Check the option before detaching Mix. The mixer should then tile like a normal window, and the monitor selector moves it to the visible workspace on the chosen screen. Dockless releases the tile before restoring the mixer into Pro Tools. The global GlazeWM configuration is not modified. If it does not get picked up, disable independent mode, uncheck integration, and enable independent mode again for ordinary native window management.

## 7. Hide, quit, update

Click **Скрыть** (Hide) or press **Ctrl+Alt+F12** to hide the controller without reattaching Mix. Press the same shortcut to bring it back. If the shortcut is unavailable, relaunching the executable attempts to show the existing controller. To quit, restore windows and close Dockless via its own title-bar X. Do not force-kill the helper during independent mode. Before upgrading, restore windows, quit Dockless, replace the executable, and keep the JSON settings files if desired. Do not change the Avid installation.

## 8. Troubleshooting

| Symptom | Try this |
|---|---|
| Clicking does nothing | Confirm both Edit and Mix exist in an open session; dismiss any Pro Tools modal dialog. |
| Mixer is on the wrong display | Select the target monitor and click Mix to selected monitor. Recheck after unplugging monitors. |
| Tiny mixer square | Keep protection enabled; a visible large GlazeWM tile should recover from an abnormal collapse. Otherwise use the transfer button or turn independent mode off and on. |
| GlazeWM ignores Mix | Ensure the manager is running and its CLI is available (`glazewm query windows`). Enable integration before detachment; use ordinary mode as a fallback. |
| Window is off-screen | Click **Вернуть окна** (Recover lost windows), or restore the normal arrangement. |
| Controller disappeared | Press Ctrl+Alt+F12 or reopen the executable. |
| Reattachment fails | Retry Restore. Save your session and restart Pro Tools normally if required. |

Report bugs via Issues. Include Windows/Pro Tools/GlazeWM version, monitor setup, clear steps, and the controller status. Share a redacted screenshot if helpful; never attach private sessions, audio, access tokens or credentials.

## 9. What is not supported yet

Only the real Mix window detaches independently. Internal Track List, Groups and Clips are not separate windows in this preview. Existing floating panels may be repositioned but are not guaranteed to support arbitrary resizing. Compatibility with other Pro Tools versions, window managers, and unusual DPI layouts is unverified. Dockless Mix is not affiliated with Avid. The MIT license applies to this utility only; it does not include Pro Tools itself.
