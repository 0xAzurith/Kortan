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
MinVersion=10.0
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
de.DataText=Kortan speichert den Suchindex und die Einstellungen getrennt vom Programm. Der Index kann bei vielen Dokumenten einige Gigabyte groß werden. Wähle einen Ordner auf einem Laufwerk mit genügend freiem Platz.
de.DataInsideApp=Bitte wähle für die Daten einen Ordner außerhalb des Programmordners.
de.DeleteData=Sollen auch der Suchindex und die Einstellungen von Kortan gelöscht werden?%n%n%1%n%nDeine Dokumente selbst werden nicht angetastet.
de.DesktopIcon=Desktop-Verknüpfung erstellen
en.DataTitle=Location for search index and settings
en.DataDesc=Where should Kortan store its data?
en.DataText=Kortan keeps its search index and settings separate from the program. With many documents the index can grow to several gigabytes. Choose a folder on a drive with enough free space.
en.DataInsideApp=Please choose a data folder outside the program folder.
en.DeleteData=Do you also want to delete Kortan's search index and settings?%n%n%1%n%nYour documents themselves are not touched.
en.DesktopIcon=Create a desktop shortcut

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; Flags: unchecked

[Files]
Source: "..\dist\Kortan\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Kortan"; ValueType: string; ValueName: "DataDir"; ValueData: "{code:GetDataDir}"; Flags: uninsdeletekey

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[Code]
var
  DataPage: TInputDirWizardPage;

function ExistingDataDir(): String;
begin
  if not RegQueryStringValue(HKCU, 'Software\Kortan', 'DataDir', Result) then
    Result := ExpandConstant('{localappdata}\Kortan');
end;

procedure InitializeWizard();
begin
  DataPage := CreateInputDirPage(wpSelectDir, CustomMessage('DataTitle'), CustomMessage('DataDesc'),
    CustomMessage('DataText'), False, 'Kortan');
  DataPage.Add('');
  DataPage.Values[0] := ExistingDataDir();
end;

function GetDataDir(Param: String): String;
begin
  Result := RemoveBackslashUnlessRoot(DataPage.Values[0]);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  AppDir, DataDir: String;
begin
  Result := True;
  if CurPageID = DataPage.ID then
  begin
    AppDir := Lowercase(AddBackslash(WizardDirValue()));
    DataDir := Lowercase(AddBackslash(DataPage.Values[0]));
    if Pos(AppDir, DataDir) = 1 then
    begin
      MsgBox(CustomMessage('DataInsideApp'), mbError, MB_OK);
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

{ Beim Deinstallieren nur Kortans eigene Dateien im Datenordner löschen –
  niemals den ganzen Ordner blind, falls dort noch anderes liegt. }
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    DataDir := ExistingDataDir();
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
        RemoveDir(DataDir);
      end;
  end;
end;
