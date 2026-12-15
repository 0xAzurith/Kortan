; Inno-Setup-Skript für Kortan
; Bauen: über bauen.ps1 (übergibt /DAppVersion=... aus der Datei VERSION)

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#define AppName "Kortan"
#define AppExe "Kortan.exe"

[Setup]
AppId={{6B3F5E0A-2C41-4D8E-9A57-4F1C2B7D9E31}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=0xAzurith
AppCopyright=Copyright (C) 2026 0xAzurith – GNU GPLv3
AppPublisherURL=https://github.com/0xAzurith/Kortan
AppSupportURL=https://github.com/0xAzurith/Kortan/issues
; Lizenzseite im Assistenten: vollständiger Text der GNU GPLv3
LicenseFile=..\LICENSE
VersionInfoVersion={#AppVersion}
VersionInfoDescription={#AppName} Setup
; Installationsordner ist frei wählbar (Seite wird immer angezeigt).
DefaultDirName={autopf}\{#AppName}
DisableDirPage=no
AlwaysShowDirOnReadyPage=yes
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
; Standard: Installation nur für den aktuellen Benutzer, ohne Administratorrechte.
; Im Dialog kann stattdessen "für alle Benutzer" gewählt werden.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Qt 6 braucht mindestens Windows 10 Version 1809. Ältere Systeme bekommen so
; eine klare Meldung vom Installer statt eines Programms, das nicht startet.
MinVersion=10.0.17763
OutputDir=..\dist
OutputBaseFilename=Kortan-Setup
SetupIconFile=..\assets\kortan.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
WizardStyle=modern
WizardSmallImageFile=..\assets\wizard-small.bmp
Compression=lzma2/ultra64
SolidCompression=yes
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"


[CustomMessages]
de.DataTitle=Speicherort für Suchindex und Einstellungen
de.DataDesc=Wo soll Kortan seine Daten ablegen?
de.DataText=Vorgeschlagen ist der Installationsordner, damit Programm und Daten zusammenliegen. Du kannst aber auch einen anderen Ordner wählen. Der Index kann bei vielen Dokumenten einige Gigabyte groß werden – wähle ein Laufwerk mit genügend freiem Platz.
de.DataTextAdmin=Bei einer Installation für alle Benutzer liegen die Daten im Unterordner „Daten“ des Installationsordners: Nur dieser Unterordner wird für alle Benutzer beschreibbar, die Programmdateien bleiben geschützt. Du kannst auch einen anderen Ordner wählen.
de.DataIsAppAdmin=Bei einer Installation für alle Benutzer können die Daten nicht direkt im Programmordner liegen, weil dieser sonst für jeden Benutzer veränderbar wäre. Bitte wähle einen Unterordner (z. B. „Daten“) oder einen anderen Ordner.
de.DeleteData=Sollen auch der Suchindex und die Einstellungen von Kortan gelöscht werden?%n%n%1%n%nDeine Dokumente selbst werden nicht angetastet.
de.DesktopIcon=Desktop-Verknüpfung erstellen
en.DataTitle=Location for search index and settings
en.DataDesc=Where should Kortan store its data?
en.DataText=The install folder is suggested so that program and data stay together. You can choose another folder instead. With many documents the index can grow to several gigabytes – pick a drive with enough free space.
en.DataTextAdmin=When installing for all users, data goes into the "Daten" subfolder of the install folder: only that subfolder is made writable for all users, the program files stay protected. You can choose another folder instead.
en.DataIsAppAdmin=When installing for all users, the data cannot live directly in the program folder, because it would then be writable by every user. Please choose a subfolder (e.g. "Daten") or another folder.
en.DeleteData=Do you also want to delete Kortan's search index and settings?%n%n%1%n%nYour documents themselves are not touched.
en.DesktopIcon=Create a desktop shortcut

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; Flags: unchecked

[Files]
Source: "..\dist\Kortan\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion

[Dirs]
; Datenordner anlegen. Bei Installation für alle Benutzer bekommt NUR der
; Datenordner Schreibrechte für Benutzer (nie der Programmordner selbst).
Name: "{code:GetDataDir}"; Flags: uninsneveruninstall; Check: not IsAdminInstallMode
Name: "{code:GetDataDir}"; Permissions: users-modify; Flags: uninsneveruninstall; Check: IsAdminInstallMode

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
; HKA = HKCU bei Installation nur für mich, HKLM bei Installation für alle Benutzer
Root: HKA; Subkey: "Software\Kortan"; ValueType: string; ValueName: "DataDir"; ValueData: "{code:GetDataDir}"; Flags: uninsdeletekey
; Im Installer gewählte Sprache = Startsprache der Oberfläche (in Kortan jederzeit umschaltbar)
Root: HKA; Subkey: "Software\Kortan"; ValueType: string; ValueName: "Language"; ValueData: "{language}"; Flags: uninsdeletekey

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[Code]
var
  DataPage: TInputDirWizardPage;
  PreviousDataDir: String;   { aus einer früheren Installation, sonst leer }
  DataEdited: Boolean;       { Nutzer hat den Datenordner selbst geändert }

function RegisteredDataDir(): String;
begin
  if not RegQueryStringValue(HKA, 'Software\Kortan', 'DataDir', Result) then
    Result := '';
end;

{ Vorschlag: exakt der Installationsordner; für alle Benutzer dessen Unterordner "Daten". }
function AutoDataDir(): String;
begin
  Result := RemoveBackslashUnlessRoot(WizardDirValue());
  if IsAdminInstallMode() then
    Result := AddBackslash(Result) + 'Daten';
end;

function SamePath(A, B: String): Boolean;
begin
  Result := CompareText(RemoveBackslashUnlessRoot(A), RemoveBackslashUnlessRoot(B)) = 0;
end;

procedure InitializeWizard();
var
  Text: String;
begin
  if IsAdminInstallMode() then
    Text := CustomMessage('DataTextAdmin')
  else
    Text := CustomMessage('DataText');
  DataPage := CreateInputDirPage(wpSelectDir, CustomMessage('DataTitle'), CustomMessage('DataDesc'),
    Text, False, 'Kortan');
  DataPage.Add('');
  PreviousDataDir := ExpandConstant('{param:DATADIR|}');
  if PreviousDataDir = '' then
    PreviousDataDir := RegisteredDataDir();
  DataEdited := PreviousDataDir <> '';
  if DataEdited then
    DataPage.Values[0] := PreviousDataDir;
end;

{ Solange der Nutzer nichts eigenes eingetragen hat, folgt der Vorschlag dem
  Installationsordner – auch wenn er nochmal zurückgeht und ihn ändert. }
procedure CurPageChanged(CurPageID: Integer);
begin
  if (CurPageID = DataPage.ID) and (not DataEdited) then
    DataPage.Values[0] := AutoDataDir();
end;

function GetDataDir(Param: String): String;
begin
  if DataEdited then
    Result := RemoveBackslashUnlessRoot(DataPage.Values[0])
  else
    Result := AutoDataDir();
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = DataPage.ID then
  begin
    if not SamePath(DataPage.Values[0], AutoDataDir()) then
      DataEdited := True;
    if IsAdminInstallMode() and SamePath(DataPage.Values[0], WizardDirValue()) then
    begin
      MsgBox(CustomMessage('DataIsAppAdmin'), mbError, MB_OK);
      Result := False;
    end;
  end;
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo, MemoComponentsInfo,
  MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := MemoDirInfo + NewLine + NewLine + CustomMessage('DataTitle') + ':' + NewLine + Space + GetDataDir('');
  if MemoTasksInfo <> '' then
    Result := Result + NewLine + NewLine + MemoTasksInfo;
end;

{ Beim Deinstallieren nur nach ausdrücklicher Rückfrage und nur Kortans eigene
  Dateien löschen – niemals den ganzen Ordner blind (er kann der Programmordner
  sein oder andere Dateien enthalten). }
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    DataDir := RemoveBackslashUnlessRoot(RegisteredDataDir());
    if DataDir = '' then
      DataDir := ExpandConstant('{localappdata}\Kortan');
    { Stille Deinstallation (z. B. bei Updates per Skript) behält die Daten immer. }
    if (not UninstallSilent()) and DirExists(DataDir) and
       (FileExists(DataDir + '\kortan.db') or FileExists(DataDir + '\config.json')) then
      if MsgBox(FmtMessage(CustomMessage('DeleteData'), [DataDir]), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      begin
        DeleteFile(DataDir + '\kortan.db');
        DeleteFile(DataDir + '\kortan.db-wal');
        DeleteFile(DataDir + '\kortan.db-shm');
        DeleteFile(DataDir + '\config.json');
        DeleteFile(DataDir + '\config.tmp');
        DeleteFile(DataDir + '\kortan.lock');
        DelTree(DataDir + '\vectors', True, True, True);
        DelTree(DataDir + '\logs', True, True, True);
        RemoveDir(DataDir);  { klappt nur, wenn der Ordner jetzt leer ist }
      end;
  end;
end;
