; Inno Setup 6 script. build-windows.sh defines AppVersion, AppDir, AppIcon and Pictures.
; Installs for the current user only: no administrator rights.

[Setup]
AppId={{6C3B1E0A-6E57-4B8C-9F6A-2B8E5D1F4A90}
AppName=Bambu Cam
AppVersion={#AppVersion}
AppPublisher=bambu-cam
DefaultDirName={autopf}\Bambu Cam
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputBaseFilename=bambu-cam-setup
SetupIconFile={#AppIcon}
UninstallDisplayIcon={app}\bambu-cam.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
WizardImageFile={#Pictures}\layers-*.bmp
WizardSmallImageFile={#Pictures}\icon-*.bmp
CloseApplications=yes

[Messages]
ReadyLabel2a=Bambu Cam installs for you only. It needs no administrator rights.%n%nIt is unofficial: not made or endorsed by Bambu Lab.
ReadyLabel2b=Bambu Cam installs for you only. It needs no administrator rights.%n%nIt is unofficial: not made or endorsed by Bambu Lab.
FinishedHeadingLabel=Bambu Cam is installed
FinishedLabel=When it starts, it looks for your printer on the network.%n%nHave the access code ready. The printer shows it under Settings → Network (WLAN) → Access Code.
FinishedLabelNoIcons=When it starts, it looks for your printer on the network.%n%nHave the access code ready. The printer shows it under Settings → Network (WLAN) → Access Code.

[Files]
Source: "{#AppDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[InstallDelete]
; Files from an older version that this one no longer ships
Type: filesandordirs; Name: "{app}\_internal"

[UninstallDelete]
; The detector that the print watcher downloaded
Type: filesandordirs; Name: "{localappdata}\bambu-cam\detector"

[Icons]
Name: "{autoprograms}\Bambu Cam"; Filename: "{app}\bambu-cam.exe"

[Run]
Filename: "{app}\bambu-cam.exe"; Description: "Start Bambu Cam"; Flags: nowait postinstall skipifsilent
; An update from the app runs this installer with /update=1, so the new version starts
Filename: "{app}\bambu-cam.exe"; Flags: nowait; Check: IsUpdate

[Registry]
; Remove the autostart entry that the app writes (Start at login), if any
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "Bambu Cam"; Flags: dontcreatekey uninsdeletevalue

[Code]
function IsUpdate: Boolean;
begin
  Result := ExpandConstant('{param:update|0}') = '1';
end;
