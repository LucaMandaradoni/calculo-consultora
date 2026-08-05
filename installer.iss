[Setup]
AppName=Consultora A.
AppVersion=1.0
DefaultDirName={autopf}\Consultora A
DefaultGroupName=Consultora A
OutputDir=installer_output
OutputBaseFilename=Consultora_A_Setup
Compression=lzma
SolidCompression=yes

[Files]
Source: "dist\main\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Consultora A."; Filename: "{app}\main.exe"
Name: "{commondesktop}\Consultora A."; Filename: "{app}\main.exe"

[Run]
Filename: "{app}\main.exe"; Description: "Abrir Consultora A."; Flags: nowait postinstall skipifsilent