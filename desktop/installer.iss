; DJ Office Studio – Windows-Installer (Inno Setup 6), seit 1.27.6
; Gebaut von desktop/installer.py:  ISCC /DVersion=… /DQuelle=…\dist\DJ Office Studio /DIcon=…\icon.ico /O… installer.iss
;
; - Installiert für den angemeldeten Benutzer (ohne Administratorrechte) nach %LOCALAPPDATA%\Programs\DJ Office Studio –
;   dort darf sich die App auch selbst aktualisieren (selbstupdate.py tauscht den Ordner, die unins*-Dateien wandern mit).
; - Startmenü-Eintrag, Desktop-Verknüpfung (abwählbar), Deinstallation unter Einstellungen → Apps.
; - Die Daten (Dokumente\DJ Office Studio) fasst weder Installation noch Deinstallation an.
; - Die AppId darf sich nie ändern: an ihr erkennt Windows Updates und den Eintrag zum Deinstallieren
;   (Registry HKCU\…\Uninstall\{9765B7FA-271A-423C-9489-CAFCB230B51B}_is1, siehe selbstupdate.UNINSTALL_SCHLUESSEL).

#ifndef Version
  #define Version "0.0.0"
#endif

[Setup]
AppId={{9765B7FA-271A-423C-9489-CAFCB230B51B}
AppName=DJ Office Studio
AppVersion={#Version}
AppVerName=DJ Office Studio {#Version}
AppPublisher=DJ Office Studio
AppPublisherURL=https://github.com/DJMalte96/dj-office-studio
AppSupportURL=https://github.com/DJMalte96/dj-office-studio
AppUpdatesURL=https://github.com/DJMalte96/dj-office-studio/releases/latest
DefaultDirName={localappdata}\Programs\DJ Office Studio
DisableDirPage=auto
DisableProgramGroupPage=yes
DefaultGroupName=DJ Office Studio
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\DJ Office Studio.exe
UninstallDisplayName=DJ Office Studio
SetupIconFile={#Icon}
OutputBaseFilename=DJ-Office-Studio-{#Version}-Windows-Setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "desktopicon"; Description: "Verknüpfung auf dem Desktop anlegen"; GroupDescription: "Verknüpfungen:"

[Files]
Source: "{#Quelle}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; Update über den Installer: Reste der alten Version entfernen (die Daten liegen nicht hier)
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{autoprograms}\DJ Office Studio"; Filename: "{app}\DJ Office Studio.exe"
Name: "{autodesktop}\DJ Office Studio"; Filename: "{app}\DJ Office Studio.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\DJ Office Studio.exe"; Description: "DJ Office Studio jetzt starten"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; auch Dateien, die erst ein Selbst-Update gebracht hat
Type: filesandordirs; Name: "{app}"
