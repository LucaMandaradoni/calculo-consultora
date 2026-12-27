; La versión la pasa el workflow de GitHub (iscc /DMyAppVersion=1.2.3).
#ifndef MyAppVersion
  #define MyAppVersion "1.0"
#endif

[Setup]
; No cambiar AppId: es lo que hace que una versión nueva reemplace a la anterior.
AppId=Consultora Pro
AppName=Consultora Pro
AppVersion={#MyAppVersion}
AppPublisher=Ainstein & Asociados
UninstallDisplayIcon={app}\ConsultoraPro.exe
; Instalación por usuario (%LOCALAPPDATA%\Programs): así las actualizaciones no
; piden la contraseña de administrador.
PrivilegesRequired=lowest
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
; Actualización lanzada por la app: la vuelve a abrir al terminar.
Filename: "{app}\ConsultoraPro.exe"; Flags: nowait; Check: EsActualizacion

[Code]
const
  ClaveVieja = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\Consultora Pro_is1';

{ La app se actualiza sola pasando /ACTUALIZAR=1 (backend/actualizaciones.py). }
function EsActualizacion: Boolean;
begin
  Result := ExpandConstant('{param:ACTUALIZAR|0}') = '1';
end;

{ Espera a que la app que lanzó la actualización termine de cerrarse. }
function InitializeSetup: Boolean;
var
  Intentos: Integer;
begin
  Result := True;
  if not EsActualizacion then
    exit;
  Intentos := 0;
  while CheckForMutexes('ConsultoraProAbierta') and (Intentos < 120) do
  begin
    Sleep(250);
    Intentos := Intentos + 1;
  end;
  Sleep(500);
end;

function DatoViejo(Nombre: String): String;
begin
  Result := '';
  if not RegQueryStringValue(HKLM32, ClaveVieja, Nombre, Result) and IsWin64 then
    RegQueryStringValue(HKLM64, ClaveVieja, Nombre, Result);
end;

{ Las primeras versiones se instalaban para toda la PC, en Archivos de programa.
  Se ofrece quitarla para que no queden dos íconos y se abra la equivocada. }
procedure QuitarInstalacionVieja;
var
  Desinstalador, Carpeta, Datos: String;
  Codigo: Integer;
begin
  Desinstalador := RemoveQuotes(DatoViejo('UninstallString'));
  if (Desinstalador = '') or not FileExists(Desinstalador) then
    exit;

  { Muy al principio los datos estaban junto al programa: se rescatan antes. }
  Carpeta := AddBackslash(DatoViejo('InstallLocation')) + 'config\empresas.json';
  Datos := ExpandConstant('{userappdata}\ConsultoraPro');
  if FileExists(Carpeta) and not FileExists(Datos + '\empresas.json') then
  begin
    ForceDirectories(Datos);
    CopyFile(Carpeta, Datos + '\empresas.json', True);
  end;

  if SuppressibleMsgBox('Hay una versión anterior de Consultora Pro instalada para toda la PC.' + #13#10#13#10 +
      'Conviene quitarla para que no queden dos íconos. Tus datos no se borran. ' +
      'Windows va a pedir permiso de administrador por única vez.' + #13#10#13#10 +
      '¿Quitarla ahora?', mbConfirmation, MB_YESNO, IDYES) = IDYES then
    if not ShellExec('runas', Desinstalador, '/SILENT /NORESTART', '', SW_SHOWNORMAL, ewWaitUntilTerminated, Codigo) then
      SuppressibleMsgBox('No se pudo quitar la versión anterior. Podés hacerlo después desde ' +
        'Configuración > Aplicaciones.', mbInformation, MB_OK, IDOK);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssInstall) and not EsActualizacion then
    QuitarInstalacionVieja;
end;
