<p align="center"><a href="README.md">English</a> | <b>Deutsch</b></p>

<p align="center">
  <img src="assets/kortan.png" width="96" height="96" alt="Kortan-Logo">
</p>

<h1 align="center">Kortan</h1>

<p align="center">
  <b>Lokale, KI-gestützte Dokumentensuche für Windows.</b> <i>(Linux-Version folgt)</i><br>
  Findet PDFs, Word- und Excel-Dateien nach ihrem Inhalt – komplett offline, ohne Cloud.<br>
  Kostenlos und Open Source unter der <a href="LICENSE">GNU GPLv3</a>.
</p>

<p align="center">
  <a href="https://github.com/0xAzurith/Kortan/releases/latest/download/Kortan-Setup.exe">Download für Windows</a> ·
  <a href="https://github.com/0xAzurith/Kortan/releases/tag/v1.0.0">Version 1.0.0</a> ·
  <a href="https://github.com/0xAzurith/Kortan/releases">Alle Versionen</a> ·
  <a href="https://0xazurith.github.io/company-website/">Hauptseite</a> <i>(⚠️ Platzhalter-Link, noch nicht online)</i>
</p>

![Kortan beantwortet die Frage „Wann kann ich das Büro kündigen?“ mit dem passenden Abschnitt aus einem Mietvertrag](assets/screenshots/suche.png)

> Kortan hat keine eigene Webseite. Vorgestellt wird es zusammen mit den anderen Tools auf der **[Hauptseite](https://0xazurith.github.io/company-website/)** – ⚠️ *Platzhalter-Link, noch nicht online.*

## Was Kortan kann

- **Semantische Suche** – findet Dokumente nach ihrer Bedeutung. „Wann kann ich das Büro kündigen?“ findet auch den Vertrag, in dem „Kündigungsfrist von sechs Monaten“ steht.
- **Exakte Treffer** – Rechnungsnummern, Seriennummern und Namen werden zusätzlich wortgenau gefunden und in der Vorschau markiert (hybride Suche).
- **PDF, Word, Excel** – `.pdf`, `.docx`, `.xlsx`, `.txt`, `.md`, mit Seitenzahl bzw. Tabellenblatt der Fundstelle.
- **Mehrsprachige Texterkennung (OCR)** für eingescannte Bild-PDFs – unter Windows mit der eingebauten Windows-Texterkennung, unter Linux mit Tesseract. Die Sprachen (z. B. Deutsch und Englisch) sind in den Einstellungen wählbar.
- **Lokale Ordner, ganze Laufwerke und Netzlaufwerke** (Windows: auch UNC-Pfade wie `\\server\freigabe`; Linux: eingehängte NFS-/SMB-Freigaben), rekursiv mit allen Unterordnern.
- **Robust bei geschützten Dateien** – passwortgeschützte oder beschädigte Dateien brechen den Scan nie ab. Sie werden als „Geschützt / Nicht durchsuchbar“ gespeichert und sind über die Statuszeile einsehbar.
- **Kein Hintergrunddienst** – beim Programmstart werden nur neue und geänderte Dateien eingelesen; der Knopf **Neu scannen** (oder `F5`) gleicht jederzeit manuell ab.
- **Oberfläche auf Deutsch und Englisch** (ab Version 1.1.0) – mit einem Klick umschaltbar, ohne Neustart; die Wahl bleibt gespeichert.
- **100 % offline** – das KI-Modell ist eingebaut, es gibt kein Konto, keine Telemetrie und keine Netzwerkverbindung.
- **Kostenlos und quelloffen** – Freeware ohne Werbung, ohne Abo und ohne gesperrte Funktionen, Quelltext unter der GPLv3.

## Installation

### Windows

1. `Kortan-Setup.exe` aus den [Releases](https://github.com/0xAzurith/Kortan/releases/latest) herunterladen und starten.
2. **Installationsordner** frei wählen (z. B. `D:\Kortan`). Standard ist eine Installation nur für den aktuellen Benutzer, ohne Administratorrechte.
3. **Datenordner** für Suchindex und Einstellungen: Vorgeschlagen ist **derselbe Ordner wie das Programm** (z. B. `D:\Kortan`), damit nichts ungefragt auf `C:` landet. Der Pfad lässt sich hier frei ändern, wenn Programm und Daten getrennt liegen sollen.
4. Beim ersten Start die Ordner oder Laufwerke auswählen, die durchsucht werden dürfen.

Systemvoraussetzungen: Windows 10 (ab Version 1809) oder Windows 11, 64 Bit, ca. 700 MB Speicherplatz für das Programm. Ältere Systeme (Windows 7, 8, 8.1) werden nicht unterstützt.

**Texterkennung unter Windows:** Kortan nutzt die in Windows eingebaute Texterkennung. Verfügbar sind alle Sprachen, die in Windows mit „Optischer Zeichenerkennung“ installiert sind (bei deutschem Windows: Deutsch). Weitere Sprachen: *Einstellungen → Zeit und Sprache → Sprache & Region → Sprache hinzufügen*, danach Kortan neu starten und die Sprache unter **Einstellungen → Texterkennung** anhaken.

> **Installation für alle Benutzer:** Wird im Installer „für alle Benutzer“ gewählt (Administratorrechte), liegen die Daten im Unterordner `Daten` des Installationsordners. Nur dieser Unterordner wird für alle Benutzer beschreibbar – die Programmdateien selbst bleiben geschützt, damit niemand `Kortan.exe` austauschen kann.

#### Wenn Windows den Download oder Installer blockiert

- **SmartScreen-Warnung („Der Computer wurde durch Windows geschützt“):** Kortan ist nicht code-signiert, Windows kennt den Herausgeber deshalb nicht. Stammt die Datei aus diesem Repository, auf **Weitere Informationen → Trotzdem ausführen** klicken. Auch Edge kann den Download zurückhalten: dort **… → Beibehalten** wählen.
- **Datei vorher prüfen:** Die Ausgabe dieses Befehls mit dem Inhalt von [`Kortan-Setup.exe.sha256`](https://github.com/0xAzurith/Kortan/releases/latest/download/Kortan-Setup.exe.sha256) vergleichen:

  ```powershell
  Get-FileHash .\Kortan-Setup.exe -Algorithm SHA256
  ```

- **Download schlägt auf einem älteren oder selten aktualisierten System fehl:** GitHub verlangt TLS 1.2 oder neuer. Aktuelle Browser können das von Haus aus. In der Windows PowerShell auf älteren Windows-10-Installationen vorher einschalten:

  ```powershell
  [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
  Invoke-WebRequest https://github.com/0xAzurith/Kortan/releases/latest/download/Kortan-Setup.exe -OutFile Kortan-Setup.exe
  ```

- **Nach der Installation** braucht Kortan kein Internet: Es gibt keine Update-Prüfung und keine Netzwerkzugriffe, die eine Firewall blockieren könnte.

Beim Deinstallieren fragt Kortan ausdrücklich, ob Suchindex und Einstellungen ebenfalls gelöscht werden sollen; gelöscht werden dann nur Kortans eigene Dateien. Deine Dokumente werden nie verändert.

### Linux (folgt)

Die Linux-Version erscheint mit einem späteren Release als **AppImage** für x86_64 (Distributionen mit glibc 2.35 oder neuer, z. B. Ubuntu 22.04). Der Code ist bereits plattformübergreifend; wer möchte, kann das AppImage schon jetzt selbst bauen (siehe [Entwickeln → Linux](#linux)). So wird es danach genutzt:

```bash
# 1. Texterkennung installieren (Debian/Ubuntu; andere Distributionen: Paket "tesseract")
sudo apt install tesseract-ocr tesseract-ocr-deu tesseract-ocr-eng

# 2. AppImage herunterladen, ausführbar machen und starten
chmod +x Kortan-x86_64.AppImage
./Kortan-x86_64.AppImage
```

- **Weitere OCR-Sprachen:** z. B. `sudo apt install tesseract-ocr-fra`, danach unter **Einstellungen → Texterkennung** anhaken. Ohne Tesseract funktioniert Kortan ebenfalls, nur eingescannte PDFs bleiben dann unlesbar (sie erscheinen in der Liste „nicht durchsuchbar“).
- **Daten** liegen in `~/.local/share/kortan` (bzw. `$XDG_DATA_HOME/kortan`).
- **Netzlaufwerke** werden wie üblich eingehängt (NFS, SMB/CIFS, `sshfs`, GVFS) und dann als Ordner hinzugefügt.
- **Fehlt FUSE** (manche Minimal-Installationen), startet das AppImage mit `./Kortan-x86_64.AppImage --appimage-extract-and-run`.
- **Ins Startmenü:** z. B. mit [AppImageLauncher](https://github.com/TheAssassin/AppImageLauncher) oder Gear Lever.

## So funktioniert es

| Baustein | Umsetzung |
|---|---|
| Oberfläche | Python 3.12 + Qt 6 (PySide6), folgt dem hellen/dunklen Systemdesign |
| Text aus PDFs | [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) (PDFium) |
| Texterkennung | Windows: eingebaute Windows-OCR (`Windows.Media.Ocr`), je gewählter Sprache ein Durchgang, das beste Ergebnis zählt · Linux: [Tesseract](https://github.com/tesseract-ocr/tesseract) mit allen gewählten Sprachen in einem Durchgang |
| Word / Excel | python-docx, openpyxl |
| KI-Modell | [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small), int8-quantisiert, über ONNX Runtime auf der CPU (~100 Sprachen, 384 Dimensionen) |
| Vektor-Datenbank | [LanceDB](https://lancedb.com/) (eingebettet, dateibasiert) |
| Volltext & Dateistatus | SQLite mit FTS5 |
| Paketierung | PyInstaller (Ordner-Build) + Inno Setup (Windows) bzw. AppImage (Linux) |

**Ablauf:** Der Scanner läuft durch die freigegebenen Orte, vergleicht Größe und Änderungsdatum mit dem Index und liest nur Neues. Texte werden in Abschnitte von ca. 900 Zeichen zerlegt, eingebettet und in LanceDB sowie im SQLite-Volltextindex gespeichert. Gelöschte Dateien fliegen heraus. Ändern sich die OCR-Einstellungen (an/aus, Sprachen), werden eingescannte Dokumente beim nächsten Scan automatisch neu erkannt. Ist ein Laufwerk gerade nicht erreichbar (z. B. ein getrenntes Netzlaufwerk), bleibt sein Index unangetastet.

**Suche:** Die Anfrage geht parallel an die Vektorsuche (Bedeutung) und an die Volltextsuche (exakte Wörter, Füllwörter werden ignoriert). Beide Listen werden per *Reciprocal Rank Fusion* zusammengeführt und je Datei auf die beste Fundstelle verdichtet.

**Ressourcen:** Das Modell nutzt höchstens die Hälfte der Prozessorkerne, damit der PC beim Scannen bedienbar bleibt. Systemordner (Windows: `C:\Windows`, `Program Files`, `AppData` …; Linux: `/usr`, `/etc`, `/proc` …) sowie Kortans eigener Programm- und Datenordner werden immer übersprungen.

### Wo liegen die Daten?

| Was | Wo |
|---|---|
| Programm (Windows) | vom Nutzer gewählter Installationsordner |
| Daten (Windows) | im Installer gewählt, Standard = Installationsordner; gespeichert unter `HKCU\Software\Kortan\DataDir` (bzw. `HKLM` bei Installation für alle Benutzer). Ohne Eintrag: `%LOCALAPPDATA%\Kortan` |
| Daten (Linux) | `~/.local/share/kortan` |
| Inhalt des Datenordners | `config.json`, `kortan.db` (SQLite), `vectors/` (LanceDB), `logs/kortan.log` |

Für Tests oder eine portable Nutzung kann die Umgebungsvariable `KORTAN_DATA` den Datenordner überschreiben.

## Entwickeln

### Windows

Voraussetzungen: Windows 10/11, [Python 3.12](https://www.python.org/downloads/) und [Inno Setup 6](https://jrsoftware.org/isinfo.php). Mit winget:

```powershell
winget install --id Python.Python.3.12 --scope user
winget install --id JRSoftware.InnoSetup --scope user
```

Umgebung einrichten und Modell laden (einmalig, ca. 135 MB, per SHA-256 geprüft):

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe tools\modell_laden.py
```

Starten, testen, bauen:

```powershell
$env:PYTHONPATH = "src"; .venv\Scripts\python.exe -m kortan
.venv\Scripts\python.exe -m pytest
.\bauen.ps1
```

`bauen.ps1` prüft das Modell, führt die Tests aus, baut mit PyInstaller und erzeugt `dist\Kortan-Setup.exe` samt SHA-256-Datei.

### Linux

```bash
sudo apt install python3.12 python3.12-venv tesseract-ocr tesseract-ocr-deu tesseract-ocr-eng \
                 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 libxcb-xinput0 file
bash packaging/linux/bauen-linux.sh        # Tests, PyInstaller, AppImage -> dist/Kortan-x86_64.AppImage
PYTHONPATH=src .venv-linux/bin/python -m kortan   # direkt aus dem Quelltext starten
```

Bei jedem Push auf `main` testet und baut GitHub Actions ([`.github/workflows/linux.yml`](.github/workflows/linux.yml)) die Linux-Version auf Ubuntu 22.04 – inklusive Selbsttest mit Texterkennung und einem Oberflächentest unter X11. Sobald die Linux-Version offiziell erscheint, wird das AppImage über denselben Workflow (manuell gestartet, mit Angabe des Release-Tags) an das Release angehängt.

Weitere Werkzeuge in `tools\`:

| Skript | Zweck |
|---|---|
| `beispiele_erzeugen.py` | Erfundene Beispieldokumente (Text-PDF, Scan-PDF, verschlüsselte PDF, Word, Excel) |
| `screenshots.py` | Screenshots für README und Hauptseite mit Beispieldaten (landen in `assets/screenshots`) |
| `logo_erzeugen.py` | Logo und Programmsymbol |

Die gepackte Version lässt sich ohne Oberfläche prüfen (Scan, OCR, Suche in einem Wegwerf-Datenordner) bzw. kurz mit Oberfläche starten:

```powershell
dist\Kortan\Kortan.exe --selbsttest <Ordner mit Dokumenten> bericht.json
dist\Kortan\Kortan.exe --oberflaechentest
```

### Projektstruktur

```
src/kortan/        Programmcode (Scanner, Extraktion, OCR, Index, Suche)
src/kortan/ui/     Oberfläche (Hauptfenster, Einstellungen, Problemliste)
tests/             pytest-Tests
installer/         Inno-Setup-Skript (Windows)
packaging/linux/   AppImage-Bauskript, Desktop-Datei (Linux)
.github/workflows/ Linux-Test und -Build in GitHub Actions
assets/            Logo, Programmsymbol und Screenshots
tools/             Hilfsskripte für Modell, Beispieldaten, Screenshots, Logo
```

## Lizenz

Kortan ist **kostenlose Freeware und Open Source** unter der
[GNU General Public License, Version 3](LICENSE) (GPLv3).

```
Kortan – lokale, KI-gestützte Dokumentensuche
Copyright (C) 2026 0xAzurith

Dieses Programm ist freie Software: Sie können es unter den Bedingungen der
GNU General Public License, wie von der Free Software Foundation veröffentlicht,
weitergeben und/oder modifizieren, gemäß Version 3 der Lizenz.

Dieses Programm wird in der Hoffnung verbreitet, dass es nützlich ist, aber
OHNE JEDE GEWÄHRLEISTUNG; sogar ohne die implizite Gewährleistung der
MARKTFÄHIGKEIT oder EIGNUNG FÜR EINEN BESTIMMTEN ZWECK. Details finden Sie in
der GNU General Public License.
```

Was das praktisch bedeutet:

- Du darfst Kortan kostenlos nutzen – privat und beruflich –, weitergeben, den Quelltext lesen und verändern.
- Wer Kortan oder eine veränderte Fassung weitergibt, muss das **ebenfalls unter der GPLv3 und mit vollständigem Quelltext** tun. Den Code zu übernehmen und als geschlossene, proprietäre Software zu verkaufen, ist damit nicht erlaubt.

Maßgeblich ist allein der englische Lizenztext in [LICENSE](LICENSE). Verwendete Komponenten Dritter und ihre Lizenzen (alle mit der GPLv3 vereinbar): [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
