[Setup]
AppName=Consultora Pro
AppVersion=1.0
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
