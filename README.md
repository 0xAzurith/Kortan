<p align="center">
  <img src="assets/kortan.png" width="96" height="96" alt="Kortan-Logo">
</p>

<h1 align="center">Kortan</h1>

<p align="center">
  <b>Lokale, KI-gestützte Dokumentensuche für Windows.</b><br>
  Findet PDFs, Word- und Excel-Dateien nach ihrem Inhalt – komplett offline, ohne Cloud.<br>
  Kostenlos und Open Source unter der <a href="LICENSE">GNU GPLv3</a>.
</p>

<p align="center">
  <a href="https://github.com/0xAzurith/Kortan/releases/latest/download/Kortan-Setup.exe">Download (Kortan-Setup.exe)</a> ·
  <a href="https://github.com/0xAzurith/Kortan/releases">Alle Versionen</a> ·
  <a href="https://0xazurith.github.io/company-website/">Hauptseite</a> <i>(⚠️ Platzhalter-Link, noch nicht online)</i>
</p>

![Kortan beantwortet die Frage „Wann kann ich das Büro kündigen?“ mit dem passenden Abschnitt aus einem Mietvertrag](assets/screenshots/suche.png)

> Kortan hat keine eigene Webseite. Vorgestellt wird es zusammen mit den anderen Tools auf der **[Hauptseite](https://0xazurith.github.io/company-website/)** – ⚠️ *Platzhalter-Link, noch nicht online.*

## Was Kortan kann

- **Semantische Suche** – findet Dokumente nach ihrer Bedeutung. „Wann kann ich das Büro kündigen?“ findet auch den Vertrag, in dem „Kündigungsfrist von sechs Monaten“ steht.
- **Exakte Treffer** – Rechnungsnummern, Seriennummern und Namen werden zusätzlich wortgenau gefunden und in der Vorschau markiert (hybride Suche).
- **PDF, Word, Excel** – `.pdf`, `.docx`, `.xlsx`, `.txt`, `.md`, mit Seitenzahl bzw. Tabellenblatt der Fundstelle.
- **Texterkennung (OCR)** für eingescannte Bild-PDFs über die in Windows eingebaute OCR-Engine.
- **Lokale Ordner, ganze Laufwerke und Netzlaufwerke** (auch UNC-Pfade wie `\\server\freigabe`), rekursiv mit allen Unterordnern.
- **Robust bei geschützten Dateien** – passwortgeschützte oder beschädigte Dateien brechen den Scan nie ab. Sie werden als „Geschützt / Nicht durchsuchbar“ gespeichert und sind über die Statuszeile einsehbar.
- **Kein Hintergrunddienst** – beim Programmstart werden nur neue und geänderte Dateien eingelesen; der Knopf **Neu scannen** (oder `F5`) gleicht jederzeit manuell ab.
- **100 % offline** – das KI-Modell ist eingebaut, es gibt kein Konto, keine Telemetrie und keine Netzwerkverbindung.
- **Kostenlos und quelloffen** – Freeware ohne Werbung, ohne Abo und ohne gesperrte Funktionen, Quelltext unter der GPLv3.

## Installation

1. `Kortan-Setup.exe` aus den [Releases](https://github.com/0xAzurith/Kortan/releases/latest) herunterladen und starten.
2. **Installationsordner** frei wählen (z. B. `D:\Programme\Kortan`). Standard ist eine Installation nur für den aktuellen Benutzer, ohne Administratorrechte.
3. **Datenordner** für Suchindex und Einstellungen wählen – getrennt vom Programmordner (Standard `%LOCALAPPDATA%\Kortan`).
4. Beim ersten Start die Ordner oder Laufwerke auswählen, die durchsucht werden dürfen.

Systemvoraussetzungen: Windows 10 oder 11 (64 Bit), ca. 700 MB Speicherplatz für das Programm. Für die Texterkennung muss in Windows eine OCR-fähige Sprache installiert sein (bei deutschem Windows ist das der Normalfall).

> Kortan ist nicht code-signiert. Windows SmartScreen kann deshalb beim ersten Start eine Warnung zeigen.

Beim Deinstallieren fragt Kortan, ob Suchindex und Einstellungen ebenfalls gelöscht werden sollen. Deine Dokumente werden nie verändert.

## So funktioniert es

| Baustein | Umsetzung |
|---|---|
| Oberfläche | Python 3.12 + Qt 6 (PySide6), folgt dem hellen/dunklen Windows-Design |
| Text aus PDFs | [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) (PDFium) |
| Texterkennung | Windows-OCR (`Windows.Media.Ocr`) für Seiten ohne Textebene |
| Word / Excel | python-docx, openpyxl |
| KI-Modell | [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small), int8-quantisiert, über ONNX Runtime auf der CPU (~100 Sprachen, 384 Dimensionen) |
| Vektor-Datenbank | [LanceDB](https://lancedb.com/) (eingebettet, dateibasiert) |
| Volltext & Dateistatus | SQLite mit FTS5 |
| Paketierung | PyInstaller (Ordner-Build) + Inno Setup |

**Ablauf:** Der Scanner läuft durch die freigegebenen Orte, vergleicht Größe und Änderungsdatum mit dem Index und liest nur Neues. Texte werden in Abschnitte von ca. 900 Zeichen zerlegt, eingebettet und in LanceDB sowie im SQLite-Volltextindex gespeichert. Gelöschte Dateien fliegen heraus. Ist ein Laufwerk gerade nicht erreichbar (z. B. ein getrenntes Netzlaufwerk), bleibt sein Index unangetastet.

**Suche:** Die Anfrage geht parallel an die Vektorsuche (Bedeutung) und an die Volltextsuche (exakte Wörter, Füllwörter werden ignoriert). Beide Listen werden per *Reciprocal Rank Fusion* zusammengeführt und je Datei auf die beste Fundstelle verdichtet.

**Ressourcen:** Das Modell nutzt höchstens die Hälfte der Prozessorkerne, damit der PC beim Scannen bedienbar bleibt. Systemordner (`C:\Windows`, `Program Files`, `AppData` …) werden immer übersprungen.

### Wo liegen die Daten?

| Was | Wo |
|---|---|
| Programm | vom Nutzer gewählter Installationsordner |
| Index, Einstellungen, Protokoll | Datenordner aus dem Installer (`HKCU\Software\Kortan\DataDir`), sonst `%LOCALAPPDATA%\Kortan` |
| | `config.json`, `kortan.db` (SQLite), `vectors\` (LanceDB), `logs\kortan.log` |

Für Tests oder eine portable Nutzung kann die Umgebungsvariable `KORTAN_DATA` den Datenordner überschreiben.

## Entwickeln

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

Weitere Werkzeuge in `tools\`:

| Skript | Zweck |
|---|---|
| `beispiele_erzeugen.py` | Erfundene Beispieldokumente (Text-PDF, Scan-PDF, verschlüsselte PDF, Word, Excel) |
| `screenshots.py` | Screenshots für README und Hauptseite mit Beispieldaten (landen in `assets/screenshots`) |
| `logo_erzeugen.py` | Logo und Programmsymbol |

Die gepackte Version lässt sich ohne Oberfläche prüfen:

```powershell
dist\Kortan\Kortan.exe --selbsttest <Ordner mit Dokumenten> bericht.json
```

### Projektstruktur

```
src/kortan/        Programmcode (Scanner, Extraktion, OCR, Index, Suche)
src/kortan/ui/     Oberfläche (Hauptfenster, Einstellungen, Problemliste)
tests/             pytest-Tests
installer/         Inno-Setup-Skript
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
