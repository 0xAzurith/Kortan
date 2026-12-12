<#
  Baut Kortan komplett: Tests -> PyInstaller-Ordner -> Inno-Setup-Installer.
  Ergebnis: dist\Kortan-Setup.exe

  Aufruf (im Projektordner):  .\bauen.ps1
  Optional:                   .\bauen.ps1 -OhneTests
#>
param([switch]$OhneTests)
# 'Continue', weil Windows PowerShell 5.1 sonst Info-Ausgaben externer Programme
# auf stderr als Fehler wertet. Fehler werden unten über $LASTEXITCODE erkannt.
$ErrorActionPreference = 'Continue'
Set-Location $PSScriptRoot

$py = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) { throw 'Virtuelle Umgebung fehlt. Siehe README_DE.md, Abschnitt "Entwickeln" (bzw. README.md, "Development").' }

$version = (Get-Content VERSION -Raw).Trim()
$codeVersion = & $py -c "import sys; sys.path.insert(0, 'src'); import kortan; print(kortan.__version__)"
if ($codeVersion -ne $version) { throw "VERSION ($version) und src\kortan\__init__.py ($codeVersion) passen nicht zusammen." }

Write-Host "== Modell pruefen" -ForegroundColor Cyan
& $py tools\modell_laden.py
if ($LASTEXITCODE -ne 0) { throw 'Modell fehlt oder Pruefsumme falsch.' }

if (-not $OhneTests) {
    Write-Host "== Tests" -ForegroundColor Cyan
    & $py -m pytest -q -p no:cacheprovider
    if ($LASTEXITCODE -ne 0) { throw 'Tests fehlgeschlagen.' }
}

Write-Host "== PyInstaller" -ForegroundColor Cyan
& $py -m PyInstaller kortan.spec --noconfirm --clean --log-level WARN
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller fehlgeschlagen.' }

Write-Host "== Inno Setup" -ForegroundColor Cyan
$iscc = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw 'Inno Setup 6 nicht gefunden (winget install JRSoftware.InnoSetup).' }
& $iscc /Q "/DAppVersion=$version" installer\kortan.iss
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup fehlgeschlagen.' }

$setup = Get-Item dist\Kortan-Setup.exe
$hash = (Get-FileHash $setup -Algorithm SHA256).Hash
"$hash  Kortan-Setup.exe" | Set-Content dist\Kortan-Setup.exe.sha256 -Encoding ascii
Write-Host ("Fertig: {0} ({1:N0} MB)" -f $setup.FullName, ($setup.Length / 1MB)) -ForegroundColor Green
Write-Host "SHA-256: $hash"
