# VietHoa Native 0.0.1

[Tiếng Việt](README.vi.md) · [System preview](docs/system.png)

Install Vietnamese subtitles, interface text and font for the Native renderer in Vodka Continued 1.1.4 on Windows x64. This independent utility uses the Hustler A1 component from your own **NeverDie 1.4 R9** ZIP. It does not include game files or a translation pack.

![Vietnamese installation screen, design preview](docs/install.png)

## Before you start

- **Windows ZIP with Start.cmd** — Extract the entire folder. Run **Start.cmd** first to check for Python 3.10 or newer, 64-bit, with Tcl/Tk. If missing, use the [Python installer for Windows](https://www.python.org/downloads/windows/) and include Tcl/Tk and the Python launcher. The lightweight EXE uses pyw.exe. Start.cmd also supports python.exe on PATH.
- **Standalone GitHub Actions build** — Python and Tk are bundled. Open the EXE directly.
- **Both builds** — The tool makes no automatic downloads or system installations. It checks the Windows x64 runtime libraries VCRUNTIME140.dll and bcryptprimitives.dll. If the former is missing, repair or install the Microsoft Visual C++ x64 Redistributable. For the latter, check Windows Update. Close the game and launcher before installing or restoring.

## Install

1. Start the Native renderer once to generate its cache. Exit the game and launcher.
2. Open **Cài đặt**. Select the folder containing vodka-continued.exe and choose the original translation ZIP under **File Zip Việt Hóa**. Leave the ZIP compressed.
3. Only the launcher folder and ZIP are required. Native files and the mods folder are detected automatically. If you moved the cache, use **Cache Native → Chọn** to select the cache, native or build directory containing larp.exe. Shader files alone are insufficient. **Tự dò** restores automatic detection. The override lasts until you reselect Continued or close the app. Use **Hệ thống → Kiểm tra lại** to check the runtime, running processes, file integrity, disk space, write access and conflicting mods. The checks create and remove temporary probe files. Staging requires the unpacked payload size plus 4 MiB of free space.
4. Read the personal-use disclaimer. If you agree, tick the box, click **Cài Việt hóa**, review the destination and file list and confirm. The utility checks again before writing.
5. Start Native with mods enabled, select English and enable subtitles. Check **Tiện ích → Nhật ký Việt hóa** if the translation does not appear.

## What changes

The installer stages one NerverDieTeamViethoa.dll, three DTX tables and one GFX font in the selected mods folder. It moves recognized previous translation files to a sibling folder called VH-A1-backup-mods. The game font stays in mods. The UI font is loaded privately for the current process. The installer does not edit save data or game executables.

**Native and Legacy may share mods.** Exit both programs and click **Khôi phục** to roll back. Restoration does not require the ZIP or consent checkbox. Reinstall directly with the same two selections. A valid original Legacy snapshot is retained across reinstalls. If files changed after installation, the tool may stop to avoid overwriting them. A failed installation attempts automatic rollback. Diagnostic logs under `%LOCALAPPDATA%\VietHoaNative` may contain local paths.

## Development

Use Python 3.10+ x64 with Tk. Run these commands in PowerShell from the repository root.

```powershell
$env:PYTHONPATH = "src"
py -3 src/app.py
py -3 -m unittest discover -s tests -v
py -3 tests/roundtrip.py "D:\NeverDie.zip"
```

The last test requires your original ZIP and rebuilds sample English tables from its data. The GUI test runs on Windows. The screenshots in docs are design previews rendered from the UI layout.

### Build

Use the **Windows** workflow under GitHub Actions for a standalone EXE, or run locally on Windows x64.

```powershell
py -3 -m pip install -r requirements-build.txt
py -3 -m PyInstaller --clean --onefile --windowed --icon assets/app.ico --add-data "assets;assets" --version-file tools/version.txt --name VietHoa-Native-0.0.1 src/app.py
```

For the lightweight launcher, use `py -3 tools/build.py` with pip 26.3. Distribute the resulting EXE alongside tools/Start.cmd. The builder verifies the supported distlib launcher before setting icon and version resources.

| Path | Responsibility |
|---|---|
| src/app.py, src/theme.py | Navigation, dialogs and rendering |
| src/discovery.py, src/preflight.py | File discovery and readiness checks |
| src/viet.py | DTX translation, staging, backup and restore |
| tests/ | Synthetic fixtures and full pack checks |

## Scope

This utility is independent of the game launcher. It targets the specific launcher, library and translation builds verified by the checks. Passing them cannot guarantee in-game compatibility. Use at your own risk and keep backups.

[Montserrat](assets/fonts/OFL.txt) is included under SIL OFL 1.1. The lightweight launcher contains the distlib license. Do not commit third-party game or translation files to this repository.
