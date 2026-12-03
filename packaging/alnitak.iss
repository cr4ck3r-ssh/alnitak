; Inno Setup script for the Windows installer. Build with packaging/build_windows.ps1, which
; first freezes the app with PyInstaller into dist\Alnitak and passes the version as /DAppVersion.
;
; It installs for the current user only (no administrator rights, no UAC prompt), into
; %LOCALAPPDATA%\Programs\Alnitak. Uninstalling removes the program but keeps your notes and
; settings in %USERPROFILE%\.alnitak.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{DB6951E7-B051-4019-97B6-070E80BA33D5}
AppName=Alnitak
AppVersion={#AppVersion}
AppVerName=Alnitak {#AppVersion}
AppPublisher=cr4ck3r-ssh
AppPublisherURL=https://github.com/cr4ck3r-ssh/alnitak
AppSupportURL=https://github.com/cr4ck3r-ssh/alnitak/issues
AppUpdatesURL=https://github.com/cr4ck3r-ssh/alnitak/releases
DefaultDirName={autopf}\Alnitak
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=..\LICENSE
SetupIconFile=..\src\alnitak\assets\alnitak.ico
UninstallDisplayIcon={app}\Alnitak.exe
UninstallDisplayName=Alnitak
OutputDir=..\dist
OutputBaseFilename=Alnitak-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
VersionInfoVersion={#AppVersion}
VersionInfoDescription=Alnitak installer

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "portuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\Alnitak\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Alnitak"; Filename: "{app}\Alnitak.exe"; AppUserModelID: "cr4ck3r-ssh.Alnitak"
Name: "{autodesktop}\Alnitak"; Filename: "{app}\Alnitak.exe"; AppUserModelID: "cr4ck3r-ssh.Alnitak"; Tasks: desktopicon

[Run]
Filename: "{app}\Alnitak.exe"; Description: "{cm:LaunchProgram,Alnitak}"; Flags: nowait postinstall skipifsilent
