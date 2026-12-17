; La versión la pasa el workflow de GitHub (iscc /DMyAppVersion=1.2.3).
#ifndef MyAppVersion
  #define MyAppVersion "1.0"
#endif

[Setup]
AppName=Consultora Pro
AppVersion={#MyAppVersion}
AppPublisher=Ainstein & Asociados
UninstallDisplayIcon={app}\ConsultoraPro.exe
DefaultDirName={autopf}\Consultora Pro
DefaultGroupName=Consultora Pro
OutputDir=installer_output
OutputBaseFilename=ConsultoraPro_Setup
Compression=lzma
SolidCompression=yes

[Files]
Source: "dist\ConsultoraPro\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Consultora Pro"; Filename: "{app}\ConsultoraPro.exe"
Name: "{autodesktop}\Consultora Pro"; Filename: "{app}\ConsultoraPro.exe"

[Run]
Filename: "{app}\ConsultoraPro.exe"; Description: "Abrir Consultora Pro"; Flags: nowait postinstall skipifsilent
