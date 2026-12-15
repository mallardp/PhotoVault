; Inno Setup script: turns the PyInstaller folder (dist\PhotoVault) into one PhotoVault-Setup.exe.
; Build:  python -m PyInstaller photovault.spec --noconfirm
;         "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" /DAppVersion=1.0.0 installer.iss
; Output: dist\installer\PhotoVault-Setup.exe
;
; Installs for the current user only (no admin rights needed) into %LOCALAPPDATA%\Programs\PhotoVault.
; Settings (%APPDATA%\PhotoVault), the cache and the vaults are never touched by the uninstaller.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{59E07CE9-EA6A-4F80-9C7B-612EC7E95521}
AppName=PhotoVault
AppVersion={#AppVersion}
AppVerName=PhotoVault {#AppVersion}
AppPublisher=PhotoVault
DefaultDirName={autopf}\PhotoVault
DefaultGroupName=PhotoVault
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=dist\installer
OutputBaseFilename=PhotoVault-Setup
SetupIconFile=assets\photovault.ico
UninstallDisplayIcon={app}\PhotoVault.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist\PhotoVault\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; an update replaces the bundled libraries completely (no leftovers from the previous version)
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{autoprograms}\PhotoVault"; Filename: "{app}\PhotoVault.exe"
Name: "{autodesktop}\PhotoVault"; Filename: "{app}\PhotoVault.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\PhotoVault.exe"; Description: "{cm:LaunchProgram,PhotoVault}"; Flags: nowait postinstall skipifsilent
