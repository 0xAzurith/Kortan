<p align="center"><b>English</b> | <a href="README_DE.md">Deutsch</a></p>

<p align="center">
  <img src="assets/kortan.png" width="96" height="96" alt="Kortan logo">
</p>

<h1 align="center">Kortan</h1>

<p align="center">
  <b>Local, AI-powered document search for Windows.</b> <i>(Linux version coming later)</i><br>
  Finds PDF, Word and Excel files by what's inside them – fully offline, no cloud.<br>
  Free and open source under the <a href="LICENSE">GNU GPLv3</a>.
</p>

<p align="center">
  <a href="https://github.com/0xAzurith/Kortan/releases/latest/download/Kortan-Setup.exe">Download for Windows</a> ·
  <a href="https://github.com/0xAzurith/Kortan/releases/tag/v1.1.0">Version 1.1.0</a> ·
  <a href="https://github.com/0xAzurith/Kortan/releases">All releases</a> ·
  <a href="https://0xazurith.github.io/company-website/">Main website</a> <i>(⚠️ placeholder link, not online yet)</i>
</p>

![Kortan answers the question “When can I cancel the office lease?” with the matching section of a lease agreement](assets/screenshots/suche-en.png)

> Kortan has no website of its own. It is presented together with the other tools on the **[main website](https://0xazurith.github.io/company-website/)** – ⚠️ *placeholder link, not online yet.*

> **Languages:** From version 1.1.0, the user interface is available in **English and German** (version 1.0.0 is German only). Switch at any time with the button in the top right corner or under **Settings**. The search itself works across languages: the built-in AI model understands around 100 languages, so an English question also finds a German document – as in the screenshot above.

## What Kortan does

- **Semantic search** – finds documents by meaning. Asking “When can I cancel the office lease?” also finds the contract that says “notice period of six months”.
- **Exact matches** – invoice numbers, serial numbers and names are also found word for word and highlighted in the preview (hybrid search).
- **PDF, Word, Excel** – `.pdf`, `.docx`, `.xlsx`, `.txt`, `.md`, showing the page or worksheet of each match.
- **Multilingual text recognition (OCR)** for scanned, image-only PDFs – on Windows via the built-in Windows text recognition, on Linux via Tesseract. The languages (e.g. German and English) can be selected in the settings.
- **Local folders, entire drives and network drives** (Windows: including UNC paths such as `\\server\share`; Linux: mounted NFS/SMB shares), recursively with all subfolders.
- **Robust with protected files** – password-protected or damaged files never abort a scan. They are recorded as “Protected / not searchable” and can be reviewed via the status bar.
- **No background service** – on startup, only new and changed files are read; the **Rescan** button (or `F5`) syncs manually at any time.
- **English and German interface** – switch with one click, without restarting; your choice is remembered.
- **100 % offline** – the AI model is built in; there is no account, no telemetry and no network connection.
- **Free and open source** – freeware with no ads, no subscription and no locked features; source code under the GPLv3.

## Installation

### Windows

1. Download `Kortan-Setup.exe` from the [releases](https://github.com/0xAzurith/Kortan/releases/latest) and run it.
2. Choose any **installation folder** (e.g. `D:\Kortan`). The default is an installation for the current user only, without administrator rights.
3. **Data folder** for the search index and settings: by default this is **the same folder as the program** (e.g. `D:\Kortan`), so nothing ends up on `C:` without you asking for it. You can change the path here if you want program and data kept apart.
4. On first launch, select the folders or drives Kortan is allowed to search.

System requirements: Windows 10 (version 1809 or later) or Windows 11, 64-bit, about 700 MB of disk space for the program. Older systems (Windows 7, 8, 8.1) are not supported.

**Text recognition on Windows:** Kortan uses the text recognition built into Windows. Every language installed in Windows with “Optical character recognition” is available (on a German Windows: German; on an English Windows: English). To add more languages: *Settings → Time & language → Language & region → Add a language*, then restart Kortan and tick the language under **Settings → Text recognition**.

> **Installing for all users:** If you choose “for all users” in the installer (administrator rights), the data is stored in the `Daten` subfolder of the installation folder. Only this subfolder is made writable for all users – the program files themselves stay protected so nobody can swap out `Kortan.exe`.

#### If Windows blocks the download or the installer

- **SmartScreen warning (“Windows protected your PC”):** Kortan is not code-signed, so Windows does not recognize the publisher. If you downloaded the file from this repository, click **More info → Run anyway**. Edge may also hold back the download: choose **… → Keep**.
- **Verify the file first:** compare the output of this command with the contents of [`Kortan-Setup.exe.sha256`](https://github.com/0xAzurith/Kortan/releases/latest/download/Kortan-Setup.exe.sha256):

  ```powershell
  Get-FileHash .\Kortan-Setup.exe -Algorithm SHA256
  ```

- **Download fails on an older or rarely updated system:** GitHub requires TLS 1.2 or newer. Current browsers support it out of the box. In Windows PowerShell on older Windows 10 installations, enable it first:

  ```powershell
  [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
  Invoke-WebRequest https://github.com/0xAzurith/Kortan/releases/latest/download/Kortan-Setup.exe -OutFile Kortan-Setup.exe
  ```

- **After installation** Kortan needs no internet connection: it has no update check and makes no network requests that a firewall could block.

When uninstalling, Kortan explicitly asks whether the search index and settings should be deleted as well; if so, only Kortan's own files are removed. Your documents are never modified.

### Linux (coming later)

The Linux version will ship with a later release as an **AppImage** for x86_64 (distributions with glibc 2.35 or newer, e.g. Ubuntu 22.04). The code is already cross-platform; if you like, you can build the AppImage yourself today (see [Development → Linux](#linux)). Once released, it is used like this:

```bash
# 1. Install text recognition (Debian/Ubuntu; other distributions: package "tesseract")
sudo apt install tesseract-ocr tesseract-ocr-deu tesseract-ocr-eng

# 2. Download the AppImage, make it executable and run it
chmod +x Kortan-x86_64.AppImage
./Kortan-x86_64.AppImage
```

- **More OCR languages:** e.g. `sudo apt install tesseract-ocr-fra`, then tick the language under **Settings → Text recognition**. Kortan also works without Tesseract; scanned PDFs just stay unreadable (they appear in the “not searchable” list).
- **Data** is stored in `~/.local/share/kortan` (or `$XDG_DATA_HOME/kortan`).
- **Network drives** are mounted as usual (NFS, SMB/CIFS, `sshfs`, GVFS) and then added as folders.
- **If FUSE is missing** (some minimal installations), start the AppImage with `./Kortan-x86_64.AppImage --appimage-extract-and-run`.
- **To add it to the app menu:** e.g. with [AppImageLauncher](https://github.com/TheAssassin/AppImageLauncher) or Gear Lever.

## How it works

| Component | Implementation |
|---|---|
| User interface | Python 3.12 + Qt 6 (PySide6), follows the system's light/dark theme |
| Text from PDFs | [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) (PDFium) |
| Text recognition | Windows: built-in Windows OCR (`Windows.Media.Ocr`), one pass per selected language, the best result wins · Linux: [Tesseract](https://github.com/tesseract-ocr/tesseract) with all selected languages in a single pass |
| Word / Excel | python-docx, openpyxl |
| AI model | [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small), int8-quantized, via ONNX Runtime on the CPU (~100 languages, 384 dimensions) |
| Vector database | [LanceDB](https://lancedb.com/) (embedded, file-based) |
| Full text & file status | SQLite with FTS5 |
| Packaging | PyInstaller (folder build) + Inno Setup (Windows) or AppImage (Linux) |

**Indexing:** The scanner walks through the allowed locations, compares size and modification time with the index and only reads what is new. Text is split into sections of about 900 characters, embedded and stored in LanceDB as well as in the SQLite full-text index. Deleted files are removed. If the OCR settings change (on/off, languages), scanned documents are automatically recognized again on the next scan. If a drive is currently unreachable (e.g. a disconnected network drive), its index is left untouched.

**Search:** The query goes to the vector search (meaning) and the full-text search (exact words, filler words are ignored) in parallel. Both result lists are merged using *Reciprocal Rank Fusion* and condensed to the best match per file.

**Resources:** The model uses at most half of the CPU cores so the PC stays responsive while scanning. System folders (Windows: `C:\Windows`, `Program Files`, `AppData` …; Linux: `/usr`, `/etc`, `/proc` …) as well as Kortan's own program and data folders are always skipped.

### Where is the data stored?

| What | Where |
|---|---|
| Program (Windows) | installation folder chosen by the user |
| Data (Windows) | chosen in the installer, default = installation folder; stored under `HKCU\Software\Kortan\DataDir` (or `HKLM` when installed for all users). Without that entry: `%LOCALAPPDATA%\Kortan` |
| Data (Linux) | `~/.local/share/kortan` |
| Contents of the data folder | `config.json`, `kortan.db` (SQLite), `vectors/` (LanceDB), `logs/kortan.log` |

For testing or portable use, the environment variable `KORTAN_DATA` overrides the data folder.

## Development

### Windows

Requirements: Windows 10/11, [Python 3.12](https://www.python.org/downloads/) and [Inno Setup 6](https://jrsoftware.org/isinfo.php). With winget:

```powershell
winget install --id Python.Python.3.12 --scope user
winget install --id JRSoftware.InnoSetup --scope user
```

Set up the environment and download the model (once, about 135 MB, verified via SHA-256):

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe tools\modell_laden.py
```

Run, test, build:

```powershell
$env:PYTHONPATH = "src"; .venv\Scripts\python.exe -m kortan
.venv\Scripts\python.exe -m pytest
.\bauen.ps1
```

`bauen.ps1` (*build*) verifies the model, runs the tests, builds with PyInstaller and creates `dist\Kortan-Setup.exe` along with a SHA-256 file.

### Linux

```bash
sudo apt install python3.12 python3.12-venv tesseract-ocr tesseract-ocr-deu tesseract-ocr-eng \
                 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 libxcb-xinput0 file
bash packaging/linux/bauen-linux.sh        # tests, PyInstaller, AppImage -> dist/Kortan-x86_64.AppImage
PYTHONPATH=src .venv-linux/bin/python -m kortan   # run directly from source
```

On every push to `main`, GitHub Actions ([`.github/workflows/linux.yml`](.github/workflows/linux.yml)) tests and builds the Linux version on Ubuntu 22.04 – including a self-test with text recognition and a UI test under X11. Once the Linux version is officially released, the AppImage is attached to the release through the same workflow (started manually, with the release tag as input).

More tools in `tools\`:

| Script | Purpose |
|---|---|
| `beispiele_erzeugen.py` | Made-up sample documents (text PDF, scanned PDF, encrypted PDF, Word, Excel) |
| `screenshots.py` | Screenshots for the README and the main website using sample data (saved to `assets/screenshots`) |
| `logo_erzeugen.py` | Logo and program icon |

The packaged version can be checked without a user interface (scan, OCR and search in a throwaway data folder), or started briefly with the user interface:

```powershell
dist\Kortan\Kortan.exe --selbsttest <folder with documents> report.json
dist\Kortan\Kortan.exe --oberflaechentest
```

### Project structure

```
src/kortan/        Application code (scanner, extraction, OCR, index, search)
src/kortan/ui/     User interface (main window, settings, problem list)
tests/             pytest tests
installer/         Inno Setup script (Windows)
packaging/linux/   AppImage build script, desktop file (Linux)
.github/workflows/ Linux tests and build in GitHub Actions
assets/            Logo, program icon and screenshots
tools/             Helper scripts for model, sample data, screenshots, logo
```

## License

Kortan is **free software and open source** under the
[GNU General Public License, version 3](LICENSE) (GPLv3).

```
Kortan – local, AI-powered document search
Copyright (C) 2026 0xAzurith

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, version 3 of the License.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
GNU General Public License for more details.
```

What this means in practice:

- You may use Kortan free of charge – privately and at work – share it, read the source code and modify it.
- Anyone who distributes Kortan or a modified version must do so **under the GPLv3 as well, with the complete source code**. Taking the code and selling it as closed, proprietary software is therefore not allowed.

The full license text in [LICENSE](LICENSE) is legally binding. Third-party components and their licenses (all compatible with the GPLv3): [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
